# ArthAI frontend API handoff

The v1 contract below covers the reading flow. FastAPI serves interactive API docs at `/docs` and the schema at `/openapi.json`. See [backend setup and smoke tests](BACKEND_TESTING.md) for the live development project.

## Session and preferences

Set `ALLOWED_FRONTEND_ORIGIN` on the backend to the exact web origin, such as `http://localhost:3000`. Use the signed-in Supabase user's access token as `Authorization: Bearer <token>` on protected requests. Keep the Supabase secret key and Sarvam key server-side.

| Endpoint | Request | Response |
| --- | --- | --- |
| `GET /health` | Public | `200 {"status":"ok"}` |
| `GET /api/v1/languages` | Public | List of locale records. Use `english_name`, `native_name`, and `direction` for display. Use feature flags for availability and `live_verified` for smoke-test coverage. |
| `GET /api/v1/session` | Bearer token | `200 {"id":"<user UUID>"}` |
| `GET /api/v1/profile` | Bearer token | Language, proficiency, suggested, override, and effective modes. `404` means onboarding is needed. |
| `PUT /api/v1/profile` | `{"language":"hi-IN","proficiency":"beginner","override_mode":null}` | `200` with the saved preferences. `null` enables the suggested mode. |

## Library and reading

Routes below use the `/api/v1` prefix. IDs are UUIDs from the prior response.

| Endpoint | Request | Response |
| --- | --- | --- |
| `POST /documents` | JSON `{"title":"Practice","text":"Evidence helps readers evaluate a claim."}` or multipart `title` and `file` | `201` with `id` and `section_count` |
| `GET /documents` | Optional UUID `cursor` | `200` page with each document's metadata and nullable `resume_section_id` |
| `DELETE /documents/{id}` | Document ID and reader token | `200 {"deleted":true}` when the reader's document is absent after the request |
| `GET /documents/{id}/sections` | Optional integer ordinal `cursor` | `200` page with `id`, `ordinal` and `title` |
| `GET /sections/{id}` | Section ID | `200` with section summary, `text`, `revision`, `mode`, `highlights`, `resume_offset`, and nullable `completed_at` |
| `PUT /sections/{id}/progress` | `{"revision":1,"offset":8,"completed":false}` | `200` with `section_id`, `resume_offset`, and nullable `completed_at` |

Paginated responses are `{"items":[...],"next_cursor":null}` on the last page. Send the returned cursor unchanged for the next page. Text PDFs can have up to 150 pages and 8 MiB. If the API reports that a PDF has no extractable text, offer pasted-text import.

`highlights` contains pairs such as `[0,8]` for “Evidence”. Selection and resume offsets count Unicode code points. The end is exclusive. JavaScript string indexes count UTF-16 units. Convert an index with `Array.from(text.slice(0, index)).length`, and use the exact server text and revision.

## Assistance and assessment

| Endpoint | Request | Response |
| --- | --- | --- |
| `POST /sections/{id}/assistance` | `{"revision":1,"start":0,"end":8,"kind":"explanation","language":"en-IN"}`. Also accepts `simplification` or `translation`. | `200` with `text`, `kind`, and `language` |
| `POST /sections/{id}/audio` | Same span and language, omit `kind`. Gate on `audio_explanations`. | `200` binary WAV attachment. Read the POST body as a blob, set type `audio/wav` when playing it, and revoke its object URL when done. |
| `POST /sections/{id}/assessments` | `{"language":"hi-IN"}` | `201` with assessment `id`, `revision`, and `questions` containing one `{id,text}` |
| `POST /transcriptions` | Multipart `audio` and `language`. Up to 30 seconds and 5 MiB. Do not manually set the multipart boundary. | `200 {"transcript":"..."}`. Offer review and correction before submission. |
| `POST /assessments/{id}/attempts` | `{"submission_key":"<new UUID>","language":"hi-IN","answers":[{"question_id":"<question UUID>","text":"<confirmed answer>"}]}` | `201` with `id`, `assessment_id`, `concept_points`, `feedback` and `percentage` |

Use the assessment ID in the URL and its nested question ID in the body. Retry the same body with the same submission key, and create a fresh key for a new answer. Concept scores range from 0 to 2, and the percentage is 0–100.

## Reviews and dashboard

| Endpoint | Request | Response |
| --- | --- | --- |
| `GET /reviews/due` | Optional UUID `cursor` | `200` page of `id`, `item_type`, `prompt`, and `due_at` |
| `GET /reviews/next` | Bearer token | `200 {"due_at":null}` or the earliest future due timestamp for the signed-in reader |
| `GET /reviews/history` | Bearer token | Up to 10 recent ratings with `prompt`, `item_type`, `reviewed_at`, `quality`, `assisted` and `next_due_at` |
| `POST /reviews/{card_id}/ratings` | `{"submission_key":"<new UUID>","quality":5,"assisted":false}` | `200` with `id`, `interval_days`, `repetitions`, `ease`, and `due_at`. Identical retries return that schedule. |
| `GET /dashboard` | Bearer token | `200` with `section_count`, `completed_sections`, `mastered_words`, `due_reviews`, and `comprehension_trend` entries of `section_id`, `created_at`, and `percentage` |
| `GET /documents/{id}/learning` | Bearer token and document ID | `200` with document-scoped `dashboard`, due `cards`, nullable `next_due`, and recent `history`. Returns `404` for a missing or inaccessible document. |

Document concept cards belong to their source sections. Vocabulary cards appear for documents in which that reader looked up the word. A vocabulary card keeps one shared schedule across those documents.

Review quality is an integer from 0 to 5. Keep comprehension scores and English vocabulary mastery separate in the UI.

## Error handling

Business errors use `{"error":{"code":"stale_revision","message":"Section revision changed. Reload the section.","retryable":false}}`. FastAPI request validation can return `422` with a `detail` array instead.

| Status | Frontend action |
| --- | --- |
| `401` | Refresh the user session or ask the reader to sign in. |
| `404` | Handle missing profile as onboarding. For missing resources, return to the library or reload the list. |
| `409` | For stale sections, reload the current revision and clear the selection. For submission-key reuse or a review conflict, show the error message and refresh the relevant state. |
| `413`, `415`, `422` | Keep the current input visible and show how to fix it. |
| `503` | Keep the passage and draft answer visible. Offer retry for the failed operation. |

Run the provider-free fixtures with the backend virtual environment:

```powershell
.\backend\.venv\Scripts\python.exe -X utf8 -m unittest backend.test_languages backend.test_reading_flow
```

The fixtures exercise the FastAPI wire contract with simulated Supabase and Sarvam responses. Prior hosted evidence is recorded by feature in [PROGRESS.md](PROGRESS.md).
