"""Tests for the December 2026 benchmark fixes."""
from app.cache import (_has_antonym_mismatch, _has_negation_prefix_mismatch, _extract_confusable_terms,
                       _COUNTRIES, _INDIAN_STATES_UTS, _candidate_rejections, _private_entities)
from app.router import needs_heavy_model


def test_short_country_names_match_whole_words_only():
    assert _extract_confusable_terms("How do I score a goal in football?", _INDIAN_STATES_UTS) == set()
    assert _extract_confusable_terms("Which state is Goa in?", _INDIAN_STATES_UTS) == {"goa"}
    assert "uk" not in _extract_confusable_terms("What is the capital of Ukraine?", _COUNTRIES)


def test_antonym_whole_word_not_substring():
    assert not _has_antonym_mismatch("How do I know my grade?", "How do I find my grade?")
    assert not _has_antonym_mismatch("Is this a good plan?", "Is this a go plan?")


def test_antonym_still_matches_word_endings():
    assert _has_antonym_mismatch("What is the largest planet?", "What is the smallest planet?")


def test_negation_prefix_needs_whole_word_base():
    assert _has_negation_prefix_mismatch("Is this possible?", "Is this impossible?")
    assert not _has_negation_prefix_mismatch("Where is the doorway?", "Is this an indoor event?")


def test_http_status_code_is_public_but_must_match():
    a = "What does error 429 mean?"
    assert _private_entities(a) == set()
    same = _candidate_rejections("What is a 429 response?", a, "user2", "user1")
    assert not any(same)
    other = _candidate_rejections("What does error 500 mean?", a, "user2", "user1")
    assert other[0]


def test_private_identifier_still_needs_same_session():
    a = "What is the status of application 12345?"
    assert _candidate_rejections(a, a, "user2", "user1")[1]
    assert not any(_candidate_rejections(a, a, "user1", "user1"))


def test_three_digit_number_without_http_context_stays_private():
    assert _private_entities("Is room 204 free?") == {"204"}


def test_router_does_not_treat_plain_english_as_code():
    for p in ["How I become the topper in class 12?", "How do I get a proof of purchase?", "Why is first class so expensive?"]:
        assert not needs_heavy_model(p)


def test_router_sends_code_and_maths_to_heavy():
    for p in ["Write a SQL query that returns the top 3 departments.", "Solve 3x^2 - 7x + 2 = 0 and check both roots.",
              "Fix this code: for i in range(10) print(i)", "Prove that there are infinitely many primes."]:
        assert needs_heavy_model(p)


def test_year_is_public_but_must_match():
    a = "Who won the world cup in 2018?"
    assert _private_entities(a) == set()
    assert not any(_candidate_rejections("Which team won the world cup in 2018?", a, "u2", "u1"))
    assert _candidate_rejections("Who won the world cup in 2022?", a, "u2", "u1")[0]
    assert _private_entities("Is student 20214455 registered?") == {"20214455"}
