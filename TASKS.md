# Backend-first roadmap

Status values: **Pending**, **In Progress**, **Completed**, **Blocked**. P0 covers the core demo and its prerequisites. P1 completes the MVP. P2 is optional. Dependencies refer to accepted task outputs.

| Phase | ID | Deliverable | Depends on | Priority | Status | Acceptance criteria |
| --- | --- | --- | --- | --- | --- | --- |
| Planning | P00 | Repository instructions, product spec, roadmap and configuration templates | None | P0 | Completed | Requested root documents exist and describe inspected state. |
| Planning | P01 | Jointly approve first contracts, demo language candidate, schema direction and work split | P00 | P0 | Pending | Both developers record decisions and authorization to begin. |
| Backend proof | B01 | Build a backend-only Sarvam proof using one non-private passage | P01 | P0 | Completed | Exercise 105B explanation, generated rubric and bilingual grading, Translate, Saaras transcription and Bulbul playback. Record model IDs, validated outputs, one failure case and any access gaps. |
| Backend foundation | B02 | Establish FastAPI/Pydantic boundaries, configuration and bearer authentication | P01 (deferred for B02) | P0 | Completed | Protected route accepts a valid session and rejects an expired or missing token. No secret appears in responses. |
| Backend foundation | B03 | Implement approved schema, private storage and RLS | B02 | P0 | Completed | Migrations apply on a clean database. Two-user checks cover rows and private objects. |
| Backend reading | B04 | Preferences, library, paste/PDF import, section retrieval and resume | B03 | P0 | Completed | Import both formats, reopen in order and restore position. Invalid scans return a fallback and no orphaned object. |
| Backend reading | B05 | Integrate selection help, translation and speech | B01, B04 | P0 | Completed | Word and sentence spans resolve correctly. Repeated explanations reuse valid results. Timeout leaves text usable. |
| Backend learning | B06 | Generate questions, transcribe and grade confirmed answers. Publish a central language registry. | B01, B04 | P0 | Completed | Advertise Translate and Saaras for 23 languages, Bulbul for 11, and live verification separately. Equivalent direct and translation-assisted answers pass the same concept rubric. Original answers are preserved and invalid provider payloads produce no learning event. |
| Backend learning | B07 | Implement deterministic mastery, highlighting, modes, SM-2 and analytics | B03, B06 | P0 | Completed | Fixed events produce expected mode, due dates and dashboard counts. Duplicate ratings have one effect. |
| Backend handoff | B08 | Exercise complete API reading loop and freeze frontend examples | B05, B06, B07 | P0 | Completed | Shared fixtures cover successful, stale, unauthorized and degraded responses. Record live provider evidence separately from fixture tests. |
| Frontend | F01 | Scaffold responsive client, OAuth, onboarding and library import | B08 | P0 | Completed | Sign in, select preferences, import both formats and reopen a document. |
| Frontend | F02 | Reader, highlights, selection assistance, audio and assessments using shared shadcn/ui controls where applicable | F01 | P0 | Completed | Phone and desktop users can read, request help and submit typed or edited voice answers. Registry-driven language labels render in English and native scripts, RTL text stays readable, and unavailable playback does not block other features. |
| Frontend | F03 | Due reviews and progress dashboard | F01 | P1 | Completed | Submit a due review, refresh and reconcile displayed counts with the API. |
| Integration | I01 | Backend regression and failure checks against frozen contracts | B08 | P0 | Completed | Isolation, rejected inputs, provider timeouts and duplicate submissions pass documented checks. |
| Integration | I02 | End-to-end demo and deployment on Vercel and Render | F02, F03, I01 | P0 | Completed | Verify deployed OAuth, private import, bilingual assessment, recall and dashboard at three viewport sizes. Document remaining limitations. |
| Optional | O01 | Evaluate Document AI for scanned PDFs | I02, scope approval | P2 | Pending | Record language, accuracy, cost and retention findings before adopting OCR. |
