import pytest
from app.llm_client import ask_groq


@pytest.mark.asyncio
async def test_ask_groq_returns_standard_model_response(mocker):
    mock_response = mocker.MagicMock()
    mock_response.choices[0].message.content = "Paris"
    mock_response.usage.prompt_tokens = 12
    mock_response.usage.completion_tokens = 3

    mocker.patch("app.llm_client._client.chat.completions.create", return_value=mock_response)

    result = await ask_groq("What is the capital of France?", use_heavy=False)

    assert result["answer"] == "Paris"
    assert result["prompt_tokens"] == 12
    assert result["completion_tokens"] == 3
    assert result["model_used"] == "openai/gpt-oss-20b"

@pytest.mark.asyncio
async def test_ask_groq_returns_heavy_model_response(mocker):
    mock_response = mocker.MagicMock()
    mock_response.choices[0].message.content = "Detailed explanation here"
    mock_response.usage.prompt_tokens = 20
    mock_response.usage.completion_tokens = 100

    mocker.patch("app.llm_client._client.chat.completions.create", return_value=mock_response)

    result = await ask_groq("Explain quantum entanglement in depth", use_heavy=True)

    assert result["model_used"] == "openai/gpt-oss-120b"
    assert result["answer"] == "Detailed explanation here"