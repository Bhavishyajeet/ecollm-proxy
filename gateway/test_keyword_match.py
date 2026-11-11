import re

KEYWORDS = [
    "today", "now", "current", "currently", "right now",
    "wait time", "queue", "status", "deadline", "due date",
    "live", "latest", "this week", "token number",
]

def old_check(prompt):
    lowered = prompt.lower()
    return any(k in lowered for k in KEYWORDS)

PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in KEYWORDS) + r")(?:e?s)?\b",
    re.IGNORECASE,
)

def new_check(prompt):
    return bool(PATTERN.search(prompt))

# (prompt, should the cache be bypassed?)
CASES = [
    ("what do you know about photosynthesis", False),
    ("explain knowledge graphs", False),
    ("how do I deliver a package", False),
    ("what is the capital of France", False),
    ("what is the status of my application", True),
    ("what is the current wait time", True),
    ("is the office open right now", True),
    ("what is the latest version", True),
    ("when is the deadline", True),
    ("what are the deadlines this week", True),
    ("what are the statuses of these orders", True),
    ("what are the deadlines", True),
    ("how many lives does a cat have", False),
]

for prompt, expected in CASES:
    o, n = old_check(prompt), new_check(prompt)
    flag = "" if n == expected else "   <-- new_check WRONG"
    print(f"old={o!s:5} new={n!s:5} expected={expected!s:5} | {prompt}{flag}")