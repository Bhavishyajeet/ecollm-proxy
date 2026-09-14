from pydantic import BaseModel, Field, field_validator
from fastapi import FastAPI, Request, HTTPException
import groq
from app.cache import check_cache, store_in_cache
from app.llm_client import ask_groq
from app.router import needs_heavy_model
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

stats = {
    "total_requests": 0,
    "cache_hits": 0,
    "cache_misses": 0,
    "heavy_routed": 0,
    "standard_routed": 0,
    "total_tokens_saved": 0,
    "total_rupees_saved": 0.0,
}

SIM_COST_PER_1K_INPUT_USD = 0.0025
SIM_COST_PER_1K_OUTPUT_USD = 0.01
USD_TO_INR = 83

ASSUMED_COMPLETION_TOKENS = 150

app = FastAPI()
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.mount("/ui", StaticFiles(directory="static", html=True), name="ui")


class ChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None

    @field_validator("prompt")
    @classmethod
    def prompt_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Prompt cannot be empty or whitespace-only")
        return value

@app.post("/chat")
@limiter.limit("10/minute")
async def chat(request: Request, chat_request: ChatRequest):
    stats["total_requests"] += 1
    is_hit, cached_answer, similarity = check_cache(chat_request.prompt, session_id=chat_request.session_id)

    if is_hit:
        stats["cache_hits"] += 1

        prompt_tokens_est = round(len(chat_request.prompt.split()) * 1.3)
        tokens_saved = prompt_tokens_est + ASSUMED_COMPLETION_TOKENS
        dollars_saved = (
            (prompt_tokens_est / 1000) * SIM_COST_PER_1K_INPUT_USD
            + (ASSUMED_COMPLETION_TOKENS / 1000) * SIM_COST_PER_1K_OUTPUT_USD
        )
        rupees_saved = dollars_saved * USD_TO_INR

        stats["total_tokens_saved"] += tokens_saved
        stats["total_rupees_saved"] += rupees_saved

        return {
            "answer": cached_answer,
            "source": "cache",
            "similarity": similarity,
            "tokens_saved": tokens_saved,
            "rupees_saved": round(rupees_saved, 4),
        }

    use_heavy = needs_heavy_model(chat_request.prompt)
    stats["cache_misses"] += 1
    stats["heavy_routed" if use_heavy else "standard_routed"] += 1
    try:
        result = ask_groq(chat_request.prompt, use_heavy=use_heavy)
    except groq.RateLimitError:
        raise HTTPException(status_code=429, detail="Groq API rate limit reached, please try again shortly")
    except groq.APITimeoutError:
        raise HTTPException(status_code=504, detail="Groq API request timed out")
    except groq.APIConnectionError:
        raise HTTPException(status_code=503, detail="Could not reach Groq API")
    except groq.AuthenticationError:
        raise HTTPException(status_code=500, detail="Server configuration error")
    except groq.InternalServerError:
        raise HTTPException(status_code=502, detail="Groq API internal server error")
    except groq.GroqError:
        raise HTTPException(status_code=500, detail="Unexpected error calling Groq API")

    store_in_cache(chat_request.prompt, result["answer"], session_id=chat_request.session_id)

    return {
        "answer": result["answer"],
        "source": "groq_heavy" if use_heavy else "groq_standard",
        "model_used": result["model_used"],
        "prompt_tokens": result["prompt_tokens"],
        "completion_tokens": result["completion_tokens"],
        "best_similarity": similarity,
    }



@app.get("/stats")
async def get_stats():
    total = stats["total_requests"]
    hit_rate = (stats["cache_hits"] / total * 100) if total > 0 else 0
    return {
        **stats,
        "cache_hit_rate_percent": round(hit_rate, 1),
        "total_rupees_saved": round(stats["total_rupees_saved"], 2),
    }
