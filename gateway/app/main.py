from fastapi import FastAPI
from pydantic import BaseModel

from app.cache import check_cache, store_in_cache
from app.llm_client import ask_groq
from app.router import needs_heavy_model

app = FastAPI()


class ChatRequest(BaseModel):
    prompt: str


@app.post("/chat")
async def chat(request: ChatRequest):
    is_hit, cached_answer, similarity = check_cache(request.prompt)

    if is_hit:
        return {
            "answer": cached_answer,
            "source": "cache",
            "similarity": similarity,
        }

    use_heavy = needs_heavy_model(request.prompt)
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