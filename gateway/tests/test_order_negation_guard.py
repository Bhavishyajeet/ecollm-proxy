import pytest
from app.cache import _has_order_or_negation_mismatch as mismatch


@pytest.mark.parametrize("a,b", [
    ("is a square a rectangle", "is a rectangle a square"),
    ("Square is a rectangle", "Rectangle is a square"),
    ("is Python faster than Java", "is Java faster than Python"),
    ("convert celsius to fahrenheit", "convert fahrenheit to celsius"),
    ("is the sky blue", "is the sky not blue"),
    ("he can't swim", "he can swim"),
    ("python with loops", "python without loops"),
])
def test_blocks_look_alike_pairs(a, b):
    assert mismatch(a, b)


@pytest.mark.parametrize("a,b", [
    ("what is the capital of france", "capital of france"),
    ("explain recursion", "what is recursion"),
    ("what is the capital of france", "france capital"),
    ("how do i reverse a string in python", "how can i reverse a string in python"),
])
def test_allows_real_paraphrases(a, b):
    assert not mismatch(a, b)