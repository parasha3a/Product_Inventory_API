from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.config import get_settings


async def verify_api_key(x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None) -> str:
    """Простая защита: клиент передаёт секретный ключ в заголовке X-API-Key."""
    if not x_api_key or x_api_key != get_settings().api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный или отсутствующий API-ключ. Укажите заголовок X-API-Key.",
        )
    return x_api_key


ApiKeyDep = Annotated[str, Depends(verify_api_key)]
