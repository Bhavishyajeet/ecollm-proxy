import logging

from fastapi.testclient import TestClient
from app.main import app
import groq

client = TestClient(app)

AUTH_HEADERS = {"X-API-Key": "testkey123"}


def test_chat_cache_hit(mocker):
    mocker.patch("app.main.check_cache", return_value=(True, "New Delhi", 0.95))

    response = client.post("/chat", json={"prompt": "What is the capital of India?"}, headers=AUTH_HEADERS)

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "New Delhi"
    assert data["source"] == "cache"

def test_chat_cache_miss_calls_groq(mocker):
    mocker.patch("app.main.check_cache", return_value=(False, None, 0.3))
    mocker.patch("app.main.needs_heavy_model", return_value=False)
    mocker.patch("app.main.ask_groq", return_value={
        "answer": "Paris",
        "model_used": "openai/gpt-oss-20b",
        "prompt_tokens": 10,
        "completion_tokens": 5,
    })
    mocker.patch("app.main.store_in_cache")

    response = client.post("/chat", json={"prompt": "What is the capital of France?"}, headers=AUTH_HEADERS)

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "Paris"
    assert data["source"] == "groq_standard"
    assert data["model_used"] == "openai/gpt-oss-20b"

def test_stats_endpoint_returns_expected_keys():
    response = client.get("/stats", headers=AUTH_HEADERS)

    assert response.status_code == 200
    data = response.json()
    assert "total_requests" in data
    assert "cache_hit_rate_percent" in data
    assert "total_rupees_saved" in data

def test_chat_returns_429_on_rate_limit(mocker):
    mocker.patch("app.main.check_cache", return_value=(False, None, 0.3))
    mocker.patch("app.main.needs_heavy_model", return_value=False)
    mocker.patch(
        "app.main.ask_groq",
        side_effect=groq.RateLimitError(
            message="rate limited", response=mocker.MagicMock(), body=None
        ),
    )

    response = client.post("/chat", json={"prompt": "What is the capital of France?"}, headers=AUTH_HEADERS)

    assert response.status_code == 429

def test_chat_returns_504_on_timeout(mocker):
    mocker.patch("app.main.check_cache", return_value=(False, None, 0.3))
    mocker.patch("app.main.needs_heavy_model", return_value=False)
    mocker.patch("app.main.ask_groq", side_effect=groq.APITimeoutError(request=mocker.MagicMock()))

    response = client.post("/chat", json={"prompt": "What is the capital of France?"}, headers=AUTH_HEADERS)

    assert response.status_code == 504


def test_chat_returns_503_on_connection_error(mocker):
    mocker.patch("app.main.check_cache", return_value=(False, None, 0.3))
    mocker.patch("app.main.needs_heavy_model", return_value=False)
    mocker.patch("app.main.ask_groq", side_effect=groq.APIConnectionError(request=mocker.MagicMock()))

    response = client.post("/chat", json={"prompt": "What is the capital of France?"}, headers=AUTH_HEADERS)

    assert response.status_code == 503


def test_chat_returns_500_on_authentication_error(mocker):
    mocker.patch("app.main.check_cache", return_value=(False, None, 0.3))
    mocker.patch("app.main.needs_heavy_model", return_value=False)
    mocker.patch(
        "app.main.ask_groq",
        side_effect=groq.AuthenticationError(
            message="invalid key", response=mocker.MagicMock(), body=None
        ),
    )

    response = client.post("/chat", json={"prompt": "What is the capital of France?"}, headers=AUTH_HEADERS)

    assert response.status_code == 500

def test_chat_rejects_empty_prompt():
    response = client.post("/chat", json={"prompt": ""}, headers=AUTH_HEADERS)
    assert response.status_code == 422


def test_chat_rejects_whitespace_only_prompt():
    response = client.post("/chat", json={"prompt": "     "}, headers=AUTH_HEADERS)
    assert response.status_code == 422


def test_chat_rejects_oversized_prompt():
    long_prompt = "a" * 2001
    response = client.post("/chat", json={"prompt": long_prompt}, headers=AUTH_HEADERS)
    assert response.status_code == 422

def test_chat_passes_session_id_to_cache_functions(mocker):
    mock_check_cache = mocker.patch("app.main.check_cache", return_value=(False, None, 0.3))
    mocker.patch("app.main.needs_heavy_model", return_value=False)
    mocker.patch("app.main.ask_groq", return_value={
        "answer": "Paris",
        "model_used": "openai/gpt-oss-20b",
        "prompt_tokens": 10,
        "completion_tokens": 5,
    })
    mock_store_in_cache = mocker.patch("app.main.store_in_cache")

    client.post(
        "/chat",
        json={"prompt": "What is the capital of France?", "session_id": "session-XYZ"},
        headers=AUTH_HEADERS,
    )

    mock_check_cache.assert_called_once_with("What is the capital of France?", session_id="session-XYZ")
    mock_store_in_cache.assert_called_once_with("What is the capital of France?", "Paris", session_id="session-XYZ")


def test_chat_missing_api_key_returns_422():
    response = client.post("/chat", json={"prompt": "What is the capital of France?"})
    assert response.status_code == 422


def test_chat_invalid_api_key_returns_401():
    response = client.post(
        "/chat",
        json={"prompt": "What is the capital of France?"},
        headers={"X-API-Key": "not-a-real-key"},
    )
    assert response.status_code == 401

def test_chat_rate_limit_is_per_client(mocker):
    mocker.patch.dict("app.auth.API_KEYS", {"keyA": "client_a", "keyB": "client_b"})
    mocker.patch("app.main.check_cache", return_value=(True, "cached", 0.99))

    headers_a = {"X-API-Key": "keyA"}
    headers_b = {"X-API-Key": "keyB"}
    body = {"prompt": "hello there"}

    for _ in range(10):
        assert client.post("/chat", json=body, headers=headers_a).status_code == 200

    assert client.post("/chat", json=body, headers=headers_a).status_code == 429
    assert client.post("/chat", json=body, headers=headers_b).status_code == 200

def test_stats_are_isolated_per_client(mocker):
    mocker.patch.dict("app.auth.API_KEYS", {"keyS1": "stats_a", "keyS2": "stats_b"})
    mocker.patch("app.main.check_cache", return_value=(True, "cached", 0.99))

    headers_a = {"X-API-Key": "keyS1"}
    headers_b = {"X-API-Key": "keyS2"}
    body = {"prompt": "hello there"}

    for _ in range(3):
        assert client.post("/chat", json=body, headers=headers_a).status_code == 200
    assert client.post("/chat", json=body, headers=headers_b).status_code == 200

    stats_a = client.get("/stats", headers=headers_a).json()
    stats_b = client.get("/stats", headers=headers_b).json()

    assert stats_a["total_requests"] == 3
    assert stats_a["cache_hits"] == 3
    assert stats_b["total_requests"] == 1
    assert stats_b["cache_hits"] == 1



def test_failed_auth_is_logged_without_leaking_key(caplog):
    secret_guess = "super-secret-wrong-key"

    with caplog.at_level(logging.WARNING, logger="app.auth"):
        response = client.post(
            "/chat",
            json={"prompt": "hi"},
            headers={"X-API-Key": secret_guess},
        )

    assert response.status_code == 401
    assert "Failed auth attempt" in caplog.text
    assert f"key_length={len(secret_guess)}" in caplog.text
    assert secret_guess not in caplog.text