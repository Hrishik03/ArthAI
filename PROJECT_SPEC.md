# ArthAI product and technical specification

## Outcome and audience

Students with limited English proficiency, regional-language speakers and readers of difficult English texts need to understand a passage today and recall its ideas later. Full translation alone gives little evidence of either independent reading or retention. ArthAI should gradually fade automatic help while keeping help on demand. Subject understanding and English vocabulary mastery are separate outcomes.

## MVP journey and functional requirements

| Stage | Reader action | Required behavior |
| --- | --- | --- |
| Enter | Sign in with Google and select preferred supported language and starting proficiency | Persist preferences per Supabase identity. Allow later changes. |
| Import | Upload a text PDF or paste English material | Extract with PyMuPDF where applicable, preserve section order, store privately and list in a personal library. Flag unreadable or scanned input with a paste-text alternative. |
| Read | Open or resume a section | Present source text, mode and vocabulary highlights. Save position and completed sections per reader. |
| Ask | Select a word or sentence | Resolve the selection against its source section. Offer contextual meaning, simpler English, regional translation and optional spoken explanation. |
| Assess | Complete a short section assessment | Generate source-grounded questions. Accept preferred-language text or a confirmed voice transcript. Show concept-level feedback. |
| Adapt | Continue to the next section | Update mastery and future assistance from validated evidence. Preserve access to manual help in every mode. |
| Revise | Open due reviews and submit recall ratings | Schedule vocabulary and concepts with SM-2. Dashboard shows completion, observed comprehension, mastered words and reviews due. |

**Optional enhancement:** Sarvam Document AI OCR for scanned PDFs after the core journey works and developers approve provider cost and retention. **Excluded:** LangGraph, LangChain, multi-agent orchestration, vector databases, embeddings, RAG, Redis, Celery, WebSockets, microservices, native apps, payments, subscriptions and social features.

## System design and non-functional requirements

Next.js on Vercel handles Google sign-in via Supabase Auth, input, playback and presentation. One FastAPI deployment on Render owns document processing, Sarvam adapters, assessment and learning logic. PostgreSQL holds reader state and private Supabase Storage holds original PDFs. Use bounded synchronous REST operations for the MVP. Agree on upload, page, section, recording and timeout limits before enabling imports. Return a recoverable error for over-limit inputs.

Send a selection and relevant section context to the provider. Reuse validated explanations within the same reader, section revision, selection, language, model and prompt version. Request translation or speech only when needed. Bound output tokens and retries, respect provider throttling and keep original reading text usable during outages. Measure latency and call counts on a representative passage before setting targets.

## Adaptive reading and vocabulary mastery

Provisional rules below are fixture-testable starting values. Calibrate them with demo passages before freezing defaults.

- B07 uses a small curated English difficulty list with two provisional bands. A successful text-help lookup creates a review card for a complete English word, keyed by lowercase spelling. Sense disambiguation and expanding the list remain open. Highlights alone do not create mastery.
- Start an observed word at 40/100. Independent successful recall adds 20, assisted recall adds 5 and failed recall subtracts 15. Clamp to 0–100. Mark mastered at 80 with at least two independent successes on distinct reviews. Lookups record help demand without treating it as failed recall.
- Guided mode shows more unfamiliar words and simple-English prompts. Assisted mode highlights a smaller set of the hardest unmastered candidates. Independent mode suppresses automatic highlights. Manual selection works in all three.
- Start beginners in guided, intermediate readers in assisted and advanced readers in independent. Across two assessed sections, propose one step less help if both concept scores reach 80%, at least half the observed vocabulary is mastered and there is at most one lookup per section. A section indicates a need for more help when comprehension is below 50% or it has at least three lookups. Step up when both recent sections meet that condition. Missing evidence holds the mode. Use the first graded attempt for each current section revision, including when evaluating subsequent sections. Practice attempts retain their feedback and history. Only the first result for a revision can trigger a mode change. Preserve a reader-selected override until released.
- Record the rule version and triggering evidence. Keep concept scores distinct from word recall. Strong regional-language answers can establish understanding without awarding English vocabulary credit.

## Assessment and revision

Generate a short question, section-local evidence and a private English rubric listing required concepts. Translate the displayed question to the preferred language. Validate IDs, nonempty criteria and quoted evidence against the stored section. Keep the rubric server-side. Evaluate a typed answer or a user-confirmed Saaras transcript directly for documented Sarvam 105B languages. For other supported languages, translate the confirmed answer into English, grade against the same rubric and translate feedback back. Persist the original confirmed answer and its language. Award each concept 0, 1 or 2 for absent, partial or sufficient understanding. Calculate percentage from points earned divided by possible points. Explain missed concepts using the passage. Grammar, accent and choice of supported language have no scoring weight. If evidence is ambiguous or output fails validation, allow clarification or retry without changing mastery.

Create one review card per reader and normalized vocabulary word or section-revision concept. SM-2 uses explicit recall quality 0–5, ease initialized at 2.5 and repetitions initialized at zero. Quality below 3 resets repetitions to zero and schedules one day. On success, use 1 day for the first repetition, 6 for the second, then round the previous interval multiplied by the prior ease, capped at 36,500 days. After each rating update ease by `0.1 - (5-q)*(0.08 + (5-q)*0.02)` with a 1.3 floor. Store UTC due time, interval, repetition count and ease together. Accept a rating when the card is due. A repeated submission key returns the original schedule. Assessment attempts from before B07 remain visible in the dashboard, and new attempts seed concept cards.

## Proposed data model

All names and relations are provisional. Use UUID keys, UTC timestamps and owner-scoped access. Children must reference parents of the same owner through constrained keys or verified joins.

| Relation | Key fields and constraints |
| --- | --- |
| profiles | user_id PK referencing auth.users, language, proficiency, suggested_mode, override_mode |
| documents | id, user_id, title, source_type, private_object_path (PDF only), import_state |
| sections | id, document_id, ordinal, text, revision. Unique document/ordinal. |
| reading_progress | user_id, section_id, resume_offset, completed_at. Unique user/section. |
| learning_events | id, user_id, section_id, term_or_concept_key, event_type, outcome, rule_version, created_at, unique per-user submission key |
| assessments | id, section_id, user_id, revision, validated questions and private concept rubric |
| attempts | id, assessment_id, user_id, answer_language, confirmed_text, concept_points, feedback, submission_key |
| mastery | user_id, item_type, item_key, score, independent_successes, last_observed_at. Unique user/type/key. |
| review_cards | id, user_id, item_type, item_key, repetitions, ease, interval_days, due_at. Unique user/type/key and index on user/due_at. |

The initial migration uses composite owner keys for dependent rows. Authenticated readers can select their own rows and public assessment questions. Rubrics and direct database writes are restricted to the backend role. B04's narrow write functions derive ownership from the Supabase caller for preferences, atomic document and section imports, and progress. Reads and PDF storage use the signed-in user's token.

Store PDFs in the private `arthai-documents` bucket under `<user_id>/<document_id>.pdf`. SQL cascades remove dependent rows, while the Storage API must remove files separately. B04 must clean up failed imports. The account-deletion workflow and answer retention remain open. Persist attempts, learning events, mastery and schedule changes atomically when coupled. Concurrent submissions must enforce uniqueness and serialize updates to the same card.

## Proposed ArthAI REST contracts

These are application routes under `/api/v1`. Authenticate with a Supabase bearer token. Derive owner from the session. JSON field names use snake_case. Lists return `items` with a nullable `next_cursor`. Freeze examples, validation bounds and nullability jointly before parallel development.

| Method and path | Request | Success |
| --- | --- | --- |
| GET /languages | None. Public metadata. | 200 language registry. Each entry includes locale, English and native names, direction, feature flags, comprehension mode and live-verified features. |
| GET /profile · PUT /profile | None · language, proficiency, optional mode override | 200 preferences and effective mode |
| POST /documents | JSON title/text or multipart title/file | 201 document ID and section count after successful extraction |
| GET /documents | Optional cursor | 200 library summaries and resume section |
| GET /documents/{id}/sections | Optional cursor | 200 ordered section IDs and titles |
| GET /sections/{id} | None | 200 text, revision, mode, highlight spans and saved offset |
| PUT /sections/{id}/progress | revision, offset, completed | 200 saved progress |
| POST /sections/{id}/assistance | revision, start, end, kind, language | 200 explanation, simplification or translation |
| POST /sections/{id}/audio | Selection and requested explanation language | 200 playable audio with declared media type |
| POST /sections/{id}/assessments | Preferred language | 201 assessment ID and public questions |
| POST /transcriptions | Multipart audio, language | 200 editable transcript |
| POST /assessments/{id}/attempts | submission_key, language, question IDs and answer texts | 201 attempt, concept points and feedback. Replay returns saved result. |
| GET /reviews/due | Optional cursor | 200 due cards and prompts |
| POST /reviews/{id}/ratings | submission_key, quality, assisted (optional, defaults to false) | 200 updated interval and due time |
| GET /dashboard | None | 200 section counts, comprehension trend, mastered word count and due count |

Proposed span convention: half-open Unicode code-point offsets in the exact stored revision. Include a supplementary-plane character in a shared JS/Python fixture. Stale revisions return 409. Standard errors return `{"error":{"code":"unsupported_language","message":"Choose a supported language.","retryable":false}}`. Use 401 for invalid sessions, 404 for inaccessible resources, 413 for oversized inputs, 422 for invalid content, 429 for throttling and 503 for temporary provider failure. Never publish raw provider responses as errors.

## Sarvam integration plan

Official documentation reviewed during planning. Listed models have documented APIs. Account entitlement, quotas, actual response quality and browser audio compatibility still require a live check. Reconfirm identifiers and limits immediately before implementation.

| Service | Documented candidate and planned use |
| --- | --- |
| Token Factory | `sarvam-105b` via chat completions for contextual meaning, simplification, question/rubric generation and concept evaluation. Validate all structured content with Pydantic. [Model](https://docs.sarvam.ai/api/token-factory/models/sarvam-105b) · [Chat API](https://docs.sarvam.ai/api/token-factory/chat-completions) |
| Sarvam Translate | `sarvam-translate:v1` for selected assistance text. Evaluate whether its formal register suits beginners. [Translation API](https://docs.sarvam.ai/api-reference/text/translate-text) |
| Saaras | `saaras:v4` REST transcription in the source language. Bound the recording to the documented 30-second REST limit. [Saaras guide](https://docs.sarvam.ai/api/api-guides-tutorials/models/saaras) |
| Bulbul | `bulbul:v3` REST speech for short explanations. Verify voice/language pairing and playback. [Model catalog](https://docs.sarvam.ai/api/api-guides-tutorials/models) |
| Document AI | Optional scanned-document extraction. Verify the job lifecycle and file limits if adopted. [Formats and limits](https://docs.sarvam.ai/doc-ai/api/document-intelligence/languages-formats-limits) |

The backend registry covers all 22 scheduled Indian languages plus English. Sarvam Translate and Saaras v4 REST cover all 23. Bulbul v3 playback is enabled for its documented 11. Sarvam 105B has an 11-language documented set for direct evaluation. Remaining languages use translation-assisted evaluation. The API exposes documented support separately from actual per-feature live smoke-test evidence. Verify representative equivalent correct, partial and incorrect answers across direct and translation-assisted paths, and track coverage by language as trials expand. [Official language matrix](https://docs.sarvam.ai/api/getting-started/supported-languages) · [Model language sets](https://docs.sarvam.ai/api/getting-started/models)

## Security and responsive UI

The frontend language picker must use the registry and display each language's English and native names. Apply locale and direction metadata to native-script UI text, use script-capable font fallbacks, and isolate mixed-direction passages and labels with browser bidi handling (for example, `dir="auto"` for learner input). Render Urdu and the selected Perso-Arabic labels for Kashmiri and Sindhi right-to-left. Hide or disable playback where Bulbul is unsupported while leaving text assistance, transcription and assessments available.

Verify token signature, issuer, audience and expiry using Supabase's supported verification path. Apply RLS on every user-owned relation and storage object. Use user-scoped credentials for routine access. Validate upload type, size and extractability. Treat documents and answers as untrusted data in prompts. Keep private rubrics, provider credentials and signed object URLs out of logs. Propose transient voice processing and explicit microphone permission. Confirm retention and deletion behavior for stored text and provider inputs before launch.

Provide a reflowing reader with a side panel on desktop and a dismissible sheet on narrow screens. Keep selected text visible, support keyboard-only selection/help, visible focus, native-script wrapping and non-color highlight cues. Give charts textual summaries. Offer text input when recording permission or codec support is unavailable.

## Acceptance scenarios

1. Two signed-in readers import distinct materials. Neither can list, read or act on the other's documents, objects, assessments or reviews through direct requests.
2. PDF and pasted versions of a short lesson preserve reading order. Reopening restores position. A scan without extractable text offers a usable fallback.
3. A reader selects a word and sentence and gets contextual help, translation and playable audio in a verified language. Simulated provider failure leaves the section readable.
4. Equivalent English and regional-language answers receive equivalent rubric credit. An incorrect concept loses credit in either language. Confirming a corrected transcript has the same effect as typing that text.
5. Replay a fixed history of recall, lookup and comprehension events. Scores, mode changes and due dates match expected fixtures. Retrying submissions leaves counts unchanged.
6. Complete import, reading, assessment and review on phone, tablet and desktop widths. Compare dashboard counts with stored events and test keyboard and text-only paths.
