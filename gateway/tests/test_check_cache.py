import time
from app.cache import check_cache, store_in_cache
def test_check_cache_returns_hit_above_threshold(mocker):
    mocker.patch("app.cache.embed_text", return_value=[0.1, 0.2, 0.3])

    mock_collection = mocker.patch("app.cache._collection")
    mock_collection.count.return_value = 1
    mock_collection.query.return_value = {
        "distances": [[0.05]],
        "metadatas": [[{
            "prompt": "What is 2+2?",
            "answer": "4",
            "created_at": time.time(),
        }]],
    }

    hit, answer, similarity = check_cache("What is two plus two?")

    assert hit == True
    assert answer == "4"

def test_check_cache_returns_miss_below_threshold(mocker):
    mocker.patch("app.cache.embed_text", return_value=[0.1, 0.2, 0.3])

    mock_collection = mocker.patch("app.cache._collection")
    mock_collection.count.return_value = 1
    mock_collection.query.return_value = {
        "distances": [[0.5]],  # similarity = 1 - 0.5 = 0.50, below 0.90 threshold
        "metadatas": [[{
            "prompt": "What is 2+2?",
            "answer": "4",
            "created_at": time.time(),
        }]],
    }

    hit, answer, similarity = check_cache("Completely unrelated question")

    assert hit == False
    assert answer is None

def test_check_cache_empty_collection(mocker):
    mock_collection = mocker.patch("app.cache._collection")
    mock_collection.count.return_value = 0

    hit, answer, similarity = check_cache("Any question")

    assert hit == False
    assert answer is None
    mock_collection.query.assert_not_called()

def test_check_cache_bypasses_time_sensitive(mocker):
    mock_collection = mocker.patch("app.cache._collection")

    hit, answer, similarity = check_cache("What is the current wait time?")

    assert hit == False
    assert answer is None
    mock_collection.count.assert_not_called()

from app.cache import check_cache, store_in_cache

def test_store_in_cache_calls_add_with_correct_data(mocker):
    mocker.patch("app.cache.embed_text", return_value=[0.1, 0.2, 0.3])
    mock_collection = mocker.patch("app.cache._collection")
    mock_collection.count.return_value = 1   # well below MAX_CACHE_ENTRIES, so nothing is evicted

    store_in_cache("What is the capital of India?", "New Delhi")

    mock_collection.add.assert_called_once()
    call_kwargs = mock_collection.add.call_args.kwargs

    assert call_kwargs["embeddings"] == [[0.1, 0.2, 0.3]]
    assert call_kwargs["metadatas"][0]["prompt"] == "What is the capital of India?"
    assert call_kwargs["metadatas"][0]["answer"] == "New Delhi"

def test_check_cache_identifier_query_blocked_across_sessions(mocker):
    mocker.patch("app.cache.embed_text", return_value=[0.1, 0.2, 0.3])

    mock_collection = mocker.patch("app.cache._collection")
    mock_collection.count.return_value = 1
    mock_collection.query.return_value = {
        "distances": [[0.05]],
        "metadatas": [[{
            "prompt": "What is the outcome of application AP1001?",
            "answer": "Approved",
            "created_at": time.time(),
            "session_id": "session-A",
        }]],
    }

    hit, answer, similarity = check_cache(
        "What is the outcome of application AP1001?", session_id="session-B"
    )

    assert hit == False


def test_check_cache_identifier_query_allowed_same_session(mocker):
    mocker.patch("app.cache.embed_text", return_value=[0.1, 0.2, 0.3])

    mock_collection = mocker.patch("app.cache._collection")
    mock_collection.count.return_value = 1
    mock_collection.query.return_value = {
        "distances": [[0.05]],
        "metadatas": [[{
            "prompt": "What is the outcome of application AP1001?",
            "answer": "Approved",
            "created_at": time.time(),
            "session_id": "session-A",
        }]],
    }

    hit, answer, similarity = check_cache(
        "What is the outcome of application AP1001?", session_id="session-A"
    )

    assert hit == True
    assert answer == "Approved"


def test_check_cache_identifier_query_blocked_without_session_id(mocker):
    mocker.patch("app.cache.embed_text", return_value=[0.1, 0.2, 0.3])

    mock_collection = mocker.patch("app.cache._collection")
    mock_collection.count.return_value = 1
    mock_collection.query.return_value = {
        "distances": [[0.05]],
        "metadatas": [[{
            "prompt": "What is the outcome of application AP1001?",
            "answer": "Approved",
            "created_at": time.time(),
            "session_id": "session-A",
        }]],
    }

    hit, answer, similarity = check_cache(
        "What is the outcome for application AP1001?", session_id=None
    )

    assert hit == False


def test_check_cache_generic_query_not_affected_by_session(mocker):
    mocker.patch("app.cache.embed_text", return_value=[0.1, 0.2, 0.3])

    mock_collection = mocker.patch("app.cache._collection")
    mock_collection.count.return_value = 1
    mock_collection.query.return_value = {
        "distances": [[0.05]],
        "metadatas": [[{
            "prompt": "What is the capital of France?",
            "answer": "Paris",
            "created_at": time.time(),
            "session_id": "session-A",
        }]],
    }

    hit, answer, similarity = check_cache(
        "What is the capital of France?", session_id="session-B"
    )

    assert hit == True
    assert answer == "Paris"