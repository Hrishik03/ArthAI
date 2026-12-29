import { Spinner } from "@/components/ui/spinner";
import { useEffect, useState, type FormEvent } from "react";
import { Dialog } from "radix-ui";
import { Input } from "@/components/ui/input";
import Reader from "./reader";
import type { Language } from "./api";
import { ArrowLeft, ArrowRight, BookOpen, ChevronRight, FileText, Plus, Search, Upload, X } from "lucide-react";
import { api, listAll, message, type Book, type Passage, type Section } from "./api";

function DeleteDocument({ book, onDeleted }: { book: Book; onDeleted: () => void }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function remove() {
    setBusy(true);
    setError("");
    try {
      await api("/documents/" + book.id, "DELETE");
      onDeleted();
    } catch (err) {
      setError(message(err));
      setBusy(false);
    }
  }
  return <Dialog.Root open={open} onOpenChange={value => {
    if (!busy) { setError(""); setOpen(value); }
  }}>
    <Dialog.Trigger aria-label={"Delete " + book.title} className="delete-trigger">Delete</Dialog.Trigger>
    <Dialog.Portal>
      <Dialog.Overlay className="fixed inset-0 z-20 bg-black/35" />
      <Dialog.Content className="modal panel">
        <Dialog.Title>Delete document?</Dialog.Title>
        <Dialog.Description>“{book.title}” and its reading history will be permanently deleted.</Dialog.Description>
        {error && <p role="alert">{error}</p>}
        <div className="flex flex-wrap justify-end gap-2">
          <Dialog.Close disabled={busy} className="secondary">Cancel</Dialog.Close>
          <button disabled={busy} className="primary delete-confirm" onClick={remove}>
            {busy ? <><Spinner /> Deleting…</> : "Delete document"}
          </button>
        </div>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}

function ImportDialog({ onImport }: { onImport: (book: Book) => void }) {
  const [open, setOpen] = useState(false);
  const [pdf, setPdf] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const title = String(form.get("title")).trim();
    const text = String(form.get("text") ?? "");
    const file = form.get("file");
    if (!title) return setError("Give this document a title.");
    if (!pdf && !text.trim()) return setError("Paste a passage before importing.");
    if (pdf && (!(file instanceof File) || !file.size || !/\.pdf$/i.test(file.name) || file.size > 8 * 1024 ** 2))
      return setError("Choose a non-empty PDF up to 8 MiB.");
    setBusy(true);
    setError("");
    try {
      const { id } = await api<{ id: string }>("/documents", "POST", pdf ? form : { title, text });
      setOpen(false);
      onImport({ id, title, source_type: pdf ? "pdf" : "paste", created_at: new Date().toISOString(), resume_section_id: null });
    } catch (err) { setError(message(err)); }
    finally { setBusy(false); }
  }
  return <Dialog.Root open={open} onOpenChange={value => {
    if (!busy) { setOpen(value); setError(""); setPdf(false); }
  }}>
    <Dialog.Trigger className="primary"><Plus /> Add document</Dialog.Trigger>
    <Dialog.Portal>
      <Dialog.Overlay className="fixed inset-0 z-20 bg-black/35" />
      <Dialog.Content className="modal panel">
        <Dialog.Close disabled={busy} aria-label="Close" className="absolute top-3 right-3"><X /></Dialog.Close>
        <Dialog.Title>Add document</Dialog.Title>
        <Dialog.Description>Only you can access this in your library.</Dialog.Description>
        <div className="flex gap-2">
          {[false, true].map(value => <button key={String(value)} disabled={busy} aria-pressed={pdf === value}
            className="secondary flex-1" onClick={() => { setError(""); setPdf(value); }}>
            {value ? <><Upload /> Upload PDF</> : <><FileText /> Paste text</>}
          </button>)}
        </div>
        <form onSubmit={submit}>
          <fieldset disabled={busy} className="grid gap-5">
            <label>Title<input name="title" required maxLength={200} placeholder="Document title" /></label>
            <label hidden={pdf}>English text<textarea disabled={pdf} name="text" required maxLength={200000} rows={6} placeholder="Paste your reading material here…" /></label>
            <label hidden={!pdf}>Text PDF<input disabled={!pdf} name="file" type="file" required accept=".pdf,application/pdf" />
              <small>Up to 8 MiB and 150 pages. For scans, paste the text instead.</small>
            </label>
            {error && <p role="alert">{error}</p>}
            <button className="primary">{busy ? <><Spinner /> Importing…</> : "Import and read"} {!busy && <ArrowRight />}</button>
          </fieldset>
        </form>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}

function DocumentView({ book, language, close }: { book: Book; language: Language; close: () => void }) {
  const [sections, setSections] = useState<Section[]>([]);
  const [passage, setPassage] = useState<Passage>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let active = true;
    async function open() {
      const items = await listAll<Section>("/documents/" + book.id + "/sections");
      if (!items.length) throw new Error("No sections were found.");
      const start = items.find(s => s.id === book.resume_section_id) ?? items[0];
      const content = await api<Passage>("/sections/" + start.id);
      if (active) { setSections(items); setPassage(content); }
    }
    open().catch(e => { if (active) setError(message(e)); });
    return () => { active = false; };
  }, [book, attempt]);
  useEffect(() => { window.scrollTo(0, 0); }, [passage]);

  const index = sections.findIndex(s => s.id === passage?.id);
  async function move(forward: boolean) {
    if (!passage) return;
    setBusy(true);
    setError("");
    try {
      const target = sections[index + (forward ? 1 : -1)];
      const next = target && await api<Passage>("/sections/" + target.id);
      if (forward) await api("/sections/" + passage.id + "/progress", "PUT", {
        revision: passage.revision, offset: Array.from(passage.text).length, completed: true,
      });
      if (!next) return close();
      await api("/sections/" + next.id + "/progress", "PUT", {
        revision: next.revision, offset: next.resume_offset, completed: Boolean(next.completed_at),
      });
      setPassage(next);
    } catch (err) { setError(message(err)); }
    finally { setBusy(false); }
  }
  return <article>
    {busy && <p role="status"><Spinner /> Saving reading progress…</p>}
    <button disabled={busy} onClick={close}><ArrowLeft /> My library</button>
    <h1 dir="auto">{book.title}</h1>
    {passage ? <>
      <small>Section {index + 1} of {sections.length}</small>
      <Reader key={passage.id + ":" + passage.revision} passage={passage} language={language} />
      <div className="flex justify-between gap-2">
        <button disabled={busy || !index} onClick={() => move(false)}><ArrowLeft /> Previous</button>
        <button disabled={busy} className="primary" onClick={() => move(true)}>
          {index + 1 === sections.length ? "Finish" : "Next section"} <ArrowRight />
        </button>
      </div>
    </> : !error && <p role="status"><Spinner /> Opening document…</p>}
    {error && <div role="alert">{error}<button onClick={() => { setError(""); retry(attempt + 1); }}>Reload</button></div>}
  </article>;
}

export default function Library({ language }: { language: Language }) {
  const [books, setBooks] = useState<Book[]>();
  const [current, setCurrent] = useState<Book>();
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [attempt, retry] = useState(0);
  useEffect(() => {
    if (current) return;
    let active = true;
    setError("");
    setBooks(undefined);
    listAll<Book>("/documents").then(items => {
      if (active) setBooks(items.sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at)));
    }).catch(e => { if (active) setError(message(e)); });
    return () => { active = false; };
  }, [current, attempt]);
  if (current) return <DocumentView book={current} language={language} close={() => setCurrent(undefined)} />;
  const matches = books?.filter(b => b.title.toLowerCase().includes(query.trim().toLowerCase()));
  return <>
    <div className="flex flex-wrap items-center justify-between gap-5 mb-8">
      <h1>My library</h1>
      <ImportDialog onImport={book => { setQuery(""); setCurrent(book); }} />
    </div>
    {error ? <div role="alert">{error}<button onClick={() => retry(attempt + 1)}>Retry</button></div>
      : !books ? <p role="status"><Spinner /> Loading library…</p>
      : !books.length ? <div className="empty panel">
          <BookOpen /><h2>What would you like to read?</h2>
          <p>Use Add document to upload a PDF or paste some text.</p>
        </div>
      : <>
        <label className="search"><Search /><Input type="search" aria-label="Search library" placeholder="Search by title"
          value={query} onChange={e => setQuery(e.target.value)} /></label>
        {!matches?.length && <p>No documents match your search.</p>}
        {matches?.map(book => <div key={book.id} className="flex items-center gap-2">
          <button className="book min-w-0 flex-1" onClick={() => setCurrent(book)}>
          <span className="cover"><BookOpen /></span>
          <span className="flex-1 min-w-0"><strong dir="auto">{book.title}</strong>
            <small>{book.source_type === "pdf" ? "PDF" : "Text"} · {new Date(book.created_at).toLocaleDateString("en-IN", { dateStyle: "medium" })}</small>
          </span>
          <span className="hidden sm:inline">{book.resume_section_id ? "Resume" : "Read"}</span><ChevronRight />
          </button>
          <DeleteDocument book={book} onDeleted={() => setBooks(items => items?.filter(item => item.id !== book.id))} />
        </div>)}
      </>}
  </>;
}
