import os
from dotenv import load_dotenv
from groq import AsyncGroq

load_dotenv()

_client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))

STANDARD_MODEL = "openai/gpt-oss-20b"
HEAVY_MODEL = "openai/gpt-oss-120b"


async def ask_groq(prompt: str, use_heavy: bool = False) -> dict:
    model = HEAVY_MODEL if use_heavy else STANDARD_MODEL
    response = await _client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return {
        "answer": response.choices[0].message.content,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "model_used": model,
    }