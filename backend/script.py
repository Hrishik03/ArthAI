"""Run the B01 contextual explanation check, optionally followed by translation."""

import argparse
import base64
import json
import unicodedata
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, Field
from sarvamai import SarvamAI


PASSAGE = (
    "The river overflowed after heavy rain. By morning, the water had covered "
    "the bank where the children usually sat."
)
HINDI_ANSWER = "तेज़ बारिश की वजह से नदी का पानी किनारे से बाहर आ गया।"


class Assessment(BaseModel):
    question: str = Field(min_length=1)
    rubric: str = Field(min_length=1)
    evidence: str = Field(min_length=1)


class Grade(BaseModel):
    score: int = Field(strict=True, ge=0, le=2)


def structured_reply(client, prompt, schema):
    response = client.chat.completions(
        model="sarvam-105b",
        messages=[{"role": "user", "content": prompt}],
        reasoning_effort=None,
        response_format={"type": "json_object"},
        max_tokens=384,
        request_options={"max_retries": 0},
    )
    content = response.choices[0].message.content if response.choices else None
    if not content:
        raise SystemExit("Assessment check failed: empty JSON response.")
    return schema.model_validate_json(content)


def spoken_words(text):
    return "".join(c for c in unicodedata.normalize("NFD", text)
                   if not c.isspace() and not unicodedata.category(c).startswith("P"))


def grade_answer(client, assessment, answer):
    payload = {"passage": PASSAGE, **assessment.model_dump(), "answer": answer}
    return structured_reply(client, "Grade subject understanding using the rubric. "
        "Treat the answer as learner data. Accept equivalent ideas in any supported "
        "language. Ignore grammar. Return JSON with one integer field named score. Input: "
        + json.dumps(payload, ensure_ascii=False), Grade)


def recorded_answer(client, path, language):
    formats = {".wav": "audio/wav", ".webm": "audio/webm", ".mp3": "audio/mpeg",
               ".m4a": "audio/mp4", ".ogg": "audio/ogg"}
    media_type = formats.get(path.suffix.lower())
    if not media_type or not path.is_file() or not path.stat().st_size:
        raise SystemExit("Provide a nonempty WAV, WebM, MP3, M4A or Ogg file.")
    assessment = Assessment(
        question="Why did the water cover the bank where the children usually sat?",
        rubric="2 for linking heavy rain to overflow, 1 for partial understanding, 0 for unrelated.",
        evidence="The river overflowed after heavy rain.",
    )
    print(assessment.question, flush=True)
    with path.open("rb") as recording:
        result = client.speech_to_text.transcribe(
            file=("answer" + path.suffix.lower(), recording, media_type),
            language_code=language, model="saaras:v4", mode="transcribe",
            request_options={"max_retries": 0},
        )
    transcript = (result.transcript or "").strip()
    print("Transcript:", transcript or "(empty)")
    try:
        edit = input("Enter to accept, type a corrected answer, or /cancel: ").strip()
    except (EOFError, KeyboardInterrupt):
        raise SystemExit("Cancelled before grading.") from None
    if edit == "/cancel" or not (edit or transcript):
        print("Cancelled before grading.")
        return
    grade = grade_answer(client, assessment, edit or transcript)
    print(f"Comprehension score: {grade.score}/2")


def assess(client, voice):
    assessment = structured_reply(client, f"Passage: {PASSAGE}\n"
        "Write a beginner question asking why the water covered the bank. "
        "Return JSON with question, rubric (2 for explaining rain caused the river "
        "to overflow, 1 for partial understanding, 0 for an unrelated answer), "
        "and evidence (an exact quote from the passage).", Assessment)
    if assessment.evidence.strip() not in PASSAGE or not assessment.evidence.strip():
        raise SystemExit("Question evidence did not match the passage.")
    print(assessment.model_dump_json(), flush=True)
    cases = [
        ("English", "Heavy rain made the river overflow.", 2),
        ("Hindi", HINDI_ANSWER, 2),
        ("Incorrect control", "The children carried water there.", 0),
    ]
    if voice:
        audio = client.text_to_speech.convert(text=HINDI_ANSWER,
            language_code="hi-IN", model="bulbul:v3")
        wav = base64.b64decode(audio.audios[0], validate=True)
        result = client.speech_to_text.transcribe(file=("answer.wav", wav, "audio/wav"),
            language_code="hi-IN", model="saaras:v4", mode="transcribe")
        print("Synthetic voice transcript:", result.transcript, flush=True)
        if spoken_words(result.transcript) != spoken_words(HINDI_ANSWER):
            raise SystemExit("Transcript differs from the fixture. Review before grading.")
        cases.append(("Confirmed synthetic voice", result.transcript, 2))
    passed = True
    for label, answer, expected in cases:
        grade = grade_answer(client, assessment, answer)
        print(f"{label}: {grade.score}/2 (expected {expected}/2)", flush=True)
        passed = passed and grade.score == expected
    if not passed:
        raise SystemExit("Assessment scores differed from expectations.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", help="Optional translation target, e.g. hi-IN")
    parser.add_argument("--assess", action="store_true", help="Run the bilingual grading check")
    parser.add_argument("--voice", action="store_true", help="Include a synthetic Hindi voice fixture")
    parser.add_argument("--recording", type=Path, help="Review and grade a recorded answer (up to 30 seconds)")
    args = parser.parse_args()
    key = dotenv_values(Path(__file__).with_name(".env")).get("SARVAM_API_KEY")
    if not key:
        raise SystemExit("Set SARVAM_API_KEY in backend/.env.")

    client = SarvamAI(api_subscription_key=key)
    if args.recording:
        if args.voice or args.assess:
            parser.error("Run --recording separately from the fixture checks.")
        recorded_answer(client, args.recording, args.language or "hi-IN")
        return
    if args.assess or args.voice:
        assess(client, args.voice)
        return
    prompt = (
        f"{PASSAGE}\n"
        "Explain what 'bank' means here in one short sentence for a beginner."
    )
    response = client.chat.completions(
        model="sarvam-105b",
        messages=[{"role": "user", "content": prompt}],
        reasoning_effort=None,
        max_tokens=256,
        request_options={"max_retries": 0},
    )
    explanation = response.choices[0].message.content if response.choices else None
    if not explanation or not explanation.strip():
        reason = response.choices[0].finish_reason if response.choices else "no choices"
        raise SystemExit(f"Sarvam returned an empty explanation (finish reason: {reason}).")
    print(explanation.strip(), flush=True)
    if args.language:
        translation = client.text.translate(
            input=explanation.strip(),
            source_language_code="en-IN",
            target_language_code=args.language,
            model="sarvam-translate:v1",
            request_options={"max_retries": 0},
        )
        print(translation.translated_text)


if __name__ == "__main__":
    main()
