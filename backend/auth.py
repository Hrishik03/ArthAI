from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

bearer = HTTPBearer(auto_error=False)


class SessionUser(BaseModel):
    id: UUID


def invalid_session() -> HTTPException:
    return HTTPException(
        401, "A valid Supabase session is required.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def require_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> SessionUser:
    if credentials is None or len(credentials.credentials.split(".")) != 3:
        raise invalid_session()

    settings = request.app.state.settings
    unavailable = HTTPException(503, "Session verification is temporarily unavailable.")
    if settings.supabase_url is None or settings.supabase_publishable_key is None:
        raise unavailable

    try:
        response = await request.app.state.auth_client.get(
            f"{str(settings.supabase_url).rstrip('/')}/auth/v1/user",
            headers={
                "apikey": settings.supabase_publishable_key.get_secret_value(),
                "Authorization": f"Bearer {credentials.credentials}",
            },
        )
        if response.status_code in (401, 403):
            raise invalid_session()
        if response.status_code != 200:
            raise unavailable
        return SessionUser.model_validate_json(response.content)
    except (httpx.RequestError, ValueError):
        raise unavailable from None
