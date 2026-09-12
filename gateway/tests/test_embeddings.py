from app.embeddings import embed_text


def test_embed_text_returns_list_of_floats():
    result = embed_text("What is the capital of France?")
    assert isinstance(result, list)
    assert all(isinstance(x, float) for x in result)


def test_embed_text_is_normalized():
    result = embed_text("Some sample sentence")
    magnitude = sum(x ** 2 for x in result) ** 0.5
    assert abs(magnitude - 1.0) < 0.01