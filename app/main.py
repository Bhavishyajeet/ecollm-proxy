from fastapi import FastAPI
from pydantic import BaseModel

from app.cache import check_cache, store_in_cache
from app.llm_client import ask_groq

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

    # Cache miss - call the real LLM
    result = ask_groq(request.prompt)

    # Store this new answer so future similar prompts hit the cache
    store_in_cache(request.prompt, result["answer"])

    return {
        "answer": result["answer"],
        "source": "groq",
        "prompt_tokens": result["prompt_tokens"],
        "completion_tokens": result["completion_tokens"],
    }