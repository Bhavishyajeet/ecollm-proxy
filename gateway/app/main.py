from fastapi import FastAPI, Request
from pydantic import BaseModel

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
}
app = FastAPI()
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.mount("/ui", StaticFiles(directory="static", html=True), name="ui")


class ChatRequest(BaseModel):
    prompt: str


@app.post("/chat")
@limiter.limit("10/minute")
async def chat(request: Request, chat_request: ChatRequest):
    stats["total_requests"] += 1
    is_hit, cached_answer, similarity = check_cache(chat_request.prompt)

    if is_hit:
        stats["cache_hits"] += 1
        return {
            "answer": cached_answer,
            "source": "cache",
            "similarity": similarity,
        }

    use_heavy = needs_heavy_model(chat_request.prompt)
    stats["cache_misses"] += 1
    stats["heavy_routed" if use_heavy else "standard_routed"] += 1
    result = ask_groq(chat_request.prompt, use_heavy=use_heavy)

    store_in_cache(chat_request.prompt, result["answer"])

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
    return {**stats, "cache_hit_rate_percent": round(hit_rate, 1)}