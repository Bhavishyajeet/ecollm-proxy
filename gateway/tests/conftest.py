import json
import os

# The tests must not depend on a developer's real .env. These are set before app.main is imported,
# and python-dotenv never overrides variables that are already set.
os.environ["API_KEYS_JSON"] = json.dumps({"testkey123": "org_acme", "testkey456": "org_globex"})
os.environ["GROQ_API_KEY"] = "test-key-not-real"

import pytest
from app.main import limiter


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    limiter.reset()
    yield