from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_chat_cache_hit(mocker):
    mocker.patch("app.main.check_cache", return_value=(True, "New Delhi", 0.95))

    response = client.post("/chat", json={"prompt": "What is the capital of India?"})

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

    response = client.post("/chat", json={"prompt": "What is the capital of France?"})

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "Paris"
    assert data["source"] == "groq_standard"
    assert data["model_used"] == "openai/gpt-oss-20b"

def test_stats_endpoint_returns_expected_keys():
    response = client.get("/stats")

    assert response.status_code == 200
    data = response.json()
    assert "total_requests" in data
    assert "cache_hit_rate_percent" in data
    assert "total_rupees_saved" in data