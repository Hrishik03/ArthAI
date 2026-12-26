# ArthAI

**A multilingual reading companion for the Sarvam AI Hackathon**  
Track: Build something that helps people read more and remember it.

A reader can understand a science lesson and still struggle to explain it in English. Translating every paragraph can get them through today's lesson while giving them few opportunities to practise the words they will need tomorrow. ArthAI aims to offer help at the word or sentence where the reader needs it, then fade that help as they learn. Readers can demonstrate subject comprehension in their preferred supported language.

## Repository status and preliminary setup

The backend includes a Sarvam proof of concept, FastAPI session verification, and reading-library endpoints. The initial Supabase schema and private Storage isolation were verified in the development project. The reading-library migration is ready for a live smoke test. The frontend and deployment are pending.

1. Clone the team's GitHub repository and open its root. Run `git status --short --branch` to check your checkout.
2. Read [AGENTS.md](AGENTS.md), [PROJECT_SPEC.md](PROJECT_SPEC.md), [TASKS.md](TASKS.md) and [PROGRESS.md](PROGRESS.md). Agree on ownership and review the proposed contracts.
3. Put backend settings from [.env.example](.env.example) into the ignored `backend/.env`. For live session verification, set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` from the same project.

### Run the backend locally

From the repository root in PowerShell:

```powershell
py -3 -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. `GET /health` checks that the service is up. For `GET /api/v1/session`, use **Authorize** with a signed-in Supabase user's access token. A valid session returns the user's UUID. Missing or rejected tokens return 401. An unavailable Auth provider returns 503.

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

## Planned experience

- Sign in with Google, choose a language and proficiency level, then import an English text PDF or paste a passage into a private library.
- Read in guided, assisted or independent mode. Select a highlighted word or any sentence for a contextual explanation, simpler English, translation or audio.
- Answer section questions by text or voice. Receive feedback on the ideas understood, even when answering in another supported language.
- Revisit vocabulary and concepts on a spaced schedule. Resume reading and see section completion, comprehension and vocabulary mastery separately.

## Planned architecture and stack

| Layer | Technology and responsibility |
| --- | --- |
| Web client on Vercel | Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui and Lucide React for the responsive workspace. Recharts for analytics and MediaRecorder for voice answers. |
| REST backend on Render | Python, FastAPI and Pydantic for authenticated routes, validation and modular services. PyMuPDF for text PDFs. |
| AI services | Sarvam 105B via Token Factory for explanations, questions and grading. Sarvam Translate, Saaras and Bulbul for translation, transcription and speech. Document AI is optional for scans. |
| Data and identity | Supabase Auth with Google OAuth, PostgreSQL with Row Level Security and private Supabase Storage. |
| Learning logic | Deterministic vocabulary scores, rule-based assistance and SM-2 review scheduling. |

The browser obtains a Supabase session and calls FastAPI with the reader's token. FastAPI checks access, loads the relevant section and sends only the material needed for the requested AI operation. It validates results before persisting learning evidence. See the [specification](PROJECT_SPEC.md) for contracts and provider references.
