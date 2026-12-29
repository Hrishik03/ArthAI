# Progress and handover

## 2026-12-25 · Repository planning · P00

**Observed baseline:** Local branch `main` tracked `origin/main` at the cached tracking state. HEAD was `cfd035b Initial commit`. Only the MIT `LICENSE` was tracked. Both application directories existed locally and were empty. Six untracked zero-byte placeholders existed: `.env.example`, `.gitignore`, `AGENTS.md`, `PROGRESS.md`, `PROJECT_SPEC.md` and `TASK.md`. The developers report that the GitHub repository exists and a collaborator was added. Remote membership was not independently checked.

**Completed:** Wrote shared instructions, product and architecture spec, backend-first task roadmap, README, ignore rules and a blank environment template. `TASKS.md` is the active roadmap. The pre-existing singular placeholder remains available to its author. Reviewed official Sarvam references linked in the spec.

**Verification scope:** Repository inventory, Git status/history, tracked files and placeholder contents were inspected. Documentation checks cover local links, roadmap IDs/dependencies, empty example values and representative ignore rules. Application tests, live Sarvam calls, OAuth, RLS, storage and deployments remain unverified. The planning session made no commit or push.

**Pending and blockers:** All application work is pending. No technical failure observed in planning. Starting implementation awaits developer approval and task allocation. Account access, provider quotas, demo language coverage and recording formats remain open checks. The initial schema, contract details, mastery thresholds, retention policy and deployment limits are provisional.

**Next session:** Review P01 together and record decisions. Once approved, start B01 with a short public or team-authored passage and equivalent English and regional-language answers. Capture sanitized evidence for all four core Sarvam products before UI work.

## Handover template

Copy this block for each session. Record the actual state, including partial work.

- Date, contributor, task ID, branch and starting HEAD:
- Task status and acceptance criteria met:
- Files changed and any overlapping local changes:
- Decisions made, contract/schema versions and approvals:
- Checks run (command or procedure, inputs, expected and observed result):
- Live provider coverage, fixture coverage and checks still pending:
- Blockers, owner of next action and remaining work:
- Next recommended task ID and first action:
- Working tree, commit/PR state and any explicit Git approvals:

## 2026-12-25 · B01 live explanation and translation

Branch feature/b01-sarvam-proof, starting HEAD 8ed4fc2. Added backend/script.py and marked B01 In Progress in TASKS.md. Ran the backend virtual environment's Python with `-X utf8 backend/script.py --language hi-IN`. Both live requests succeeded. On the river passage, sarvam-105b explained bank as the land beside the river. sarvam-translate:v1 preserved the meaning in Hindi but transliterated the selected English word as बैंक. Hindi was a provisional test language. Fluent-reader review, rubric generation, bilingual grading, Saaras, Bulbul and failure handling remain pending. No commit or push.
B01 follow-up: A user run returned empty content. Disabled optional reasoning for the short explanation and added finish-reason reporting. Repeated the same live Hindi command successfully. The original finish reason was unavailable. The model identified the river edge but added unsupported terrain detail.

## 2026-12-25 · B01 bilingual assessment and synthetic voice check

On feature/b01-sarvam-proof, ran the backend virtual environment with `-X utf8 backend/script.py --assess --voice`. The first run found a Bulbul SDK keyword mismatch. Corrected it to language_code and reran successfully.

Sarvam 105B generated “Why did the water cover the bank where the children usually sat?” with evidence “The river overflowed after heavy rain.” The shared rubric awards 2 for linking heavy rain to overflow, 1 for a partial explanation, and 0 for an unrelated answer. Independent live grades were English 2/2, Hindi 2/2 and incorrect control 0/2. Bulbul v3 synthesized the Hindi fixture and Saaras v4 transcribed it. The transcript matched the known answer and received 2/2 using the same rubric. One passage tested. Human microphone input, listening quality and fluent-reader review remain pending. B01 remains In Progress.

## B01 recorded-answer CLI

Added --recording PATH with --language for the spoken language (default hi-IN). The learner reviews the Saaras transcript and can accept, edit or cancel before 105B grades the confirmed answer using the river question rubric. Verified four review branches with mocked transcription and grading: accepted, corrected, cancelled and empty. A real user recording is still needed for the live file-input check. B01 remains In Progress.

## B01 human voice results and playback sample

The developer reported 2/2 for the correct spoken answer and 0/2 for the incorrect spoken control. Bulbul v3 generated a 2.22-second Hindi WAV from the hand-written explanation “यहाँ bank का मतलब नदी का किनारा है।” Verified the WAV header and duration. Local playback sample: backend/recordings/riverbank-hindi.wav. Listener assessment of pronunciation and clarity remains pending.
B01 completed. The developer confirmed the Bulbul Hindi explanation of riverbank was understandable on first listen. Coverage is one English passage and one Hindi demo. Next: settle the pending P01 decisions before starting B02 (FastAPI setup and Supabase session verification).

## B02 FastAPI foundation

Started feature/b02-backend-auth from merged origin/main (da23502). The developer approved beginning B02 while P01 is deferred. Added a public health endpoint and a protected session endpoint backed by the configured project's Supabase Auth user endpoint. Local TestClient checks with simulated upstream responses passed for health, missing credentials, valid and rejected sessions, upstream outage and response redaction. The live check is pending because SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY are not configured in backend/.env and there is no signed-in test session. B02 remains In Progress. No commit or push.
B02 follow-up: Local settings loaded from the ignored env file. Verified GET /api/v1/session returns 401 without a token and when the configured Supabase project rejects an invalid token. A successful live test-user session and live expired-token verification remain pending.

B02 completed. The developer reported HTTP 200 from the live test-user check via the new backend.check_session module. Live missing and invalid-token checks returned 401. The expired-token response was simulated locally. No credentials were recorded. Next: agree on schema and access rules before B03 migrations and private storage.

## B03 initial schema and storage

Added supabase/migrations/20261225000100_initial_schema.sql while B02 changes were still present on feature/b02-backend-auth. All nine MVP tables have owner-scoped reads, with the rubric excluded from authenticated grants and table writes reserved for the backend. Composite foreign keys prevent cross-owner links. The private arthai-documents bucket uses owner-prefixed immutable PDF keys. SQL cascades cover dependent rows. B04 will handle Storage API cleanup for failed imports.

Ran the migration against a fresh temporary PGlite database with Supabase auth/storage schema stand-ins. Verified nine RLS-enabled tables, private bucket metadata, owner row and object access, cross-user denial (including upload/delete), rubric denial and cross-owner foreign key rejection. Docker Desktop was unavailable and the hosted project was not changed. B03 remains In Progress until the migration is applied in a Supabase environment and two signed-in users exercise real database and Storage API access. No commit or push.
B03 hosted follow-up: The developer reported that the migration ran successfully in the Supabase SQL Editor and all nine tables appeared. Dashboard confirmation of the private arthai-documents bucket and live two-user database and Storage API checks are pending. B03 remains In Progress.
The developer confirmed the private bucket and two confirmed test accounts. Added backend.check_isolation for the live test. The module compiled. Seeding both test profile rows and running the check with the two test accounts remain pending.
B03 completed. The developer reported success from the live backend.check_isolation run after seeding two test profiles. The check covered owner profile reads and PDF upload/download for both users, cross-user profile and PDF denial, and public PDF denial. Cross-user write policy checks were exercised in the local PostgreSQL simulation. Next: B04 preferences, library, PDF/paste import and reading progress. No commit or push.

## B04 reading library

On feature/b04-reading-library, added authenticated profile, library, import, section and progress endpoints. The follow-up migration introduces owner-scoped RPCs so writes need only each user's session. Imports split pasted paragraphs or extract nonempty PDF pages in order. Limits are 200,000 characters, 150 sections/pages and 8 MiB per PDF. Scans are rejected before upload. A definitive database rejection triggers Storage cleanup. Ambiguous provider failures may leave a PDF that needs reconciliation, since removing it could break an import that actually committed.

Installed PyMuPDF and python-multipart. FastAPI checks with simulated Supabase covered authorization, profile save, both import formats, scan rejection before upload, PDF cleanup on database rejection, section retrieval, resume and stale revision rejection. The SQL migrations ran in temporary PostgreSQL with Supabase schema stand-ins, verifying both import paths, profile/progress writes, Unicode code-point offsets and cross-user isolation. B04 remains In Progress pending application of the follow-up migration and a live signed-in smoke test. No remote changes, commit or push.
B04 completed on 2026-12-26. The developer reported passing all live Swagger smoke-test steps: profile save, pasted text import, ordered section listing, saved offset 5 on reopen, and text PDF import. Added an optional Windows clipboard flag to backend.check_session to help authorize Swagger. Scan rejection and cleanup coverage remain local as recorded above. Next: B05 contextual help, translation and speech. No commit or push.

## B05 contextual reading assistance

Started feature/b05-reading-assistance at merged origin/main f5a6f6f. Preserved the existing local change to backend/check_isolation.py. Added authenticated assistance and WAV routes. Repeated requests can reuse validated text for 15 minutes in a bounded, per-process cache scoped by reader, section, revision, selection and configuration. Speech is generated on demand.

Local fixture checks passed for Unicode selection, stale and invalid spans, missing sections, user-isolated cache reuse and provider timeout returning 503 while health remained available. Live Sarvam calls via FastAPI passed with a fixture section and simulated user for English explanation and simplification, Hindi translation and a WAV response. The initial v2 chat test yielded an invalid explanation, so the integration uses the documented v1 call already exercised in B01. Hindi output was formal and still transliterated the term bank. B05 remains In Progress pending a signed-in Swagger smoke test with a stored section and a listening check. No commit or push.
B05 smoke-test follow-up: The developer reported that the steps before audio passed. Swagger attempted a GET to the POST-only audio route and received 405. Changed the POST response to a named binary WAV attachment and verified its status, payload and headers with simulated speech. Browser download and listening remain to be confirmed.
B05 completed. The developer reported that the audio retry worked after the downloadable WAV change. Signed-in Swagger checks passed for contextual explanation, Hindi translation and audio delivery. Broader translation and pronunciation quality were outside this single-passage smoke test. Next: review and merge B05, then start B06 comprehension assessment and Saaras transcription. No commit or push.

## B06 comprehension and voice answers

Started feature/b06-comprehension from B05 commit 56dd3c1, preserving the unrelated check_isolation.py working-tree change. Added one passage-grounded question per assessment with a private rubric, Saaras v4 transcription, and grading of confirmed text with durable replay by submission key. Added a backend-only Supabase secret key setting for owner-filtered rubric reads and assessment/attempt writes. This uses the existing tables. B07 will consume stored results for mastery and adaptation.

Local fixtures verified rubric privacy, matching replays, conflicting replay keys, invalid-provider no-write behavior, unavailable assessments, multipart transcription and a blank recording. B04 pasted import and B05's WAV download contract passed regression checks. Live Sarvam with simulated Supabase persistence generated a grounded question, scored equivalent English and Hindi samples 100%, and transcribed a Bulbul-generated WAV correctly. Hosted persistence and a human recording remain to be verified. B06 remains In Progress. No commit or push.

### B06 multilingual capability update

Added the public language registry with English/native labels and display direction. Translate and Saaras v4 support all 23 locales. Bulbul is gated to 11. Centralized validation for profile saves, assistance, transcription and assessments. The same private English rubric is used for direct grading and translation-assisted grading, with the original confirmed text preserved. Frontend native-script rendering and audio controls are tracked in F02.

Ran backend.test_languages for registry coverage, Urdu playback rejection, score parity with mocked providers and preservation of the original answer. A live Sarvam test with simulated storage localized an assessment to Urdu and awarded equivalent English, Hindi and Urdu answers 100% against the same rubric. Urdu translation and assessment now have live smoke-test evidence. Urdu transcription and the full 23-language quality matrix have not been live verified. B06 hosted verification remains pending. No migration, commit or push.
B06 completed. The developer confirmed the hosted Swagger flow produced a transcript and returned HTTP 201 when the reviewed answer was submitted with its matching assessment and question IDs. The initial mismatched question ID was rejected with HTTP 422. Full language-by-language live verification remains outside this smoke test. Next: review B06 and start B07 mastery, adaptation and spaced repetition after merge. No commit or push.
Documentation follow-up: Refocused README.md on the hackathon reviewer, moved setup and smoke tests to BACKEND_TESTING.md, and updated AGENTS.md to keep Sarvam and language counts visible in handovers. Verified local links and checked the 23/11/11 counts against the backend registry.

## B07 adaptive learning

Started feature/b07-adaptive-learning from merged origin/main 74f2aeb. The migration connects assistance lookups and validated assessment attempts to separate vocabulary and concept cards, adjusts suggested reading mode using two assessed sections, and persists SM-2 ratings with exact replay protection. Existing attempt scores still appear in the dashboard. New attempts seed concept cards. Added section highlights, due reviews, ratings and dashboard endpoints. The curated difficulty list is small and terms are keyed by spelling. Updated the reviewer README and backend smoke-test guide. Sarvam remains at four integrated products, 23 languages for translation and voice input, and 11 for Bulbul playback and direct 105B grading.

Temporary PostgreSQL checks with Supabase schema stand-ins passed for migration application, SM-2 1/6/16-day scheduling and failed-recall reset, duplicate and conflicting ratings, adaptation, separate mastery types, dashboard counts and two-user isolation. FastAPI checks with simulated storage covered highlights, lookup recording, review endpoints and dashboard. Hosted Supabase migration and signed-in smoke test are pending. Preserved the unrelated check_isolation.py edit. No commit or push.
B07 completed on 2026-12-26. The developer reported passing the hosted smoke test after applying the migration: guided vocabulary highlights, lookup-created card, idempotent rating replay, and a new assessment score reflected in the dashboard. Automatic mode changes were verified locally. Next: review and merge B07, then begin the B08 backend handoff. No commit or push.

## 2026-12-27 · B08 frontend API handoff

B08 completed on feature/b08-backend-handoff, based on merged origin/main 3edd822. Added FRONTEND_API.md and backend/test_reading_flow.py, linked the guide and updated TASKS.md. The contract covers authentication, preferences, library, Unicode spans, assistance and WAV delivery, assessments, reviews, dashboard and errors. No endpoint behavior was changed.

Ran the two language tests and two wire-contract tests through FastAPI using mock HTTP responses for Supabase and Sarvam. Verified the signed-in reading flow from preferences and import through reviewed transcript, replay-safe grading and review, and dashboard. Missing/expired tokens, stale revision and provider timeout produced the expected errors, and the section remained readable during the simulated outage. Database state and scheduling in this fixture are simulated. Prior hosted B04-B07 smoke tests and live Sarvam evidence are recorded above. No new live-provider calls in B08.

Next: F01 web scaffold, sign-in, language onboarding and library. Four Sarvam products remain integrated, with 23 languages for translation and voice input and 11 for playback and direct grading. The unrelated check_isolation.py edit remains local. No commit or push.

## 2026-12-27 · Codex · F01 · In Progress

- Started feature/f01-reading-library at 3edd822 with the uncommitted B08 handoff and unrelated backend/check_isolation.py changes present. Preserved both. No commit or push.
- Added the Next.js client, package lock, local fonts, reader illustration and setup guide under frontend/. Updated README.md and TASKS.md. The ignored frontend/.env.local contains only the public Supabase URL and publishable key. No schema, provider or API changes.
- Wired Supabase Google OAuth and existing email/password accounts, bilingual preferences, library search, pasted text and text PDF import, and basic section navigation. The client saves section transitions. F02 covers interactive reading assistance and assessment. Used Radix Dialog directly with Tailwind and custom styling.
- npm.cmd run typecheck passed. npm.cmd run build passed after retrying outside the sandbox for a blocked worker. Next ignored a lockfile outside the repository. Checked the production preview at localhost:3011 against the local backend. GET /api/v1/languages returned 23 records and unauthenticated GET /api/v1/profile returned 401.
- Temporary headless Chrome checks passed at 1366 and 375 px with simulated Supabase and API responses. Covered email sign-in, Urdu selection, preferences, pasted text, multipart PDF, rejected import and retry, next section, reload, reopen and sign-out. Intercepted the Google authorization request and verified provider and redirect origin. No Google consent, live authenticated writes or new Sarvam calls were tested.
- Next step is the live F01 checklist in frontend/README.md, including redirect configuration, preference persistence, both imports, resume and user isolation. Finish F01 before F02 and F03.
Developer configured Google OAuth for localhost:3000. Production exposes Google sign-in only. Development retains email sign-in. B08 regression suite passed again (4 tests). Live authenticated imports and resume still await confirmation.

## 2026-12-27 � F01 shadcn/ui setup before F02

Installed the shadcn CLI, configured aliases and shared class utilities, and applied the registry Input to library search. Frontend instructions and F02 now call for shared components. npm.cmd run typecheck and npm.cmd run build passed. Browser interaction was not rerun for this change. F01 live checks remain pending. Provider coverage remains four Sarvam products, 23 languages for translation and voice input, and 11 for playback and direct grading. No additional live provider checks.

## 2026-12-27 � F02 interactive reader � In Progress

Started feature/f02-interactive-reader at c45564c with the local shadcn setup. Connected registry-driven section help, Unicode selections, highlight activation, WAV controls, questions, graded submissions and editable voice transcripts. Added reader and assessment components, a shared textarea, binary response handling and library integration. Updated reviewer README and roadmap. No API or schema changes.

Typecheck and production build passed. Headless Chrome at 1280 and 375 px verified highlighted selection offsets after an emoji, explanation display, WAV binding or disabled playback by locale, typed and microphone-derived answers, RTL editing, retry with the same key after a 503 and score display. Tests used mock authentication and API responses and a simulated microphone. Live playback, real-device recording and provider-backed scoring in the browser remain pending. Next task is the live F02 smoke check. Provider coverage is four integrated products, 23 languages for translation and voice input and 11 for audio and direct grading.
F02 now shows a shared reduced-motion-aware spinner alongside processing messages throughout the reader, assessment, library and sign-in flows. Active microphone recording uses a steady red dot. TypeScript passed. Visual browser verification of this change is pending.
F02 repeat practice adds a fresh assessment in the current section. Typecheck and a mocked Chrome flow passed for failed generation with prior feedback retained, retry, cleared draft, and a second submission of identical text with fresh assessment, question and submission IDs. Existing adaptive SQL takes the latest attempt per distinct section. Live provider wording was not tested.
F02 adaptive scoring correction supersedes the previous latest-attempt note. The forward migration 20261227000100_first_attempt_adaptation.sql selects the earliest graded attempt for each current section revision. Verified the trigger in isolated PGlite: first low then high practice plus a strong second section stayed guided; first high then low practice plus a strong second section moved to assisted with mastered vocabulary. Hosted migration pending. Existing suggested modes are not retroactively recomputed.

## F02 completion and commit review

The developer confirmed the live Practice again smoke test passed and the hosted SQL function check returned true. Prior isolated PostgreSQL tests exercised mode selection in both score directions. Desktop and phone browser tests covered the reader, edited voice transcripts, and capability gating with simulated responses. Real-device microphone and playback were not separately confirmed in this review. Final production build including TypeScript passed. Four Sarvam integrations provide translation and voice input across 23 languages, playback and direct grading across 11, and translation-assisted grading across the remaining 12. Coverage counts describe provider support. F02 is ready for commit review on feature/f02-interactive-reader. Exclude the unrelated backend/check_isolation.py change. Next roadmap task is F03 reviews and dashboard.

## F03 reviews and progress dashboard � In Progress

Started feature/f03-reviews-dashboard from F02 commit 827fd97. Updated F01 to Completed at the developer's request. Added authenticated workspace navigation, paginated due review cards, assisted or independent recall ratings, next due date, server-refreshed counts and a Recharts assessment trend with accessible score list. No migration required. Typecheck and production build passed. Browser fixtures at 375 and 1280 px verified a zero rating with assistance, replay with the same key after a simulated 503, reloaded counts, empty queue, scores and page width. Hosted signed-in F03 rating and reload remain to be checked. Four Sarvam products integrated; provider coverage is 23 languages for translation and voice input, 11 for playback and direct grading, and 12 for translation-assisted grading. No new live provider calls. Unrelated backend/check_isolation.py edit preserved.
F03 live check: developer saw a next review date and the same prompt after reload. The learning trigger can assign one question to several concept cards. Added a short card reference to the prompt and save receipt. Typecheck passed. Compare the hosted card IDs before concluding whether this is repeated wording or a scheduling issue.
F03 completed. The developer confirmed in the signed-in hosted smoke test that the rating persisted after refresh, the due count dropped, and the next card had a different ID and question. Next roadmap task is I01 backend regression and failure checks.

## 2026-12-28 � Library deletion

Added confirmation and retry in the library, bearer-authenticated DELETE, private PDF cleanup, and owner-only database deletion with section concept cleanup. TypeScript and reading-flow fixtures passed, including one mocked PDF deletion and retry. Hosted migration 20261228000100_document_deletion.sql and live text/PDF deletion checks remain pending. Next roadmap task is I01. Sarvam coverage remains four products, 23 languages for translation and voice input, 11 for playback and direct grading and 12 for translation-assisted grading. No new live provider checks.

## 2026-12-28 - I01 regression

Started feature/i01-regression from a4c9377 with the local deletion changes, AGENTS.md edit and isolation script edit carried forward. Seven named unittest fixtures passed in 18.762 seconds. Coverage includes invalid range/rating/ID rejection, missing and expired auth, stale revisions, simulated Sarvam timeout, duplicate assessment and review submissions, and mocked PDF deletion/retry and non-owner deletion. Updated the roadmap and backend testing guide. Hosted deletion, RLS enforcement and private object cleanup still require a disposable two-reader check before closing I01. Next is I02. Sarvam coverage remains four products, 23 languages for translation and voice input, 11 for playback and direct grading, and 12 for translation-assisted grading. No new live provider checks.

### I01 completion � 2026-12-28

Developer confirmed the hosted checklist passed: owner-only deletion policy and cleanup trigger verified, second reader could not open or delete the owner's documents, both disposable documents stayed gone after owner deletion and refresh, and the PDF object was removed from private Storage. Seven local backend fixtures passed earlier. No new live Sarvam checks. Provider coverage remains four integrations, 23 languages for translation and voice input, 11 for playback and direct grading, and 12 for translation-assisted grading. Updated TASKS.md and the README status section. Next is I02 deployment and end-to-end verification. Changes remain local.
2026-12-28 I01 follow-up: Progress & reviews uses the dashboard section count to display zero due reviews and skip fetching review cards when the library is empty. Saved vocabulary and review schedules are preserved. TypeScript passed; hosted browser confirmation is pending. No new Sarvam calls. Next task I02.
I01 empty-library follow-up: dashboard now checks the same visible document endpoint as the library before loading review prompts. TypeScript passed. Hosted browser verification pending.
Removed visible review card IDs. Verified that reopening Progress & reviews mounts a fresh view and its dashboard, library and due card requests bypass the browser cache. TypeScript passed. Live browser verification pending.
2026-12-28 F03 follow-up on feature/i01-regression: split Reviews and Progress, separated reading, vocabulary and comprehension, and added an authenticated earliest-future-review lookup with browser-local timestamps. Updated FRONTEND_API.md. The seven existing backend tests and the new schedule fixture passed with simulated responses. No new provider checks or migrations. Hosted browser check pending. Next roadmap task is I02.
2026-12-28 Review history follow-up. Added the ten most recent rating receipts under Reviews, with local timestamps, self-rated recall and assistance use. The owner-scoped history migration backfills existing receipt timestamps. Isolated PGlite verified backfill, reader scoping and compatibility with existing rating inserts. TypeScript and the mocked history endpoint test passed. Hosted migration and browser smoke test pending. Coverage remains four Sarvam integrations, 23 translation and voice input languages, 11 playback and direct grading, and 12 translation-assisted grading. Next roadmap task is I02.
Review history now uses a shared Radix accordion styled for ArthAI. Entries begin collapsed and show rating details when opened. TypeScript passed; browser interaction remains to be checked.
2026-12-28 F03 follow-up: the document selector applies to progress, due reviews, upcoming reviews and history. The owner-scoped endpoint and migration reuse section IDs and recorded vocabulary lookups. Shared vocabulary schedules remain global. Verified document separation, next due, history, mastery and unauthorized document rejection in isolated PGlite. TypeScript passed. Hosted migration and browser verification pending. Sarvam remains four integrations: 23 translation and voice input languages, 11 playback and direct grading, 12 translation-assisted grading. Next roadmap task is I02.
2026-12-28: Made the document filter compact and right-aligned next to the Progress & reviews heading. It wraps below the heading on narrow screens. TypeScript passed. Visual browser verification pending.
Added a forest-green open-book favicon at frontend/app/icon.png. Next.js production build passed and registered /icon.png.
2026-12-28 deletion follow-up: 20261228000400 extends the existing document trigger to delete review history for vocabulary linked only to the deleted document. Concept history cascades, while shared vocabulary history and vocabulary schedules remain. PGlite verified both types of cleanup and shared-history preservation. Hosted migration and smoke test pending. Sarvam coverage remains four products, 23 translation and voice input languages, 11 playback and direct grading, and 12 translation-assisted grading. No live provider checks. Next roadmap task remains I02.
2026-12-29 pre-deployment cleanup on feature/i01-regression: removed backend/script.py, the only file introduced by B01 for the standalone Sarvam proof. Kept the later auth and isolation helpers, including the existing local isolation edit, and all runtime code. Nine backend unittest fixtures passed. No new live Sarvam calls. Provider coverage remains four integrations, 23 languages for translation and voice input, 11 for playback and direct grading, and 12 for translation-assisted grading. Next task is I02.
2026-12-29 pre-deployment follow-up: removed the development email/password form and documented Google OAuth as the sole app sign-in method. TypeScript passed. No live OAuth or Sarvam calls were made. Next task is I02.
2026-12-29 library branding: added the supplied Sarvam logomark and wordmark side by side in the Powered by footer in frontend/app/library.tsx. The light assets sit on a dark background. Production build passed. Signed-in browser rendering is unverified. Four Sarvam integrations remain at 23 translation and voice input languages, 11 playback and direct grading, and 12 translation-assisted grading. No live provider checks. Next task is I02.
2026-12-29 branding follow-up: moved the Powered by Sarvam badge from the library footer to the signed-in header next to ArthAI. TypeScript passed. Browser layout remains unverified.
2026-12-29 navigation: signed-in header is sticky and becomes translucent with backdrop blur after scrolling. Library dialogs layer above it. TypeScript passed. Browser verification pending.
2026-12-29 Progress UI: assessment scores now use the shared accordion with recent-first rows, local dates and times, and aligned percentage badges. TypeScript passed; browser layout unverified. No provider changes. Next roadmap task is I02.
2026-12-29 asset cleanup: organized the sign-in illustration and both Sarvam marks under frontend/public/images and updated their page references. Kept the Next.js favicon in app/icon.png. TypeScript and diff whitespace checks passed. No provider changes. Next roadmap task is I02.

## 2026-12-29 - Pre-deployment diagnosis

Reviewed 250211a on main. Production build and nine backend fixtures passed. Scanned 24 browser JavaScript, HTML and RSC artifacts for both configured server credentials and found zero matches. Frontend environment uses the publishable Supabase key and contains no unexpected variable names. Environment files are ignored and absent from reachable path history. Headless Chrome with fixture authentication and API data passed sign-in, library, sticky header and assessment accordion layout checks at 320, 390 and 1280 px without horizontal overflow or page errors. Found no application-side rate limit for paid Sarvam calls and no explicit no-store response header on most authenticated JSON routes. UX follow-ups are help controls closer to selected text in long sections and clearer recovery for temporary provider failures. Hosted OAuth, large multipart uploads, caching and real-device microphone/playback remain I02 checks. Four Sarvam products remain integrated, with 23 languages for translation and voice input, 11 for playback and direct grading, and 12 for translation-assisted grading. No new live provider calls.
2026-12-29 I02 preparation: applied Cache-Control private, no-store to private API responses and verified authenticated 200, unauthenticated 401 and unchanged public language registry headers. All ten backend fixtures passed. Deployed proxy verification remains pending. No Sarvam changes or live provider calls.

## 2026-12-29 - I02 deployed smoke test

Vercel at https://arthai-pi.vercel.app/ and Render at https://arthai-api.onrender.com are live. Verified homepage and language registry HTTP 200 and unsigned session HTTP 401 with private, no-store through Vercel. Developer confirmed the incognito checklist passed for Google OAuth, pasted-text import, contextual help and scored assessment. PDF upload, bilingual scoring, recall and dashboard at three deployed viewport sizes, and real-device voice are not separately confirmed. Updated README status and I02 task row. Four Sarvam integrations remain configured for translation and voice input in 23 languages, playback and direct grading in 11, and translation-assisted grading in 12. Finish the remaining I02 checks before O01.
2026-12-29 I02 completion: developer confirmed deployed text PDF import, English and Hindi assessments with justified scores on different questions, and the desktop, tablet and phone review checklist. Different questions limit direct score comparison. Marked I02 Completed and updated only the README status section. Real-device voice coverage remains unverified. Four Sarvam integrations: 23 languages for translation and voice input, 11 for audio playback and direct grading, and 12 for translation-assisted grading. Next roadmap task is optional O01 with scope approval.
