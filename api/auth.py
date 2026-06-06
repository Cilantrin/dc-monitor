import os
from fastapi import Security, HTTPException, status
from fastapi.security.api_key import APIKeyHeader

# Configuración de la clave desde variables de entorno
API_KEY_NAME = "X-API-Key"
API_KEY = os.environ.get("API_KEY")

# Definición del header para la seguridad
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

async def require_api_key(key: str = Security(api_key_header)):
    """
    Dependency to validate the API Key in the request header.
    Expects: X-API-Key: dc-monitor-secret-key
    """
    if key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or missing API Key. Include '{API_KEY_NAME}' header."
        )
    return key