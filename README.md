# ArthAI

### Read beyond language barriers. Understand deeply. Remember longer.

**An adaptive, multilingual AI reading companion powered by Sarvam AI.**

![Sarvam AI](https://img.shields.io/badge/Powered%20by-Sarvam%20AI-7254C7)
![Next.js](https://img.shields.io/badge/Frontend-Next.js-black)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)
![Supabase](https://img.shields.io/badge/Database-Supabase-3ECF8E)

**Sarvam AI Hackathon track:** Build something that helps people read more and remember it.

[How it works](#how-arthai-works) · [Sarvam AI](#why-sarvam-ai-is-central-to-arthai) · [Architecture](#project-architecture) · [Current status](#what-works-today) · [Run locally](#run-locally)

## The problem

English is a gateway to academic material, professional knowledge and online information. For readers who are more comfortable in an Indian language, however, understanding a difficult English passage can mean repeatedly switching between dictionaries, translators and AI chatbots.

These tools can resolve immediate doubts, but they do not necessarily teach readers to understand the next passage independently. Moreover, a learner who understands a concept may struggle to demonstrate that understanding in English. Reading more does not automatically mean remembering more.

ArthAI is designed for students, regional-language speakers, self-directed learners and professionals navigating English textbooks, articles, reports and manuals.

## Our solution

ArthAI turns a reader's own material into an interactive, personalised learning experience. Rather than replacing the original English text with a translation, it keeps the source visible and provides contextual assistance when needed.

The reader can understand difficult words in context, listen to explanations, demonstrate comprehension in a familiar language, and revisit vocabulary and concepts through spaced repetition.

**The goal is not to make translation easier forever. It is to help readers need it less over time.**

| Conventional reading assistance | ArthAI |
| --- | --- |
| Translates text on demand | Explains selected words and sentences in their passage context |
| Offers similar assistance each time | Suggests assistance levels based on learning evidence |
| Often ends once the doubt is resolved | Connects reading to comprehension checks and scheduled recall |
| May conflate English expression with understanding | Accepts answers in supported languages using a shared concept rubric |
| Primarily text-based interaction | Combines reading, listening, typing and speaking |

## How ArthAI works

1. **Bring your own content:** Sign in, choose a preferred language and import a text-based English PDF or paste a passage.
2. **Read with contextual support:** Select a difficult word or sentence, or tap highlighted vocabulary. Request an explanation, simpler English, translation or supported audio playback.
3. **Check understanding:** Answer a passage-grounded question in a supported language by typing or recording speech. Review and correct the transcript before submission.
4. **Receive meaningful feedback:** AI evaluates the ideas expressed against a passage-based rubric, rather than treating English fluency as the sole measure of comprehension.
5. **Adapt the reading experience:** Learning rules use assessment results and vocabulary mastery to suggest guided, assisted or independent reading. Help remains available on demand.
6. **Remember through recall:** Review vocabulary and concept cards using spaced repetition. Track comprehension, mastery and reading progress separately.

### An illustrative reading session

A Marathi-speaking student imports an English article about inflation. They encounter the phrase *purchasing power* and request an explanation in Marathi. Instead of merely translating the words, ArthAI explains how rising prices affect what a fixed amount of money can buy.

The student then answers a question about the passage in Marathi, using text or speech. ArthAI evaluates the underlying concept, records the learning result and schedules relevant material for later recall. As the student's performance improves, the system can suggest less intensive reading assistance.

This is an illustrative workflow, not a claim of measured learning outcomes.

## Why Sarvam AI is central to ArthAI

The key challenge is not simply translating English into Indian languages. It is enabling a continuous learning loop across language boundaries: contextual understanding, accessible expression, comprehension evaluation and recall.

Sarvam provides the language and speech capabilities that make this possible within a single application.

| Sarvam product | Integration | Contribution to the learning experience |
| --- | --- | --- |
| **Sarvam 105B via Token Factory** | `sarvam-105b` | Explains selected text in context, simplifies English, generates passage-grounded questions and rubrics, and evaluates confirmed answers. |
| **Sarvam Translate** | `sarvam-translate:v1` | Localises explanations, questions and feedback; enables translation-assisted grading where direct grading is not supported by the application. |
| **Sarvam Saaras v4** | Speech-to-text | Lets learners express understanding through speech in a supported language, with an editable transcript before grading. |
| **Sarvam Bulbul** | `bulbul:v4-flash` | Converts explanations into spoken audio for supported languages, reducing dependence on reading alone. |

### Language coverage

| Capability | Supported languages |
| --- | ---: |
| Translation and voice input | 23 |
| Direct comprehension grading | 11 |
| Translation-assisted grading | Remaining 12 |
| Audio playback enabled by ArthAI | 11 |

| Feature | Languages |
| --- | --- |
| Translation and voice input (speech-to-text) | Assamese, Bengali, Bodo, Dogri, English, Gujarati, Hindi, Kannada, Kashmiri, Konkani, Maithili, Malayalam, Manipuri, Marathi, Nepali, Odia, Punjabi, Sanskrit, Santali, Sindhi, Tamil, Telugu, Urdu |
| Audio playback (text-to-speech) | Bengali, English, Gujarati, Hindi, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil, Telugu |

The 23-language registry covers all 22 scheduled Indian languages plus English. Coverage describes configured capabilities, not exhaustive live quality verification. The public `GET /api/v1/languages` endpoint exposes feature availability and verification information separately.

For translation-assisted grading, the original confirmed answer is preserved and the translated answer is evaluated against the same underlying rubric. A recorded live smoke test awarded equivalent English, Hindi and Urdu answers the same score on one passage. This is promising initial evidence, not a comprehensive multilingual fairness benchmark.

### AI and deterministic learning rules

Sarvam handles language understanding, generation, translation and speech. ArthAI's application logic controls learning-state updates, reading-mode suggestions and review scheduling. Provider outputs are validated before they affect learning records.

This separation makes the adaptive learning loop more predictable and testable than delegating every decision to an LLM.

## Project architecture

```mermaid
flowchart TD
    U["Reader"] --> F["Next.js web client<br/>Library · Reader · Assessments · Reviews"]
    F -->|"Sign-in"| A["Supabase Auth"]
    A -->|"Session token"| F
    F -->|"Authenticated REST requests"| B["FastAPI backend"]
    B -->|"Verify session"| A
    B --> D["Document ingestion<br/>PyMuPDF / pasted text"]
    B --> H["Contextual reading assistance"]
    B --> Q["Comprehension assessment"]
    H --> S["Sarvam AI services"]
    Q --> S
    S --> L["105B · Translate · Saaras · Bulbul"]
    H --> M["Validated learning events"]
    Q --> M
    M --> E["Mastery · Adaptive modes · SM-2"]
    B --> P["Supabase PostgreSQL<br/>Private Storage"]
    D --> P
    E --> P
    P -->|"Progress and due reviews"| B
```

### Technology stack

| Layer | Technology |
| --- | --- |
| Web client | Next.js, TypeScript, Tailwind CSS, shadcn/ui, Recharts |
| API | Python, FastAPI, Pydantic, HTTPX |
| AI | Sarvam 105B, Translate, Saaras v4, Bulbul v4 Flash |
| Document processing | PyMuPDF |
| Authentication and persistence | Supabase Auth, PostgreSQL, private Storage, row-level security |
| Learning engine | Deterministic mastery rules, adaptive reading modes, SM-2 spaced repetition |
| Deployment targets | Vercel and Render (deployment verification pending) |

Sarvam REST calls are made server-side. The browser sends the relevant selection, answer or recording to FastAPI; provider credentials remain outside the client. The backend validates responses and uses authenticated, owner-scoped data access. Private rubrics are not exposed to the reader.

### Adaptive learning loop

```mermaid
flowchart LR
    R["Read"] --> H["Request help"]
    H --> C["Check comprehension"]
    C --> M["Update learning state"]
    M --> A["Suggest reading mode"]
    M --> S["Schedule recall"]
    S --> V["Review vocabulary and concepts"]
    V --> M
    A --> R
```

Guided mode offers more vocabulary support; assisted mode reduces that support; independent mode prioritises reading with help still available. Adaptation uses the first graded attempt for each current section revision, so repeat practice does not replace the initial assessment signal. Vocabulary and concept mastery are tracked separately. SM-2 adjusts future review intervals based on recall ratings.

## What works today

**Status as of 29 December 2026:** [ArthAI is live](https://arthai-pi.vercel.app/). The deployed sign-in and core reading smoke test passed.

| Feature | Current state |
| --- | --- |
| Authentication, language preferences and private library | Implemented |
| Text PDF and pasted-text import, section navigation and resume | Implemented |
| Vocabulary highlights and contextual reading assistance | Implemented |
| Translation and supported audio explanations | Implemented |
| Passage-based question generation and grading | Implemented |
| Voice transcription and editable answers | Implemented |
| Adaptive reading modes and vocabulary/concept mastery | Implemented |
| Spaced-repetition review queue and rating persistence | Implemented |
| Progress dashboard and comprehension trends | Implemented |
| Library deletion for pasted text and PDFs | Verified with two test accounts on hosted Supabase |
| Backend regression checks | Passed |
| Deployed demo on Vercel and Render | Live. Google sign-in, text and PDF import, contextual help, English and Hindi assessment, and reviews smoke-tested. |
| Scanned/mixed PDF OCR using Sarvam Document AI | Planned |

### Verification evidence

The development logs record live Sarvam proof-of-concept calls, authenticated backend smoke tests, two-user access isolation checks, hosted review persistence checks, and successful frontend TypeScript and production builds. Desktop and mobile browser fixture tests cover core reader interactions and failure handling.

Live provider checks and simulated tests are documented separately in [PROGRESS.md](PROGRESS.md). Real-device browser microphone/playback coverage, exhaustive language quality checks and final deployment verification are not complete.

## Suggested reviewer walkthrough

- Import a short English passage containing unfamiliar vocabulary.
- Select a word and compare its contextual explanation with a translation in your preferred language.
- Listen to an explanation where playback is supported.
- Generate a comprehension question and answer in a supported language, optionally using speech.
- Inspect the feedback, practice again and open **Progress & reviews** to rate a due card and see the next review date.

## Run locally

The project uses separate frontend and backend services and requires a configured Supabase project and Sarvam API access.

```bash
git clone https://github.com/Hrishik03/ArthAI.git
cd ArthAI
```

Follow the [backend setup and smoke-test guide](BACKEND_TESTING.md) for environment configuration, database migrations and API testing. Then follow the [frontend setup guide](frontend/README.md) to configure and start the web client. Keep private API keys in ignored server-side environment files.

## Repository guide

| Path | Purpose |
| --- | --- |
| [frontend/](frontend/) | Web application and reading experience |
| [backend/](backend/) | FastAPI services, Sarvam integration and tests |
| [supabase/](supabase/) | Database migrations and learning-state persistence |
| [PROJECT_SPEC.md](PROJECT_SPEC.md) | Product requirements and technical design |
| [FRONTEND_API.md](FRONTEND_API.md) | API contracts and integration examples |
| [TASKS.md](TASKS.md) | Implementation roadmap |
| [PROGRESS.md](PROGRESS.md) | Development and verification history |

## Limitations and next steps

- Complete integration regression, real-device checks and deployment verification.
- Expand live multilingual evaluation with fluent speakers and more varied passages.
- Improve the curated vocabulary difficulty signals and validate adaptation with actual learners.
- Evaluate Sarvam Document AI for scanned and mixed PDFs. The current import flow is designed for selectable text.
- Measure reading independence, comprehension and delayed recall through user studies. Improved learning outcomes are the project's objective, not yet a demonstrated result.

## License

[MIT](LICENSE)

---

**Built for the Sarvam AI Hackathon — making knowledge more accessible without making readers permanently dependent on AI.**
