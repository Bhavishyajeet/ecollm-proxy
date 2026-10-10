import os
import json
import logging
from dotenv import load_dotenv
from fastapi import Header, HTTPException, Request

load_dotenv()

logger = logging.getLogger(__name__)

_raw_keys = os.getenv("API_KEYS_JSON", "{}")
API_KEYS: dict[str, str] = json.loads(_raw_keys)


def verify_api_key(request: Request, x_api_key: str = Header(...)) -> str:
    client_id = API_KEYS.get(x_api_key)
    if client_id is None:
        client_ip = request.client.host if request.client else "unknown"
        logger.warning("Failed auth attempt from ip=%s, key_length=%d", client_ip, len(x_api_key))
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    request.state.client_id = client_id
    return client_id