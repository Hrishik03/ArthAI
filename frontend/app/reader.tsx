import { Spinner } from "@/components/ui/spinner";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { api, message, spokenExplanation, type Language, type Passage } from "./api";
import Assessment from "./section-assessment";

type Span = [number, number];
type Action = "explanation" | "translation" | "simplification" | "audio";

function Help({ passage, language, span }: { passage: Passage; language: Language; span: Span }) {
  const [text, setText] = useState("");
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => () => { if (url) URL.revokeObjectURL(url); }, [url]);
  const mounted = useRef(false);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  async function ask(kind: Action) {
    setBusy(true); setError(""); setUrl(""); setText("");
    const selection = { revision: passage.revision, start: span[0], end: span[1], language: language.code };
    const path = "/sections/" + passage.id;
    try {
      if (kind === "audio") {
        const blob = await spokenExplanation(path + "/audio", selection);
        if (mounted.current) setUrl(URL.createObjectURL(blob));
      } else {
        const answer = await api<{text: string}>(path + "/assistance", "POST", { ...selection, kind });
        setText(answer.text);
      }
    } catch (e) { setError(message(e)); } finally { setBusy(false); }
  }
  const actions: [Action, string][] = [["explanation","Explain"],["simplification","Simplify"],["translation","Translate"],["audio","Listen"]];
  return <aside className="panel" aria-label="Selection help">
    <blockquote>{Array.from(passage.text).slice(...span).join("")}</blockquote>
    <div className="flex flex-wrap gap-2">{actions.map(([kind,label]) =>
      <button className="secondary" key={kind} disabled={busy || (kind === "audio" && !language.audio_explanations) || (kind === "translation" && !language.translation)} onClick={() => ask(kind)}>{label}</button>)}</div>
    {!language.audio_explanations && <small>Audio explanations are unavailable in {language.english_name}.</small>}
    {busy && <p role="status"><Spinner /> Preparing help…</p>}
    {text && <p aria-live="polite" dir="auto">{text}</p>}
    {url && <audio controls src={url} aria-label="Spoken explanation" />}
    {error && <p role="alert">{error}</p>}
  </aside>;
}

export default function Reader({ passage, language }: { passage: Passage; language: Language }) {
  const root = useRef<HTMLDivElement>(null);
  const [span, choose] = useState<Span>();
  const [error, setError] = useState("");
  useEffect(() => {
    function select() {
      const sel = window.getSelection();
      if (!root.current || !sel?.rangeCount || sel.isCollapsed) return;
      const range = sel.getRangeAt(0);
      if (!root.current.contains(range.commonAncestorContainer)) return;
      const prefix = range.cloneRange();
      prefix.selectNodeContents(root.current);
      prefix.setEnd(range.startContainer, range.startOffset);
      const start = Array.from(prefix.toString()).length;
      const length = Array.from(range.toString()).length;
      if (length > 500 || !range.toString().trim()) {
        choose(undefined); setError("Select up to 500 characters containing a word."); return;
      }
      setError(""); choose([start, start + length]);
    }
    document.addEventListener("selectionchange", select);
    return () => document.removeEventListener("selectionchange", select);
  }, []);
  const chars = Array.from(passage.text);
  const content: ReactNode[] = [];
  let cursor = 0;
  for (const [start, end] of passage.highlights) {
    content.push(chars.slice(cursor, start).join(""), <mark key={start} role="button" tabIndex={0}
      className="cursor-pointer rounded bg-amber-100 text-inherit underline decoration-dotted underline-offset-4"
      onClick={() => { if (window.getSelection()?.isCollapsed) { setError(""); choose([start,end]); } }}
      onKeyDown={e => { if (["Enter"," "].includes(e.key)) { e.preventDefault(); setError(""); choose([start,end]); } }}>
      {chars.slice(start,end).join("")}</mark>);
    cursor = end;
  }
  content.push(chars.slice(cursor).join(""));
  return <>
    <small>{passage.mode} mode · {language.english_name} · <bdi lang={language.code}>{language.native_name}</bdi></small>
    <p>Select a word or sentence for reading help.</p>
    <div className="passage" ref={root} lang="en">{content}</div>
    {error && <p role="alert">{error}</p>}
    {span && <Help key={span.join("-")} span={span} passage={passage} language={language} />}
    <Assessment section={passage.id} language={language} />
  </>;
}
