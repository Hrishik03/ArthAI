"use client";

import { Spinner } from "@/components/ui/spinner";
import Image from "next/image";
import { useEffect, useState, type FormEvent } from "react";
import { BookOpen, Languages, LogOut, Mail, ArrowRight } from "lucide-react";
import { api, ApiError, auth, message, type Language, type Profile } from "./api";
import Library from "./library";
import LearningProgress from "./learning-progress";

function Brand() {
  return <div className="brand"><BookOpen strokeWidth={2.2} />ArthAI</div>;
}

function SignIn() {
  const [email, setEmail] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!auth) return;
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const result = email
        ? await auth.signInWithPassword({
            email: String(form.get("email")).trim(), password: String(form.get("password")),
          })
        : await auth.signInWithOAuth({ provider: "google", options: { redirectTo: location.origin } });
      if (result.error) throw result.error;
    } catch (err) {
      setError(message(err));
      setBusy(false);
    }
  }

  return <main className="welcome">
    <div className="intro">
      <Brand />
      <div className="copy">
        <h1>Read in English.<br />Think in <em>your<br />own language.</em></h1>
        <p>Build vocabulary as you read and check your understanding in any of 23 languages.</p>
        <form onSubmit={login} className="login">
          {email && <>
            <label>Email<input name="email" autoComplete="email" type="email" required /></label>
            <label>Password<input name="password" autoComplete="current-password" type="password" required /></label>
          </>}
          <button disabled={busy || !auth} className="primary">
            {busy ? <><Spinner /> Signing in…</> : email ? <>Sign in <ArrowRight /></> :
              <><span className="google" aria-hidden="true">G</span> Continue with Google</>}
          </button>
          {process.env.NODE_ENV === "development" && <button type="button" className="secondary" disabled={busy || !auth}
            onClick={() => { setEmail(!email); setError(""); }}>
            {email ? "Back to Google sign-in" : <><Mail /> Sign in with email</>}
          </button>}
          {!auth && <p role="alert">Set the public Supabase URL and publishable key in frontend/.env.local.</p>}
          {error && <p role="alert">{error}</p>}
        </form>
      </div>
    </div>
    <div className="art"><Image src="/reader.png" alt="" fill priority sizes="(max-width: 760px) 100vw, 50vw" /></div>
  </main>;
}

function Preferences({ languages, profile, onSave, onCancel }: {
  languages: Language[]; profile: Profile | null; onSave: (value: Profile) => void; onCancel: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true);
    try {
      onSave(await api<Profile>("/profile", "PUT", {
        language: data.get("language"), proficiency: data.get("proficiency"),
        override_mode: profile?.override_mode ?? null,
      }));
    } catch (err) { setError(message(err)); setBusy(false); }
  }
  return <form className="preferences panel" onSubmit={save}>
    <h1>{profile ? "Reading preferences" : "Make ArthAI yours"}</h1>
    <p>You can change these preferences at any time.</p>
    <label>Language for reading help
      <select name="language" required defaultValue={profile?.language ?? ""}>
        <option value="" disabled>Choose your language</option>
        {languages.map(l => <option key={l.code} value={l.code}>
          {l.english_name} · {l.direction === "rtl" ? "\u2067" : "\u2066"}{l.native_name}{"\u2069"}
        </option>)}
      </select>
    </label>
    <fieldset>
      <legend>How comfortable are you reading English?</legend>
      {["Beginner", "Intermediate", "Advanced"].map((level, i) =>
        <label className="choice" key={level}>
          <input type="radio" name="proficiency" value={level.toLowerCase()} required
            defaultChecked={profile?.proficiency === level.toLowerCase()} />
          <span>{level}<small>{["I often need help with words and sentences.", "I need help with unfamiliar phrases.", "I read most texts on my own."][i]}</small></span>
        </label>)}
    </fieldset>
    {error && <p role="alert">{error}</p>}
    <button disabled={busy} className="primary">{busy ? <><Spinner /> Saving…</> : profile ? "Save changes" : "Go to library"} {!busy && <ArrowRight />}</button>
    {profile && <button type="button" disabled={busy} onClick={onCancel}>Cancel</button>}
  </form>;
}

function Workspace() {
  const [view, setView] = useState<"library" | "progress">("library");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [languages, setLanguages] = useState<Language[]>([]);
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState("");
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let active = true;
    Promise.all([
      api<Language[]>("/languages"),
      api<Profile>("/profile").catch(e => {
        if (e instanceof ApiError && e.status === 404) return null;
        throw e;
      }),
    ]).then(([options, current]) => {
      if (active) { setLanguages(options); setProfile(current); }
    }).catch(e => { if (active) setError(message(e)); });
    return () => { active = false; };
  }, [attempt]);

  return <>
    <header><Brand />
      {profile && !editing && <button onClick={() => setEditing(true)} aria-label="Reading preferences">
        <Languages /> {languages.find(l => l.code === profile.language)?.english_name}
      </button>}
      <button aria-label="Sign out" onClick={async () => {
        const result = await auth?.signOut({ scope: "local" });
        if (result?.error) setError(result.error.message);
      }}><LogOut /><span className="hidden sm:inline">Sign out</span></button>
    </header>
    <main className="workspace">
      {error ? <div role="alert">{error}<button onClick={() => { setError(""); retry(attempt + 1); }}>Retry</button></div>
        : !languages.length ? <p role="status"><Spinner /> Loading preferences…</p>
        : !profile || editing ? <Preferences profile={profile} languages={languages}
            onSave={value => { setProfile(value); setEditing(false); }} onCancel={() => setEditing(false)} />
        : <>
            <nav aria-label="Workspace" className="mb-8 flex gap-2 border-b border-[var(--line)] pb-3">
              <button aria-pressed={view === "library"} onClick={() => setView("library")}>Library</button>
              <button aria-pressed={view === "progress"} onClick={() => setView("progress")}>Progress &amp; reviews</button>
            </nav>
            {view === "progress" ? <LearningProgress /> : <Library language={languages.find(l => l.code === profile.language)!} />}
          </>}
    </main>
  </>;
}

export default function Home() {
  const [user, setUser] = useState<string | null>();
  useEffect(() => {
    if (!auth) { setUser(null); return; }
    const { data } = auth.onAuthStateChange((_, session) => setUser(session?.user.id ?? null));
    return () => data.subscription.unsubscribe();
  }, []);
  if (user === undefined) return <main className="grid min-h-screen place-items-center"><Brand /></main>;
  return user ? <Workspace key={user} /> : <SignIn />;
}
