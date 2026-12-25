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
