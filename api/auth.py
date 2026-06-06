import os

from fastapi import HTTPException, Security, status
from fastapi.security.api_key import APIKeyHeader

# API Key configuration from environment
API_KEY_NAME = "X-API-Key"
API_KEY = os.environ.get("API_KEY")

if not API_KEY:
    raise RuntimeError("API_KEY environment variable must be set for security.")

# Security header definition
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


async def require_api_key(key: str = Security(api_key_header)):
    """
    Dependency to validate the API Key in the request header.
    """
    if key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or missing API Key. Include '{API_KEY_NAME}' header.",
        )
    return key
