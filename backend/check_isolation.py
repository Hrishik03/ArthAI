"""Verify hosted Supabase isolation with two confirmed test accounts."""

from getpass import getpass
from uuid import UUID, uuid4

import httpx

from .config import load_settings

BUCKET = "arthai-documents"


def require(response, statuses, operation):
    if response.status_code not in statuses:
        raise SystemExit(f"{operation}: unexpected HTTP {response.status_code}.")


def sign_in(client, label):
    response = client.post(
        "/auth/v1/token",
        params={"grant_type": "password"},
        json={"email": input(f"{label} email: ").strip(),
              "password": getpass(f"{label} password: ")},
    )
    require(response, (200,), f"{label} sign-in")
    session = response.json()
    return str(UUID(session["user"]["id"])), {
        "Authorization": f"Bearer {session['access_token']}"
    }


def sample_pdf():
    objects = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 72 72] /Resources << >> >>",
    )
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(b"xref\n0 4\n0000000000 65535 f \n")
    for offset in offsets:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(f"trailer\n<< /Size 4 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(pdf)


def verify(client, owner, other):
    owner_id, owner_headers = owner
    _, other_headers = other
    query = {"select": "user_id", "user_id": f"eq.{owner_id}"}
    for headers, expected in ((owner_headers, [{"user_id": owner_id}]), (other_headers, [])):
        response = client.get("/rest/v1/profiles", params=query, headers=headers)
        require(response, (200,), "Profile read")
        if response.json() != expected:
            raise SystemExit("Profile check failed. Confirm both test profile rows were seeded.")

    key = f"{owner_id}/{uuid4()}.pdf"
    pdf = sample_pdf()
    response = client.post(
        f"/storage/v1/object/{BUCKET}/{key}",
        headers={**owner_headers, "Content-Type": "application/pdf"},
        content=pdf,
    )
    require(response, (200, 201), "Owner PDF upload")
    try:
        path = f"/storage/v1/object/authenticated/{BUCKET}/{key}"
        response = client.get(path, headers=owner_headers)
        require(response, (200,), "Owner PDF download")
        if response.content != pdf:
            raise SystemExit("Owner PDF did not match the fixture.")
        require(client.get(path, headers=other_headers), (400, 401, 403, 404),
                "Cross-user PDF access")
        require(client.get(f"/storage/v1/object/public/{BUCKET}/{key}"),
                (400, 401, 403, 404), "Public PDF access")
    finally:
        response = client.request(
            "DELETE", f"/storage/v1/object/{BUCKET}",
            headers=owner_headers, json={"prefixes": [key]},
        )
        if not response.is_success:
            print(f"Fixture cleanup returned HTTP {response.status_code}. Remove {key} in Storage.")


def main():
    settings = load_settings()
    if not settings.supabase_url or settings.supabase_url.scheme != "https":
        raise SystemExit("Set SUPABASE_URL to your HTTPS project URL.")
    if not settings.supabase_publishable_key:
        raise SystemExit("Set SUPABASE_PUBLISHABLE_KEY.")
    with httpx.Client(
        base_url=str(settings.supabase_url),
        headers={"apikey": settings.supabase_publishable_key.get_secret_value()},
        timeout=15,
    ) as client:
        first = sign_in(client, "User A")
        second = sign_in(client, "User B")
        if first[0] == second[0]:
            raise SystemExit("Use two different test accounts.")
        verify(client, first, second)
        verify(client, second, first)
    print("B03 isolation passed for both users.")


if __name__ == "__main__":
    main()
