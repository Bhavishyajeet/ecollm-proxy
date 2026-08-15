from fastapi import FastAPI
from pydantic import BaseModel

from app.cache import check_cache, store_in_cache
from app.llm_client import ask_groq
from app.router import needs_heavy_model
from fastapi.staticfiles import StaticFiles
stats = {
    "total_requests": 0,
    "cache_hits": 0,
    "cache_misses": 0,
    "heavy_routed": 0,
    "standard_routed": 0,
}
app = FastAPI()
app.mount("/ui", StaticFiles(directory="static", html=True), name="ui")

class ChatRequest(BaseModel):
    prompt: str


@app.post("/chat")
async def chat(request: ChatRequest):
    stats["total_requests"] += 1
    is_hit, cached_answer, similarity = check_cache(request.prompt)

    if is_hit:
        stats["cache_hits"] += 1
        return {
            "answer": cached_answer,
            "source": "cache",
            "similarity": similarity,
        }

    use_heavy = needs_heavy_model(request.prompt)
    stats["cache_misses"] += 1
    stats["heavy_routed" if use_heavy else "standard_routed"] += 1
    result = ask_groq(request.prompt, use_heavy=use_heavy)

    store_in_cache(request.prompt, result["answer"])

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