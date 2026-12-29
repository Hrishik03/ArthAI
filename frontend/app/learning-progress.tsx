import { useEffect, useRef, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Spinner } from "@/components/ui/spinner";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { api, listAll, message, type Book } from "./api";

type Review = { id: string; item_type: "concept" | "vocabulary"; prompt: string; due_at: string };
type ReviewEntry = Pick<Review, "prompt" | "item_type"> & {
  reviewed_at: string; quality: number; assisted: boolean; next_due_at: string;
};
type Dashboard = {
  section_count: number; completed_sections: number; mastered_words: number; due_reviews: number;
  comprehension_trend: { section_id: string; created_at: string; percentage: number }[];
};
const levels = ["No recall", "Recognised after seeing the answer", "Partially recalled", "Recalled with difficulty", "Recalled with some effort", "Recalled easily"];
const date = (iso: string) => new Date(iso).toLocaleDateString(undefined, { dateStyle: "medium" });
const dateTime = (iso: string) => new Date(iso).toLocaleString(undefined, {
  dateStyle: "medium", timeStyle: "short",
});

function ReviewHistory({ refreshKey, scopedEntries }: { refreshKey: number; scopedEntries?: ReviewEntry[] }) {
  const [entries, setEntries] = useState<ReviewEntry[]>();
  const [error, setError] = useState(false);
  useEffect(() => {
    if (scopedEntries) return;
    let active = true;
    api<ReviewEntry[]>("/reviews/history").then(rows => {
      if (active) setEntries(rows);
    }).catch(() => { if (active) setError(true); });
    return () => { active = false; };
  }, [refreshKey, scopedEntries]);
  const history = scopedEntries ?? entries;

  return <section className="panel mt-6">
    <h2>Review history</h2>
    {error ? <p role="alert">Review history is unavailable. Reopen Reviews to try again.</p>
      : !history ? <p role="status"><Spinner /> Loading review history…</p>
      : !history.length ? <p>Your ratings will appear here after your first review.</p>
      : <Accordion type="single" collapsible className="divide-y divide-[var(--line)]">
        {history.map((entry, index) => (
          <AccordionItem key={index} value={String(index)}>
            <AccordionTrigger>
              <span dir="auto" className="min-w-0 flex-1 wrap-anywhere text-start">{entry.prompt}</span>
            </AccordionTrigger>
            <AccordionContent className="grid gap-1 px-3 pb-3">
              <small>{entry.item_type === "concept" ? "Concept" : "Vocabulary"} · <time dateTime={entry.reviewed_at}>{dateTime(entry.reviewed_at)}</time></small>
              <p>Self-rated recall {entry.quality}/5 · {entry.assisted ? "Used help" : "Independent"}</p>
              <small>Next review set for <time dateTime={entry.next_due_at}>{dateTime(entry.next_due_at)}</time></small>
            </AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>}
  </section>;
}

function AssessmentHistory({ scores }: { scores: Dashboard["comprehension_trend"] }) {
  return <Accordion type="single" collapsible className="rounded-xl border border-[var(--line)] bg-[var(--paper)]">
    <AccordionItem value="assessment-history">
      <AccordionTrigger className="px-4 py-3">
        <span className="flex-1">View assessment scores</span>
        <span className="rounded-full bg-white px-2.5 py-0.5 text-xs tabular-nums">{scores.length}</span>
      </AccordionTrigger>
      <AccordionContent className="px-3 pb-3 sm:px-4">
        <div className="flex justify-between px-3 pb-2 text-xs font-semibold text-[var(--ink)]">
          <span>Assessed on</span>
          <span>Score</span>
        </div>
        <ol className="divide-y divide-[var(--line)] rounded-lg border border-[var(--line)] bg-white">
          {[...scores].reverse().map((point, index) => (
            <li key={`${point.section_id}-${point.created_at}-${index}`} className="flex items-center justify-between gap-3 px-3 py-3">
              <time dateTime={point.created_at} className="grid gap-1 text-sm">
                <span className="font-medium">{date(point.created_at)}</span>
                <span className="text-xs opacity-75">{new Date(point.created_at).toLocaleTimeString(undefined, { timeStyle: "short" })}</span>
              </time>
              <span className="shrink-0 rounded-full bg-[#e6efe7] px-3 py-1 text-sm font-semibold tabular-nums text-[var(--green)]">
                {point.percentage}%
              </span>
            </li>
          ))}
        </ol>
      </AccordionContent>
    </AccordionItem>
  </Accordion>;
}

function Recall({ card, onSaved }: {card: Review; onSaved: (due: string) => void}) {
  const [quality, setQuality] = useState("");
  const [assisted, setAssisted] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const pending = useRef<{ submission_key: string; quality: number; assisted: boolean } | null>(null);
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!quality || saving) return;
    setSaving(true); setError("");
    try {
      pending.current ??= { submission_key: crypto.randomUUID(), quality: Number(quality), assisted };
      const result = await api<{ due_at: string }>("/reviews/" + card.id + "/ratings", "POST", pending.current);
      onSaved(result.due_at);
    } catch (e) { setError(message(e)); setSaving(false); }
  }
  return <form onSubmit={submit} className="grid gap-4">
    <small>{card.item_type === "concept" ? "Concept" : "Vocabulary"} · Due {date(card.due_at)}</small>
    <p dir="auto" className="text-xl break-words">{card.prompt}</p>
    <label>How well did you recall it?
      <select required value={quality} disabled={saving || Boolean(pending.current)} onChange={e => setQuality(e.target.value)}>
        <option value="">Choose a rating</option>
        {levels.map((label,i) => <option key={label} value={i}>{i} · {label}</option>)}
      </select>
    </label>
    <label>Did you use help?
      <select value={String(assisted)} disabled={saving || Boolean(pending.current)} onChange={e => setAssisted(e.target.value === "true")}>
        <option value="false">I tried independently</option><option value="true">I used help</option>
      </select>
    </label>
    {error && <p role="alert">{error}</p>}
    <button className="primary justify-self-start" disabled={!quality || saving}>{saving && <Spinner />}
      {saving ? "Saving rating…" : error ? "Retry rating" : "Save rating"}</button>
  </form>;
}

export default function LearningProgress() {
  const [view, setView] = useState<"reviews" | "progress">("reviews");
  const [documentId, setDocumentId] = useState("");
  const [documents, setDocuments] = useState<Book[]>([]);
  const [data, setData] = useState<{dashboard: Dashboard; cards: Review[]; hasDocuments: boolean; nextDue: string | null; history?: ReviewEntry[]}>();
  const [load, refresh] = useState(0);
  const [error, setError] = useState("");
  const [receipt, setReceipt] = useState("");
  useEffect(() => {
    let active = true;
    async function loadProgress() {
      const library = await listAll<Book>("/documents");
      if (!active) return;
      setDocuments(library);
      if (documentId && !library.some(book => book.id === documentId)) {
        setDocumentId("");
        return;
      }
      if (documentId) {
        const result = await api<{dashboard: Dashboard; cards: Review[]; next_due: string | null; history: ReviewEntry[]}>(
          "/documents/" + documentId + "/learning",
        );
        if (active) setData({dashboard: result.dashboard, cards: result.cards, hasDocuments: true,
          nextDue: result.next_due, history: result.history});
        return;
      }
      const dashboard = await api<Dashboard>("/dashboard");
      const hasDocuments = library.length > 0;
      const cards = hasDocuments && dashboard.due_reviews > 0
        ? await listAll<Review>("/reviews/due") : [];
      const next = hasDocuments && !cards.length
        ? await api<{ due_at: string | null }>("/reviews/next") : null;
      if (active) setData({dashboard, hasDocuments, nextDue: next?.due_at ?? null,
        cards: cards.sort((a,b) => Date.parse(a.due_at) - Date.parse(b.due_at))});
    }
    loadProgress().catch(e => { if (active) setError(message(e)); });
    return () => { active = false; };
  }, [load, documentId]);
  function reload() { setError(""); setData(undefined); refresh(i => i + 1); }
  const dashboard = data?.dashboard;
  const card = data?.cards[0];
  return <>
    <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
      <h1>Progress &amp; reviews</h1>
      <select className="document-filter ml-auto" aria-label="Filter by document" value={documentId}
        onChange={event => {
          setDocumentId(event.target.value);
          setData(undefined);
          setError("");
          setReceipt("");
        }}>
        <option value="">All documents</option>
        {documents.map(book => <option key={book.id} value={book.id}>
          {book.title} ({book.source_type === "pdf" ? "PDF" : "Text"})
        </option>)}
      </select>
    </div>
    <nav aria-label="Learning views" className="mb-6 flex gap-2">
      <button aria-pressed={view === "reviews"} onClick={() => setView("reviews")}>Reviews</button>
      <button aria-pressed={view === "progress"} onClick={() => setView("progress")}>Progress</button>
    </nav>
    {error ? <div role="alert">{error}<button onClick={reload}>Retry loading progress</button></div>
      : !dashboard ? <p role="status"><Spinner /> Loading progress…</p> : view === "reviews" ? <>
        <section className="panel"><h2>{data.cards.length} {data.cards.length === 1 ? "card ready" : "cards ready"} to review</h2>
          {receipt && <p role="status">{receipt}</p>}
          {card ? <Recall key={card.id} card={card} onSaved={() => {
            setReceipt("Rating saved."); reload();
          }} /> : !data.hasDocuments ? <p>Add a document to resume reviews.</p> : <>
            <p>You’re caught up.</p>
            {data.nextDue
              ? <p>Next review <time dateTime={data.nextDue}>{new Date(data.nextDue).toLocaleString(undefined, {
                dateStyle: "medium", timeStyle: "short",
              })}</time></p>
              : <p>No reviews scheduled yet.</p>}
          </>}
        </section>
        <ReviewHistory key={documentId} refreshKey={load} scopedEntries={data.history} />
      </> : <>
        <dl className="mb-6 grid gap-3 sm:grid-cols-2">
          <div className="panel"><dt>Reading</dt><dd>{dashboard.completed_sections} of {dashboard.section_count} sections completed</dd></div>
          <div className="panel"><dt>Vocabulary</dt><dd>{dashboard.mastered_words} words mastered</dd></div>
        </dl>
        <section className="panel"><h2>Comprehension scores</h2>
          <p>Scores include practice. Reading mode uses the first graded answer for each section revision.</p>
          {dashboard.comprehension_trend.length ? <>
            <div className="min-w-0"><ResponsiveContainer width="100%" height={200}>
              <LineChart data={dashboard.comprehension_trend} margin={{left:0,right:20}}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="created_at" tickFormatter={date} minTickGap={30}/>
                <YAxis domain={[0,100]} unit="%" width={52}/>
                <Tooltip labelFormatter={value => date(String(value))} />
                <Line name="Comprehension" unit="%" type="linear" dataKey="percentage" stroke="#14664e" strokeWidth={2} isAnimationActive={false}/>
              </LineChart>
            </ResponsiveContainer></div>
            <AssessmentHistory scores={dashboard.comprehension_trend} />
          </> : <p>Complete a section assessment to see your scores here.</p>}
        </section>
      </>}
  </>;
}
