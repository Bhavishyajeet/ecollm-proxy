import os
from pathlib import Path
from dotenv import load_dotenv
from groq import AsyncGroq

load_dotenv()

_client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))

STANDARD_MODEL = "openai/gpt-oss-20b"
HEAVY_MODEL = "openai/gpt-oss-120b"

NO_INFO_PHRASE = "I don't have that information in the help-desk FAQ."


def _load_system_prompt() -> str | None:
    path = os.getenv("FAQ_PATH", "").strip()
    if not path:
        return None  # FAQ off: behaves exactly like before
    faq = Path(path).read_text(encoding="utf-8")  # fails loudly if the file is missing
    return (
        "You are a campus help-desk assistant. Answer ONLY from the FAQ below. "
        f'If the answer is not in it, reply exactly: "{NO_INFO_PHRASE}"\n\n'
        f"FAQ:\n{faq}"
    )


SYSTEM_PROMPT = _load_system_prompt()


async def ask_groq(prompt: str, use_heavy: bool = False) -> dict:
    model = HEAVY_MODEL if use_heavy else STANDARD_MODEL
    messages = [{"role": "user", "content": prompt}]
    if SYSTEM_PROMPT:
        messages.insert(0, {"role": "system", "content": SYSTEM_PROMPT})
    response = await _client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.3,
    )
    return {
        "answer": response.choices[0].message.content,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "model_used": model,
    }