# Backend setup and smoke tests

For frontend request and response examples, see [the API handoff](FRONTEND_API.md).

From the repository root, keep local settings in the ignored `backend/.env`. See [.env.example](.env.example) for variable names. Set the Supabase project URL and publishable key from the same project.

### Run the backend locally

From the repository root in PowerShell:

```powershell
py -3 -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. `GET /health` checks that the service is up. For `GET /api/v1/session`, use **Authorize** with a signed-in Supabase user's access token. A valid session returns the user's UUID. Missing or rejected tokens return 401. An unavailable Auth provider returns 503.

In a second PowerShell terminal, copy a test user's verified access token:

```powershell
.ackend\.venv\Scripts\python.exe -m backend.check_session --copy-token
```

Paste the token into Swagger's **Authorize** dialog and run `GET /api/v1/session`. Expect HTTP 200.

### Try the reading library

Apply the migrations in timestamp order. If the initial schema is already present in your development project, apply only `20261225000200_reading_writes.sql`. In Swagger UI, authorize as a test user and call these endpoints under `/api/v1`:

1. `PUT /profile` with `{"language":"hi-IN","proficiency":"beginner"}`.
2. `POST /documents` with `{"title":"Two paragraphs","text":"First paragraph.\n\nSecond paragraph."}`. For PDF import, switch the request body to multipart and provide a title and PDF file.
3. `GET /documents/{id}/sections` with the returned document ID. Open a section with `GET /sections/{id}`.
4. `PUT /sections/{id}/progress` with `{"revision":1,"offset":5,"completed":false}`. Reopen the section and check for `resume_offset: 5`.

Imports allow up to 200,000 text characters and 150 sections. Text PDFs are limited to 8 MiB and 150 pages. An image-only PDF returns a paste-text fallback before any file is uploaded.

### Try contextual reading help

Set `SARVAM_API_KEY` in `backend/.env` and restart FastAPI. Import the passage `The river bank was wet.`, then open its first section. In Swagger, call `POST /api/v1/sections/{section_id}/assistance` with:

```json
{"revision":1,"start":10,"end":14,"kind":"explanation","language":"en-IN"}
```

The selection is `bank`. Use `"kind":"translation","language":"hi-IN"` for a Hindi explanation. For speech, call `POST /api/v1/sections/{section_id}/audio` with the same revision and span plus `"language":"hi-IN"`, omitting `kind`. Download `explanation.wav` from the response and play it locally. Offsets count Unicode code points, and the end offset is exclusive.

### Try comprehension and voice answers

`GET /api/v1/languages` lists each language's native name, direction, feature support and live smoke-test coverage. Translate and voice input cover all 23 locales. Playback is available in 11. For languages outside 105B's documented set, assessment uses an English translation and keeps the original confirmed answer.

For assessment storage, add your project's `sb_secret_...` key as `SUPABASE_SECRET_KEY` in the ignored `backend/.env`, then restart FastAPI. Keep the publishable key for user authentication. This uses the existing assessment and attempt tables.

1. In authorized Swagger, call `POST /api/v1/sections/{section_id}/assessments` with `{"language":"en-IN"}`. Copy the returned assessment `id` and first question `id`.
2. For a spoken answer, call `POST /api/v1/transcriptions` with an audio file and its language (for example, `hi-IN`). Use a clip of 30 seconds or less and no more than 5 MiB. Review the transcript and correct it before submitting.
3. Call `POST /api/v1/assessments/{assessment_id}/attempts` with the example body below. Replace the question ID and answer. Generate a fresh submission UUID for each new answer with PowerShell's `[guid]::NewGuid()`; reuse it only to retry that same answer.

```json
{
  "submission_key": "d4f603f4-71e6-452a-aaad-14b1f3f51786",
  "language": "en-IN",
  "answers": [{"question_id": "COPY_THE_QUESTION_ID", "text": "Heavy rain caused the river to overflow."}]
}
```

Expect HTTP 201 with concept points, percentage, and feedback. Try equivalent answers in English and Hindi using different submission keys. For a short demo passage, the concept scores should agree.

### Try adaptive reading and spaced review

Apply `supabase/migrations/20261226000100_adaptive_learning.sql` after the B03 and B04 migrations.

1. Set your test reader to beginner and import `Evidence helps readers evaluate a claim.`. Open the section. In guided mode, `highlights` includes the offsets for unfamiliar terms such as `Evidence` and `evaluate`.
2. Request contextual help for `Evidence` with revision 1, start 0 and end 8. Then open `GET /api/v1/reviews/due` and copy the vocabulary card's ID.
3. Call `POST /api/v1/reviews/{card_id}/ratings` with a new UUID as `submission_key`, `"quality":5`, and `"assisted":false`. Expect `interval_days: 1` and `repetitions: 1`. Resend that exact body and confirm the result is identical.
4. Open `GET /api/v1/dashboard` and check your section, due-review, and mastery counts. Complete a new assessment and check that its score appears in the comprehension trend. A passing comprehension score alone does not master English vocabulary.

## I01 regression

Run the simulated backend checks from the repository root.

```powershell
.\backend\.venv\Scripts\python.exe -X utf8 -m unittest backend.test_languages backend.test_reading_flow
```

For the hosted deletion check, apply 20261228000100_document_deletion.sql. Use two test accounts and disposable documents. Verify one reader cannot open the other reader's document or remove it through the API. The delete endpoint returns the same success response for an absent or inaccessible document. Sign back in as the owner and confirm it remains. Delete a pasted passage and a text PDF as their owner. Refresh the library and verify the PDF file is gone from private Storage.
