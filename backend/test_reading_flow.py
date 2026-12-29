"""B08 wire-contract fixtures. No external services or credentials are used."""

import json
import unittest
from unittest.mock import patch
from uuid import UUID

import httpx
from fastapi.testclient import TestClient

from .config import Settings
from .main import app

USER, DOC, SECTION, ASSESSMENT, ATTEMPT, CARD, SUBMISSION = (
    str(UUID(int=value)) for value in range(1, 8)
)
TOKEN = "fixture.user.token"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
TEXT = "Evidence helps readers evaluate a claim."
TIME = "2026-12-27T00:00:00Z"
FUTURE = "2026-12-28T00:00:00Z"
SPAN = {"revision": 1, "start": 0, "end": 8, "language": "en-IN"}
BODY = {**SPAN, "kind": "explanation"}
LEARNED = {"id": CARD, "item_type": "vocabulary", "prompt": "What does evidence mean?", "due_at": TIME}
SCHEDULE = {"id": CARD, "interval_days": 1, "repetitions": 1, "ease": 2.6, "due_at": FUTURE}


class ReadingFlowTest(unittest.TestCase):
    def setUp(self):
        self.profile = {}
        self.attempt = None
        self.assessment = None
        self.review_due = False
        self.offset = 0
        self.sarvam_calls = 0
        self.fail_sarvam = False
        self.client = self.enterContext(TestClient(app))
        self.upstream = httpx.AsyncClient(transport=httpx.MockTransport(self.upstream_response))
        self.addCleanup(self.client.portal.call, self.upstream.aclose)
        self.enterContext(patch.object(app.state, "auth_client", self.upstream))
        self.enterContext(patch.object(app.state, "settings", Settings(
            supabase_url="https://arthai.example", supabase_publishable_key="sb_publishable_fixture",
            supabase_secret_key="sb_secret_fixture", sarvam_api_key="fixture",
        )))

    def test_delete_owned_pdf_and_retry(self):
        calls = []
        exists = True

        def upstream(request):
            nonlocal exists
            path = request.url.path
            if path == "/auth/v1/user":
                return httpx.Response(200, json={"id": USER})
            calls.append((request.method, path))
            if path.startswith("/storage/"):
                self.assertEqual(json.loads(request.content), {"prefixes": [f"{USER}/{DOC}.pdf"]})
                return httpx.Response(200, json=[])
            self.assertEqual(request.url.params["user_id"], f"eq.{USER}")
            self.assertEqual(request.url.params["id"], f"eq.{DOC}")
            if request.method == "DELETE":
                exists = False
                return httpx.Response(200, json=[{"id": DOC}])
            return httpx.Response(200, json=[{"source_type": "pdf"}] if exists else [])

        client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))
        self.addCleanup(self.client.portal.call, client.aclose)
        with patch.object(app.state, "auth_client", client):
            for _ in range(2):
                response = self.client.delete(f"/api/v1/documents/{DOC}", headers=HEADERS)
                self.assertEqual(response.json(), {"deleted": True})
        self.assertEqual(calls, [
            ("GET", "/rest/v1/documents"),
            ("DELETE", "/storage/v1/object/arthai-documents"),
            ("DELETE", "/rest/v1/documents"),
            ("GET", "/rest/v1/documents"),
        ])

    def test_delete_does_not_touch_another_readers_document(self):
        other = str(UUID(int=8))

        def upstream(request):
            if request.url.path == "/auth/v1/user":
                return httpx.Response(200, json={"id": other})
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/rest/v1/documents")
            self.assertEqual(request.url.params["user_id"], f"eq.{other}")
            self.assertEqual(request.url.params["id"], f"eq.{DOC}")
            return httpx.Response(200, json=[])

        client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))
        self.addCleanup(self.client.portal.call, client.aclose)
        with patch.object(app.state, "auth_client", client):
            response = self.client.delete(f"/api/v1/documents/{DOC}", headers=HEADERS)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"deleted": True})

    def test_invalid_boundaries_are_rejected(self):
        self.api("POST", f"/sections/{SECTION}/assistance", 422, json={**BODY, "start": -1})
        self.api("POST", f"/reviews/{CARD}/ratings", 422, json={
            "submission_key": SUBMISSION, "quality": 6, "assisted": False,
        })
        self.api("DELETE", "/documents/not-a-uuid", 422)
        self.assertEqual(self.sarvam_calls, 0)

    def upstream_response(self, request):
        def ok(payload):
            return httpx.Response(200, json=payload)

        path = request.url.path
        body = json.loads(request.content) if request.content.startswith(b"{") else {}
        if request.url.host == "api.sarvam.ai":
            self.assertNotIn("Authorization", request.headers)
            self.assertNotIn("apikey", request.headers)
            self.sarvam_calls += 1
            if self.fail_sarvam:
                raise httpx.ReadTimeout("Fixture timeout")
            if path == "/speech-to-text":
                return ok({"transcript": "Evidence."})
            content = {
                "text": "Evidence is information that supports a claim.",
                "question": "What helps readers evaluate a claim?",
                "criteria": [{"concept": "Evidence", "evidence": "Evidence"}],
                "scores": [2], "feedback": "Correct.",
            }
            return ok({"choices": [{"message": {"content": json.dumps(content)}}]})

        if path == "/auth/v1/user":
            if request.headers.get("Authorization") != HEADERS["Authorization"]:
                return httpx.Response(401, json={"message": "Expired fixture token"})
            return ok({"id": USER})
        if path == "/rest/v1/review_cards" and request.url.params.get("select") == "due_at":
            self.assertEqual(request.headers["Authorization"], HEADERS["Authorization"])
            self.assertEqual(request.url.params["order"], "due_at.asc")
            self.assertEqual(request.url.params["limit"], "1")
            self.assertTrue(request.url.params["due_at"].startswith("gt."))
            return ok([{"due_at": FUTURE}] if self.review_due else [])
        if request.headers["apikey"] == "sb_secret_fixture":
            self.assertNotIn("Authorization", request.headers)
            if request.method == "GET":
                self.assertEqual(request.url.params["user_id"], f"eq.{USER}")
            else:
                self.assertEqual(body["user_id"], USER)
        else:
            self.assertEqual(request.headers["Authorization"], HEADERS["Authorization"])

        if path.endswith("/save_reading_profile"):
            self.profile = {"language": body["p_language"], "proficiency": body["p_proficiency"],
                            "suggested_mode": "guided", "override_mode": body["p_override"]}
            return ok(self.profile)
        if path.endswith("/profiles"):
            return ok([self.profile] if self.profile else [])
        if path.endswith("/import_reading_document"):
            self.assertEqual(body["p_sections"], [TEXT])
            return ok({"id": DOC, "section_count": 1})
        if path.endswith("/documents"):
            return ok([{"id": DOC, "title": "Fixture", "created_at": TIME, "source_type": "paste"}])
        if path.endswith("/reading_resume"):
            return ok([])
        if path.endswith("/sections"):
            return ok([{"id": SECTION, "ordinal": 0, "text": TEXT, "revision": 1}])
        if path.endswith("/mastery"):
            return ok([])
        if path.endswith("/reading_progress"):
            return ok([{"resume_offset": self.offset}])
        if path.endswith("/save_reading_progress"):
            self.offset = body["p_offset"]
            return ok({"section_id": SECTION, "resume_offset": self.offset, "completed_at": None})
        if path.endswith("/record_reading_lookup"):
            self.review_due = True
            return ok(True)
        if path.endswith("/assessments"):
            if request.method == "POST":
                self.assessment = {**body, "id": ASSESSMENT}
            return ok([self.assessment])
        if path.endswith("/attempts"):
            if request.method == "POST":
                self.attempt = {**body, "id": ATTEMPT}
            return ok([self.attempt] if self.attempt else [])
        if path.endswith("/review_cards"):
            return ok([LEARNED] if self.review_due else [])
        if path.endswith("/rate_reading_review"):
            self.review_due = False
            return ok(SCHEDULE)
        if path.endswith("/reading_dashboard"):
            return ok({"section_count": 1, "completed_sections": 0, "mastered_words": 0,
                       "due_reviews": int(self.review_due),
                       "comprehension_trend": [{"section_id": SECTION, "created_at": TIME, "percentage": 100}]})
        self.fail(f"Unexpected provider request: {request.method} {path}")

    def api(self, method, path, status=200, **kwargs):
        response = self.client.request(method, f"/api/v1{path}", headers=HEADERS, **kwargs)
        self.assertEqual(response.status_code, status, response.text)
        return response.json()

    def test_recent_review_history(self):
        entry = {"prompt": "Evidence", "item_type": "vocabulary", "reviewed_at": TIME,
                 "quality": 4, "assisted": False, "next_due_at": FUTURE}

        def upstream(request):
            if request.url.path == "/auth/v1/user":
                return httpx.Response(200, json={"id": USER})
            self.assertEqual(request.url.path, "/rest/v1/rpc/recent_reading_reviews")
            self.assertEqual(request.headers["Authorization"], HEADERS["Authorization"])
            return httpx.Response(200, json=[entry])

        client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))
        self.addCleanup(self.client.portal.call, client.aclose)
        with patch.object(app.state, "auth_client", client):
            self.assertEqual(self.api("GET", "/reviews/history"), [entry])

    def test_next_review_schedule(self):
        self.assertIsNone(self.api("GET", "/reviews/next")["due_at"])
        self.review_due = True
        self.assertEqual(self.api("GET", "/reviews/next")["due_at"], FUTURE)

    def test_private_api_cache_control(self):
        for headers, status in [(HEADERS, 200), ({}, 401)]:
            response = self.client.get("/api/v1/session", headers=headers)
            self.assertEqual(response.status_code, status)
            self.assertEqual(response.headers["cache-control"], "private, no-store")

        response = self.client.get("/api/v1/languages")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("cache-control", response.headers)

    def test_signed_in_reading_loop(self):
        self.assertEqual(len(self.api("GET", "/languages")), 23)
        self.assertEqual(self.api("GET", "/session"), {"id": USER})
        self.assertEqual(self.api("PUT", "/profile", json={
            "language": "en-IN", "proficiency": "beginner",
        })["effective_mode"], "guided")
        self.assertEqual(self.api("POST", "/documents", 201, json={
            "title": "Fixture", "text": TEXT,
        }), {"id": DOC, "section_count": 1})
        self.assertEqual(self.api("GET", "/documents")["items"][0]["id"], DOC)
        self.assertEqual(self.api("GET", f"/documents/{DOC}/sections")["items"][0]["id"], SECTION)
        self.assertIn([0, 8], self.api("GET", f"/sections/{SECTION}")["highlights"])
        self.api("PUT", f"/sections/{SECTION}/progress", json={
            "revision": 1, "offset": 8, "completed": False,
        })
        self.assertEqual(self.api("GET", f"/sections/{SECTION}")["resume_offset"], 8)
        self.assertEqual(self.api("POST", f"/sections/{SECTION}/assistance", json=BODY)["kind"], "explanation")
        self.api("POST", f"/sections/{SECTION}/assistance", json=BODY)
        self.assertEqual(self.sarvam_calls, 1)
        question = self.api("POST", f"/sections/{SECTION}/assessments", 201, json={"language": "en-IN"})
        self.assertNotIn("rubric", question)
        transcription = self.api("POST", "/transcriptions", files={"audio": ("answer.wav", b"fixture")},
                                 data={"language": "en-IN"})
        answer = {"submission_key": SUBMISSION, "language": "en-IN",
                  "answers": [{"question_id": question["questions"][0]["id"], "text": transcription["transcript"]}]}
        attempt_path = f"/assessments/{question['id']}/attempts"
        attempt = self.api("POST", attempt_path, 201, json=answer)
        self.assertEqual(attempt["percentage"], 100)
        model_calls = self.sarvam_calls
        self.assertEqual(self.api("POST", attempt_path, 201, json=answer), attempt)
        self.assertEqual(self.sarvam_calls, model_calls)
        self.assertEqual(self.api("GET", "/reviews/due")["items"], [LEARNED])
        rating = {"submission_key": SUBMISSION, "quality": 5}
        for _ in range(2):
            self.assertEqual(self.api("POST", f"/reviews/{CARD}/ratings", json=rating), SCHEDULE)
        self.assertEqual(self.api("GET", "/reviews/due")["items"], [])
        dashboard = self.api("GET", "/dashboard")
        self.assertEqual(dashboard["comprehension_trend"][0]["percentage"], attempt["percentage"])
        self.assertEqual(dashboard["mastered_words"], 0)

    def test_auth_stale_revision_and_provider_failure(self):
        for headers in ({}, {"Authorization": "Bearer expired.fake.token"}):
            response = self.client.get("/api/v1/documents", headers=headers)
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.headers["www-authenticate"], "Bearer")
            self.assertEqual(response.json()["error"]["code"], "invalid_session")
        path = f"/sections/{SECTION}/assistance"
        self.assertEqual(self.api("POST", path, 409, json={**BODY, "revision": 2})["error"]["code"],
                         "stale_revision")
        self.assertEqual(self.sarvam_calls, 0)
        self.fail_sarvam = True
        error = self.api("POST", path, 503, json=BODY)["error"]
        self.assertEqual(error["code"], "service_unavailable")
        self.assertTrue(error["retryable"])
        self.assertFalse(self.review_due)
        self.assertEqual(self.api("GET", f"/sections/{SECTION}")["text"], TEXT)
