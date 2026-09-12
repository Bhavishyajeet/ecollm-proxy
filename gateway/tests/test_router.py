from app.router import needs_heavy_model


def test_long_prompt_needs_heavy_model():
    long_prompt = "word " * 81
    assert needs_heavy_model(long_prompt) == True


def test_short_plain_prompt_does_not_need_heavy_model():
    prompt = "What is the capital of France?"
    assert needs_heavy_model(prompt) == False


def test_code_pattern_triggers_heavy_model():
    prompt = "Can you fix this: def calculate(x, y):"
    assert needs_heavy_model(prompt) == True


def test_math_keyword_triggers_heavy_model():
    prompt = "Explain the fundamental theorem of calculus"
    assert needs_heavy_model(prompt) == True