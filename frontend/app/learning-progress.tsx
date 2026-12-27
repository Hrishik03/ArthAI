import { useEffect, useRef, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Spinner } from "@/components/ui/spinner";
import { api, listAll, message } from "./api";

type Review = { id: string; item_type: "concept" | "vocabulary"; prompt: string; due_at: string };
type Dashboard = {
  section_count: number; completed_sections: number; mastered_words: number; due_reviews: number;
  comprehension_trend: { section_id: string; created_at: string; percentage: number }[];
};
const levels = ["No recall", "Recognised after seeing the answer", "Partially recalled", "Recalled with difficulty", "Recalled with some effort", "Recalled easily"];
const date = (iso: string) => new Date(iso).toLocaleDateString(undefined, { dateStyle: "medium" });
const cardRef = (id: string) => id.slice(0, 8);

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
    <small>{card.item_type === "concept" ? "Concept" : "Vocabulary"} · Card {cardRef(card.id)} · Due {date(card.due_at)}</small>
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
  const [data, setData] = useState<{dashboard: Dashboard; cards: Review[]}>();
  const [load, refresh] = useState(0);
  const [error, setError] = useState("");
  const [receipt, setReceipt] = useState("");
  useEffect(() => {
    let active = true;
    Promise.all([api<Dashboard>("/dashboard"), listAll<Review>("/reviews/due")]).then(([dashboard,cards]) => {
      if (active) setData({dashboard, cards: cards.sort((a,b) => Date.parse(a.due_at) - Date.parse(b.due_at))});
    }).catch(e => { if (active) setError(message(e)); });
    return () => { active = false; };
  }, [load]);
  function reload() { setError(""); setData(undefined); refresh(i => i + 1); }
  const dashboard = data?.dashboard;
  const card = data?.cards[0];
  return <>
    <h1 className="mb-6">Learning progress</h1>
    {receipt && <p className="mb-4" role="status">{receipt}</p>}
    {error ? <div role="alert">{error}<button onClick={reload}>Retry loading progress</button></div>
      : !dashboard ? <p role="status"><Spinner /> Loading progress…</p> : <>
        <dl className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          {[
            ["Sections completed", dashboard.completed_sections + " / " + dashboard.section_count],
            ["Vocabulary words mastered", dashboard.mastered_words], ["Reviews due", dashboard.due_reviews],
          ].map(([label,value]) => <div className="panel" key={label}><dt>{label}</dt><dd className="text-3xl font-semibold">{value}</dd></div>)}
        </dl>
        <section className="panel my-6"><h2>Due reviews</h2>
          {card ? <Recall key={card.id} card={card} onSaved={due => {
            setReceipt("Card " + cardRef(card.id) + " rated. Next review on " + date(due) + "."); reload();
          }} /> : <p>You’re caught up. Your next due cards will appear here.</p>}
        </section>
        <section className="panel"><h2>Comprehension scores</h2>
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
            <details><summary className="cursor-pointer">View assessment scores</summary>
              <ol className="mt-2">{dashboard.comprehension_trend.map((p,i) =>
                <li key={i}>{new Date(p.created_at).toLocaleString()} · {p.percentage}%</li>)}</ol>
            </details>
          </> : <p>Complete a section assessment to see your scores here.</p>}
        </section>
      </>}
  </>;
}
