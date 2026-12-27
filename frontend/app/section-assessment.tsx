import { Spinner } from "@/components/ui/spinner";
import { useEffect, useRef, useState } from "react";
import { Textarea } from "@/components/ui/textarea";
import { api, message, type Language } from "./api";

type Quiz = { id: string; questions: [{id: string; text: string}] };
type Grade = { percentage: number; feedback: string };

export default function Assessment({ section, language }: { section: string; language: Language }) {
  const [quiz, setQuiz] = useState<Quiz>();
  const [answer, setAnswer] = useState("");
  const [grade, setGrade] = useState<Grade>();
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const recording = useRef<MediaRecorder | null>(null);
  const timer = useRef<number>(undefined);
  const alive = useRef(false);
  const submission = useRef({ text: "", key: "" });
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      window.clearTimeout(timer.current);
      const recorder = recording.current;
      if (recorder?.state === "recording") recorder.stop();
      recorder?.stream.getTracks().forEach(track => track.stop());
    };
  }, []);
  async function generate() {
    setStatus("Preparing question…"); setError("");
    try {
      const next = await api<Quiz>("/sections/" + section + "/assessments", "POST", { language: language.code });
      setQuiz(next);
      setGrade(undefined);
      setAnswer("");
      submission.current = { text: "", key: "" };
    }
    catch (e) { setError(message(e)); } finally { setStatus(""); }
  }
  async function submit() {
    if (!quiz || !answer.trim()) return;
    setStatus("Checking answer…"); setError("");
    try {
      const text = answer.trim();
      if (submission.current.text !== text) submission.current = { text, key: crypto.randomUUID() };
      setGrade(await api<Grade>("/assessments/" + quiz.id + "/attempts", "POST", {
        language: language.code, submission_key: submission.current.key, answers: [{question_id: quiz.questions[0].id, text}],
      }));
    } catch (e) { setError(message(e)); } finally { setStatus(""); }
  }
  async function record() {
    setStatus("Opening microphone…"); setError("");
    let stream: MediaStream | undefined;
    try {
      const mime = ["audio/webm","audio/mp4","audio/ogg"].find(type => MediaRecorder.isTypeSupported(type));
      if (!mime) throw new Error("This browser cannot record a supported audio format. Type your answer below.");
      stream = await navigator.mediaDevices.getUserMedia({audio:true});
      if (!alive.current) { stream.getTracks().forEach(track => track.stop()); return; }
      const recorder = new MediaRecorder(stream, {mimeType:mime});
      const chunks: Blob[] = [];
      recording.current = recorder;
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      recorder.onstop = async () => {
        recorder.stream.getTracks().forEach(track => track.stop());
        window.clearTimeout(timer.current);
        if (!alive.current) return;
        setStatus("Transcribing…");
        try {
          const clip = new Blob(chunks, {type:mime});
          if (!clip.size || clip.size > 5 * 1024 ** 2) throw new Error("Record a shorter answer or type it below.");
          const form = new FormData();
          form.set("language",language.code); form.set("audio",clip,"answer." + mime.split("/")[1]);
          const { transcript } = await api<{ transcript: string }>("/transcriptions","POST",form);
          setAnswer(transcript);
        } catch (e) { setError(message(e)); } finally { setStatus(""); }
      };
      recorder.start(); setStatus("Recording…");
      timer.current = window.setTimeout(() => { if (recorder.state === "recording") recorder.stop(); }, 29000);
    } catch (e) { stream?.getTracks().forEach(track => track.stop()); setError(message(e)); setStatus(""); }
  }
  return <section className="panel my-6" aria-label="Section assessment">
    <h2>Check your understanding</h2>
    {quiz ? <>
      <p lang={language.code} dir={language.direction}>{quiz.questions[0].text}</p>
      <label>Your answer in {language.english_name}
        <Textarea dir={language.direction} lang={language.code} rows={3} value={answer} maxLength={2000}
          disabled={Boolean(status || grade)} onChange={e => setAnswer(e.target.value)} /></label>
      {!grade && <div className="flex flex-wrap gap-2">
        {language.voice_input && typeof MediaRecorder !== "undefined" && <button className="secondary"
          disabled={Boolean(status && status !== "Recording…")} onClick={status === "Recording…" ? () => recording.current?.stop() : record}>
          {status === "Recording…" ? "Stop recording" : "Record answer"}</button>}
        <button className="primary" disabled={Boolean(status) || !answer.trim()} onClick={submit}>Submit answer</button>
      </div>}
      {grade && <div role="status"><strong>Comprehension score · {grade.percentage}%</strong>
        <p dir="auto">{grade.feedback}</p></div>}
      {grade && <button className="secondary" disabled={Boolean(status)} onClick={generate}>Practice again</button>}
    </> : <button className="secondary" disabled={Boolean(status)} onClick={generate}>Get a question</button>}
    {status && <small role="status">{status === "Recording…" ? <span aria-hidden="true" className="inline-block size-2 rounded-full bg-red-600" /> : <Spinner />} {status}</small>}
    {error && <p role="alert">{error}</p>}
  </section>;
}
