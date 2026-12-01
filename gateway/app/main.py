import asyncio
import os
import logging
from contextlib import asynccontextmanager

import groq
from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.auth import verify_api_key
from app.cache import check_cache, store_in_cache
from app.embeddings import embed_text
from app.seed import seed_cache
from app.llm_client import ask_groq, NO_INFO_PHRASE
from app.router import needs_heavy_model

load_dotenv()
RATE_LIMIT = os.getenv("RATE_LIMIT", "10/minute")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logging.getLogger("httpx").setLevel(logging.WARNING)


def _new_stats_bucket() -> dict:
    return {
        "total_requests": 0,
        "cache_hits": 0,
        "cache_misses": 0,
        "heavy_routed": 0,
        "standard_routed": 0,
        "total_tokens_saved": 0,
        "total_rupees_saved": 0.0,
    }


stats = {
    "global": _new_stats_bucket(),
    "by_client": {},
}

SIM_COST_PER_1K_INPUT_USD = 0.0025
SIM_COST_PER_1K_OUTPUT_USD = 0.01
USD_TO_INR = 83

ASSUMED_COMPLETION_TOKENS = 150


@asynccontextmanager
async def lifespan(app: FastAPI):
    embed_text("warm up")  # first-inference cost at startup, not on a request
    seed_task = asyncio.create_task(seed_cache()) if os.getenv("SEED_ON_START") == "1" else None
    yield
    if seed_task:
        seed_task.cancel()


app = FastAPI(title="optiQ LLM", lifespan=lifespan)


def get_client_key(request: Request) -> str:
    return getattr(request.state, "client_id", "NOT SET")


limiter = Limiter(key_func=get_client_key)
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
@limiter.limit(RATE_LIMIT)
async def chat(request: Request, chat_request: ChatRequest, client_id: str = Depends(verify_api_key)):
    if client_id not in stats["by_client"]:
        stats["by_client"][client_id] = _new_stats_bucket()

    stats["global"]["total_requests"] += 1
    stats["by_client"][client_id]["total_requests"] += 1
    is_hit, cached_answer, similarity = check_cache(chat_request.prompt, session_id=chat_request.session_id)

    if is_hit:
        stats["global"]["cache_hits"] += 1
        stats["by_client"][client_id]["cache_hits"] += 1

        prompt_tokens_est = round(len(chat_request.prompt.split()) * 1.3)
        tokens_saved = prompt_tokens_est + ASSUMED_COMPLETION_TOKENS
        dollars_saved = (
            (prompt_tokens_est / 1000) * SIM_COST_PER_1K_INPUT_USD
            + (ASSUMED_COMPLETION_TOKENS / 1000) * SIM_COST_PER_1K_OUTPUT_USD
        )
        rupees_saved = dollars_saved * USD_TO_INR

        stats["global"]["total_tokens_saved"] += tokens_saved
        stats["global"]["total_rupees_saved"] += rupees_saved
        stats["by_client"][client_id]["total_tokens_saved"] += tokens_saved
        stats["by_client"][client_id]["total_rupees_saved"] += rupees_saved

        return {
            "answer": cached_answer,
            "source": "cache",
            "similarity": similarity,
            "tokens_saved": tokens_saved,
            "rupees_saved": round(rupees_saved, 4),
        }

    use_heavy = needs_heavy_model(chat_request.prompt)
    route_key = "heavy_routed" if use_heavy else "standard_routed"

    stats["global"]["cache_misses"] += 1
    stats["global"][route_key] += 1
    stats["by_client"][client_id]["cache_misses"] += 1
    stats["by_client"][client_id][route_key] += 1
    try:
        result = await ask_groq(chat_request.prompt, use_heavy=use_heavy)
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

    # Do not cache "not in the FAQ" replies, so a later FAQ update is not shadowed
    if NO_INFO_PHRASE not in result["answer"]:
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
async def get_stats(client_id: str = Depends(verify_api_key)):
    client_stats = stats["by_client"].get(client_id, _new_stats_bucket())
    total = client_stats["total_requests"]
    hit_rate = (client_stats["cache_hits"] / total * 100) if total > 0 else 0
    return {
        **client_stats,
        "cache_hit_rate_percent": round(hit_rate, 1),
        "total_rupees_saved": round(client_stats["total_rupees_saved"], 2),
    }