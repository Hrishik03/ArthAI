# ArthAI

**A multilingual reading companion for the Sarvam AI Hackathon**
Track: Build something that helps people read more and remember it.

## Project overview

ArthAI helps people understand, remember, and become more independent when reading in English. It’s designed for students working through course material, professionals reading manuals or reports, and anyone tackling a difficult article or guide. Readers can bring their own material and ask for help with a word or sentence as they read.

Readers can then explain what they understood in a supported language, by typing or speaking. ArthAI checks their understanding of the passage, so difficulty expressing an answer in English needn’t hide what they learned. The planned learning loop uses reading and assessment results to adjust the level of help and schedule reviews of vocabulary and ideas over time.

## What works today

Import an English text PDF or paste a passage into a private library. Select a word or sentence for an explanation, simpler English, translation, or audio playback. Answer a question about the passage by typing or by reviewing a voice transcript. ArthAI grades the ideas in the answer against a passage-based rubric and saves your reading position.

The backend also highlights difficult vocabulary, suggests reading modes, and schedules spaced reviews. The learning dashboard shows comprehension and vocabulary mastery separately.

**Web client in testing** · Import a text PDF or pasted passage into your private library. In the reader, tap a highlighted word or select a sentence for help. Play an explanation in a supported language, then check your understanding with a typed answer or an editable voice transcript. Practice again for more feedback. Adaptive reading mode uses your first graded answer for each section revision.

In **Progress & reviews**, rate due vocabulary and concept cards, see your next review date, and track completed sections, mastered words, and comprehension scores.

## What’s planned

- **Scanned and mixed PDFs:** Sarvam Document AI for meaningful image-based text that local extraction misses.

## Sarvam integrations and language coverage

**4 Sarvam products integrated · 23 languages supported across text translation and voice input**
Coverage includes all **22 scheduled Indian languages plus English**.

| Sarvam product | Status | Role and language coverage |
| --- | --- | --- |
| Sarvam 105B via Token Factory | Integrated | Contextual explanations, questions, and comprehension grading. Direct grading in 11 languages. The other 12 use translation-assisted grading and preserve the original answer. |
| Sarvam Translate | Integrated | Localized reading help, questions, and feedback in 23 languages. |
| Sarvam Saaras v4 | Integrated | Spoken answer transcription in 23 languages. |
| Sarvam Bulbul v3 | Integrated | Spoken explanations in 11 languages. |
| Sarvam Document AI | Planned | OCR for scanned and mixed PDFs. |

These counts describe provider coverage. `GET /api/v1/languages` lists feature support and live verification separately. One live assessment check gave equivalent English, Hindi, and Urdu answers the same score.

## How it fits together

FastAPI checks the reader’s Supabase session before accessing private documents and progress. PyMuPDF extracts selectable text locally. FastAPI calls Sarvam with the relevant passage or answer. Supabase PostgreSQL and private Storage hold the reading library and assessment results.

[Run the backend and try the demo](BACKEND_TESTING.md) · [Run the web client](frontend/README.md) · [Frontend API handoff](FRONTEND_API.md) · [Project spec](PROJECT_SPEC.md) · [Roadmap](TASKS.md)
