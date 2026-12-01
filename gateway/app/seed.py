import asyncio
import logging
import os
from pathlib import Path

from app.cache import check_cache, store_in_cache
from app.llm_client import ask_groq
from app.router import needs_heavy_model

log = logging.getLogger("seed")


async def seed_cache():
    path = Path(os.getenv("SEED_FILE", "seed_prompts.txt"))
    if not path.exists():
        log.warning("seed file %s not found, skipping", path)
        return
    prompts = [p.strip() for p in path.read_text(encoding="utf-8").splitlines() if p.strip()]
    stored = 0
    for prompt in prompts:
        try:
            is_hit, _, _ = check_cache(prompt)
            if is_hit:
                continue
            result = await ask_groq(prompt, use_heavy=needs_heavy_model(prompt))
            if result.get("answer"):
                store_in_cache(prompt, result["answer"])
                stored += 1
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.warning("seed skipped %r: %s", prompt, exc)
        await asyncio.sleep(1)
    log.info("seeded %d of %d prompts", stored, len(prompts))
