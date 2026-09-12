from app.cache import _extract_entities
from app.cache import _extract_entities, _has_category_mismatch, _is_time_sensitive
from app.cache import _extract_entities, _has_category_mismatch


def test_different_application_numbers():
    prompt1 = "What is the status of application APP12345?"
    prompt2 = "What is the status of application APP67890?"

    entities1 = _extract_entities(prompt1)
    entities2 = _extract_entities(prompt2)

    assert entities1 != entities2

def test_no_numeric_entities():
    prompt = "What is the capital of France?"
    entities = _extract_entities(prompt)
    assert entities == set()

def test_category_mismatch_country():
    prompt1 = "What is the capital of Punjab, India?"
    prompt2 = "What is the capital of Punjab, Pakistan?"
    assert _has_category_mismatch(prompt1, prompt2) == True

def test_no_mismatch_same_country():
    prompt1 = "What is the population of Delhi, India?"
    prompt2 = "What is the weather in Delhi, India?"
    assert _has_category_mismatch(prompt1, prompt2) == False

def test_no_mismatch_no_countries_mentioned():
    prompt1 = "What is the boiling point of water?"
    prompt2 = "How do I reset my password?"
    assert _has_category_mismatch(prompt1, prompt2) == False

def test_time_sensitive_keyword_detected():
    prompt = "What is the current wait time for my application?"
    assert _is_time_sensitive(prompt) == True

def test_not_time_sensitive():
    prompt = "What is the capital of France?"
    assert _is_time_sensitive(prompt) == False