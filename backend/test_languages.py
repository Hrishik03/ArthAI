import json
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from .assessment import AssessmentStore
from .assistance import Sarvam
from .auth import SessionUser, require_user
from .main import app
from .reading import ReadingStore


class LanguageTests(unittest.TestCase):
    def test_registry_and_audio_gate(self):
        ident = uuid4()
        with patch.dict(app.dependency_overrides, {
            require_user: lambda: SessionUser(id=ident), ReadingStore: lambda: None,
        }), TestClient(app) as client:
            rows = client.get("/api/v1/languages").json()
            blocked = client.post(f"/api/v1/sections/{ident}/audio", json={
                "revision": 1, "start": 0, "end": 1, "language": "ur-IN",
            })
        self.assertEqual(blocked.status_code, 422)
        self.assertEqual(len({row["code"] for row in rows}), 23)
        self.assertTrue(all(row["translation"] and row["voice_input"] for row in rows))
        self.assertEqual(sum(row["audio_explanations"] for row in rows), 11)
        self.assertEqual(sum(row["comprehension"] == "direct" for row in rows), 11)
        urdu = next(row for row in rows if row["code"] == "ur-IN")
        self.assertEqual(urdu["direction"], "rtl")
        self.assertFalse(urdu["audio_explanations"])
        self.assertNotIn("voice_input", urdu["live_verified"])
        self.assertNotEqual(urdu["native_name"], urdu["english_name"])

    def test_equivalent_direct_and_translated_answers_keep_original(self):
        question_id, assessment_id = str(uuid4()), str(uuid4())
        written, translations = [], []
        urdu = "تیز بارش سے دریا میں سیلاب آیا۔"
        hindi = "तेज़ बारिश से नदी में बाढ़ आई।"
        english = "Heavy rain caused the river to flood."

        class Store:
            async def owned(self, table, **filters):
                if table == "assessments":
                    return {"section_id": str(uuid4()), "revision": 1,
                            "questions": [{"id": question_id, "text": "What caused the flood?"}],
                            "rubric": {"criteria": [{"concept": "heavy rain", "evidence": english}]}}
                if table == "sections":
                    return {"revision": 1}
                return None

            async def insert(self, table, values, **kwargs):
                written.append(values)
                return {"id": str(uuid4()), **values}

        async def translate(_, text, target, *, source="en-IN"):
            if source == target:
                return text
            translations.append((source, target))
            return english if source == "ur-IN" else "درست جواب۔"

        async def grade(_, schema, instructions, payload):
            self.assertIn(payload["answer"], (english, hindi))
            return schema(scores=[2], feedback="Correct cause.")

        with patch.dict(app.dependency_overrides, {AssessmentStore: Store}), \
             patch.object(Sarvam, "translate", translate), patch.object(Sarvam, "structured", grade), \
             TestClient(app) as client:
            for language, answer in [("en-IN", english), ("hi-IN", hindi), ("ur-IN", urdu)]:
                result = client.post(f"/api/v1/assessments/{assessment_id}/attempts", json={
                    "submission_key": str(uuid4()), "language": language,
                    "answers": [{"question_id": question_id, "text": answer}],
                })
                self.assertEqual(result.status_code, 201, result.text)
                self.assertEqual(result.json()["percentage"], 100)
                self.assertEqual(json.loads(written[-1]["confirmed_text"])["text"], answer)
        self.assertEqual(translations, [("ur-IN", "en-IN"), ("en-IN", "ur-IN")])
