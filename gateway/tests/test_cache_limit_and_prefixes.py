"""Tests for the cache size cap and for the narrowed negation-prefix list."""
import time
import chromadb
import pytest
import app.cache as cache
from app.cache import _has_negation_prefix_mismatch, _NEGATION_PREFIXES, _extract_negated_bases


@pytest.fixture
def small_cache(monkeypatch):
    """A throwaway in-memory collection with a limit of 20 entries; embeddings are faked."""
    collection = chromadb.EphemeralClient().create_collection(f"limit_test_{time.time_ns()}", metadata={"hnsw:space": "cosine"})
    monkeypatch.setattr(cache, "_collection", collection)
    monkeypatch.setattr(cache, "MAX_CACHE_ENTRIES", 20)
    monkeypatch.setattr(cache, "embed_text", lambda text: [float(len(text) % 7 + 1), 1.0, 0.5, float(len(text) % 3)])
    return collection


def test_cache_never_grows_past_the_limit(small_cache):
    for i in range(100):
        cache.store_in_cache(f"question number {i}", f"answer {i}")
        assert small_cache.count() <= 20


def test_oldest_entries_are_removed_first(small_cache):
    for i in range(30):
        cache.store_in_cache(f"question number {i}", f"answer {i}")
        time.sleep(0.002)
    kept = {m["prompt"] for m in small_cache.get(include=["metadatas"])["metadatas"]}
    assert "question number 29" in kept
    assert "question number 0" not in kept


def test_nothing_is_removed_below_the_limit(small_cache):
    for i in range(10):
        cache.store_in_cache(f"question number {i}", f"answer {i}")
    assert small_cache.count() == 10
    assert cache._evict_if_needed() == 0


def test_only_negating_prefixes_are_listed():
    assert set(_NEGATION_PREFIXES) == {"anti", "non", "dis", "mis", "il", "im", "in", "ir", "un"}


def test_non_negating_prefixes_no_longer_trigger_the_guard():
    assert not _has_negation_prefix_mismatch("How do I read the file?", "How do I reread the file?")
    assert not _has_negation_prefix_mismatch("What is the view of the lake?", "What is the preview of the lake?")
    assert _extract_negated_bases("an overlong report") == set()


def test_real_negating_prefixes_still_trigger_the_guard():
    assert _has_negation_prefix_mismatch("Is this legal?", "Is this illegal?")
    assert _has_negation_prefix_mismatch("Is it possible?", "Is it impossible?")
    assert _has_negation_prefix_mismatch("Is he happy?", "Is he unhappy?")
    assert _has_negation_prefix_mismatch("Is it a regular verb?", "Is it an irregular verb?")
