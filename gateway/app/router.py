import re

# Signals that suggest a prompt needs stronger reasoning (code, maths, long prompts).
# "class" and "proof" are only counted in a programming / maths sense, so that
# "class 12", "first class" and "proof of purchase" stay on the standard model.
_CODE_MATH_PATTERNS = [
    r"```", r"\bdef\s+\w+\(", r"\bclass\s+\w+\s*[\(:{]", r"\bimport\s+\w+", r"\$[^$]+\$", r"\\frac|\\int|\\sum",
    r"\b(integral|derivative|differentiate|integrate|eigen\w*|determinant|theorem|differential equation|big[- ]o|time complexity|algorithm|recursion|recursive)\b",
    r"\b(prove|proof)\b(?! of (purchase|address|identity|age|residence|payment))",
    r"\b(write|implement|debug|fix|refactor|optimi[sz]e|create|convert|design)\b.{0,50}\b(function|class|script|query|program|code|regex|api|schema|dockerfile|makefile|middleware|decorator|generator|unit tests?|interface)\b",
    r"\b(python|java|javascript|typescript|c\+\+|c#|sql|rust|golang|go|bash|react|flask|django|node\.?js|pandas|pytest|docker|git)\b.{0,60}\b(write|implement|debug|fix|error|traceback|bug|code|script|query|crash|conflict)\w*",
    r"\b(traceback|segfault|stack ?trace|exception|compile error)\b",
    r"\bsolve\b.{0,40}(equation|system|=|integral|inequalit|for x)", r"\b(calculate|compute|find|evaluate)\b.{0,40}(probability|determinant|derivative|integral|variance|interest|eigen)",
    r"\b(implement|write|code)\b.{0,60}\b(in|using|with) (python|java|javascript|typescript|c\+\+|c|rust|go|golang|sql|bash)\b",
    r"\bthis (code|function|loop|script|query|program)\b", r"\b(derive|show that|prove that)\b", r"\bchain rule|dy/dx|d/dx",
    r"\b(deadlock|race condition|thread[- ]safe|mutex|concurrency)\b", r"\bgiven an? (array|string|list|tree|graph|matrix)\b",
    r"\bstep by step\b.{0,40}\b(algorithm|proof|derive|solve)",
]
_COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in _CODE_MATH_PATTERNS]

LONG_PROMPT_WORD_THRESHOLD = 80


def needs_heavy_model(prompt: str) -> bool:
    if len(prompt.split()) > LONG_PROMPT_WORD_THRESHOLD:
        return True
    return any(pattern.search(prompt) for pattern in _COMPILED_PATTERNS)
