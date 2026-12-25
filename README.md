# ArthAI

**A multilingual reading companion for the Sarvam AI Hackathon**  
Track: Build something that helps people read more and remember it.

A reader can understand a science lesson and still struggle to explain it in English. Translating every paragraph can get them through today's lesson while giving them few opportunities to practise the words they will need tomorrow. ArthAI aims to offer help at the word or sentence where the reader needs it, then fade that help as they learn. Readers can demonstrate subject comprehension in their preferred supported language.

## Repository status and preliminary setup

The backend includes a Sarvam proof of concept and a FastAPI foundation. The initial Supabase migration is in `supabase/migrations/`. Applying it to a Supabase environment and checking real Storage API access are pending. The frontend and deployment are pending.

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
