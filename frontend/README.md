# ArthAI web client

Use Node.js 22 and the [configured backend](../BACKEND_TESTING.md). From the repository root, start FastAPI in one PowerShell terminal.

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

In `frontend/.env.local`, set `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` to the public values for the same project as FastAPI. Never copy a secret key, service role key, user token or Sarvam key into this file. The Next.js rewrite forwards `/api/v1` to `http://127.0.0.1:8000`. To change the destination, set `NEXT_PUBLIC_API_BASE_URL` to the backend origin without a path before building.

In a second terminal, run the following from the repository root.

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open [localhost:3000](http://localhost:3000). Google login requires the Google provider in Supabase and the app's origin as an allowed redirect URL. Development mode also offers email sign-in for existing test accounts. Production builds show Google sign-in only.

## F01 smoke test

1. Choose Continue with Google and complete consent. Confirm you return to the application. A new reader should see preferences and a returning reader should see the library.
2. Select a language and reading level. Try Urdu to check the native label. Save, refresh and open preferences again to confirm persistence.
3. Use Add document to paste a titled English passage. Check the text in the opened section and return to My library.
4. Import a selectable-text PDF of up to 8 MiB and 150 pages. Try a multi-section PDF, advance a section, reload and reopen it by title. The section should match. F01 saves section transitions. In-section position tracking is outside this check.
5. Check a rejected import, correct the input and retry. Sign out and confirm another reader cannot see your imports.

Run `npm.cmd run typecheck` and `npm.cmd run build` from this directory before review. See the [API handoff](../FRONTEND_API.md) for request and error formats.
