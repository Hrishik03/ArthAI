"""Check a live Supabase password sign-in and the ArthAI session endpoint."""

import argparse
import subprocess
from getpass import getpass

import httpx
from fastapi.testclient import TestClient

from .main import app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copy-token", action="store_true",
                        help="Copy the verified token to the Windows clipboard.")
    args = parser.parse_args()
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
    if args.copy_token:
        try:
            subprocess.run(["clip.exe"], input=token.encode("ascii"), check=True)
        except (OSError, subprocess.CalledProcessError):
            raise SystemExit("Could not copy the access token to the Windows clipboard.") from None
        print("Verified access token copied to clipboard.")


if __name__ == "__main__":
    main()
