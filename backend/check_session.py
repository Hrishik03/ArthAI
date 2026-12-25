"""Check a live Supabase password sign-in and the ArthAI session endpoint."""

from getpass import getpass

import httpx
from fastapi.testclient import TestClient

from .main import app


def main() -> None:
    settings = app.state.settings
    if not settings.supabase_url or not settings.supabase_publishable_key:
        raise SystemExit("Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY first.")
    if settings.supabase_url.scheme != "https":
        raise SystemExit("Use the HTTPS Supabase project URL.")

    email = input("Test user email: ").strip()
    password = getpass("Test user password: ")
    try:
        login = httpx.post(
            f"{str(settings.supabase_url).rstrip('/')}/auth/v1/token",
            params={"grant_type": "password"},
            headers={"apikey": settings.supabase_publishable_key.get_secret_value()},
            json={"email": email, "password": password},
            timeout=10,
        )
    except httpx.RequestError:
        raise SystemExit("Could not reach Supabase Auth.") from None
    if login.status_code != 200:
        raise SystemExit(f"Supabase sign-in failed (HTTP {login.status_code}).")

    token = login.json()["access_token"]
    with TestClient(app) as client:
        result = client.get(
            "/api/v1/session", headers={"Authorization": f"Bearer {token}"}
        )
    print(f"ArthAI session check: HTTP {result.status_code}")
    if result.status_code != 200:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
