import re

# Signals that suggest a prompt needs stronger reasoning
_CODE_MATH_PATTERNS = [
    r"\bdef\s+\w+\(",                    # python function definition
    r"\bclass\s+\w+",                    # class definition
    r"```",                              # markdown code fence
    r"\b(integral|derivative|matrix|theorem|proof)\b",
    r"\b(algorithm|recursion|complexity|big[- ]o)\b",
]
_COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in _CODE_MATH_PATTERNS]

LONG_PROMPT_WORD_THRESHOLD = 80


def needs_heavy_model(prompt: str) -> bool:
    if len(prompt.split()) > LONG_PROMPT_WORD_THRESHOLD:
        return True
    return any(pattern.search(prompt) for pattern in _COMPILED_PATTERNS)