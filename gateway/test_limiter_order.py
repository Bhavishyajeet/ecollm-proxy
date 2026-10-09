from fastapi import FastAPI, Depends, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded


def verify_dep(request: Request):
    print("DEP RAN")
    key = request.headers.get("X-API-Key", "none")
    request.state.client_id = key
    return key


def key_func(request: Request):
    print("KEY_FUNC RAN ->", getattr(request.state, "client_id", "NOT SET"))
    return getattr(request.state, "client_id", "NOT SET")


limiter = Limiter(key_func=key_func)
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.get("/ping")
@limiter.limit("2/minute")
async def ping(request: Request, client_id: str = Depends(verify_dep)):
    print("ENDPOINT RAN")
    return {"client": client_id}