from app.cache import _extract_entities, _has_category_mismatch, _is_time_sensitive, _has_antonym_mismatch, _has_negation_prefix_mismatch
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

def test_entities_case_insensitive():
    prompt1 = "Check status of app12345"
    prompt2 = "Check status of APP12345"
    entities1 = _extract_entities(prompt1)
    entities2 = _extract_entities(prompt2)
    assert entities1 == entities2

def test_entities_ignores_short_digit_tokens():
    prompt = "Room B12 is on the second floor"
    entities = _extract_entities(prompt)
    assert entities == set()

def test_category_mismatch_case_insensitive():
    prompt1 = "Capital of PUNJAB, INDIA?"
    prompt2 = "Capital of Punjab, Pakistan?"
    assert _has_category_mismatch(prompt1, prompt2) == True

def test_antonym_mismatch_detected():
    prompt1 = "What is the largest state in India?"
    prompt2 = "What is the smallest state in India?"
    assert _has_antonym_mismatch(prompt1, prompt2) == True


def test_no_antonym_mismatch_same_word():
    prompt1 = "What is the largest state in India?"
    prompt2 = "Tell me about the largest state in India"
    assert _has_antonym_mismatch(prompt1, prompt2) == False


def test_no_antonym_mismatch_no_antonyms_present():
    prompt1 = "What is the capital of France?"
    prompt2 = "How do I apply for a passport?"
    assert _has_antonym_mismatch(prompt1, prompt2) == False

def test_negation_prefix_mismatch_detected():
    prompt1 = "Is smoking legal in public parks?"
    prompt2 = "Is smoking illegal in public parks?"
    assert _has_negation_prefix_mismatch(prompt1, prompt2) == True


def test_no_negation_mismatch_both_negated():
    prompt1 = "Is it illegal to park here?"
    prompt2 = "Why is it illegal to park here?"
    assert _has_negation_prefix_mismatch(prompt1, prompt2) == False


def test_no_negation_mismatch_no_prefix_words():
    prompt1 = "What is the capital of France?"
    prompt2 = "How do I apply for a passport?"
    assert _has_negation_prefix_mismatch(prompt1, prompt2) == False


def test_negation_prefix_false_positive_check_india():
    prompt1 = "What is the capital of India?"
    prompt2 = "What is a good side dish?"
    assert _has_negation_prefix_mismatch(prompt1, prompt2) == False

def test_know_does_not_trigger_time_sensitive():
    # "know" contains "now" as a substring; whole-word matching must not flag it
    assert _is_time_sensitive("what do you know about photosynthesis") is False


def test_deliver_does_not_trigger_time_sensitive():
    # "deliver" contains "live" as a substring
    assert _is_time_sensitive("how do I deliver a package") is False


def test_plural_keyword_is_time_sensitive():
    # plural forms must still bypass the cache ("statuses", "deadlines")
    assert _is_time_sensitive("what are the statuses of these orders") is True
    assert _is_time_sensitive("what are the deadlines") is True


def test_plural_suffix_known_false_positive():
    # Accepted trade-off: the optional plural suffix also matches "lives".
    # This costs one extra LLM call (cache bypass), never a wrong cache hit.
    assert _is_time_sensitive("how many lives does a cat have") is True