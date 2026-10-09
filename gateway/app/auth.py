import os
import json
from dotenv import load_dotenv
from fastapi import Header, HTTPException, Request

load_dotenv()

_raw_keys = os.getenv("API_KEYS_JSON", "{}")
API_KEYS: dict[str, str] = json.loads(_raw_keys)


def verify_api_key(request: Request, x_api_key: str = Header(...)) -> str:
    client_id = API_KEYS.get(x_api_key)
    if client_id is None:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    request.state.client_id = client_id
    return client_id