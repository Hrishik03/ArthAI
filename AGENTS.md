# Working on ArthAI

ArthAI helps readers understand English material and gradually use less translation. Read [README.md](README.md) for orientation, [PROJECT_SPEC.md](PROJECT_SPEC.md) for product rules and proposed contracts, [TASKS.md](TASKS.md) for assignments, and the latest [PROGRESS.md](PROGRESS.md) handover.

## Start a session

1. Inspect the branch, `git status --short --branch`, recent history, relevant code and untracked files. Reconcile the handover with the working tree.
2. Confirm the assigned task ID, owner, dependencies and acceptance criteria. Leave unassigned tasks for the two developers to allocate. Work on an agreed feature branch and integrate by pull request.
3. Inspect each file before editing. Preserve other contributors' work. Coordinate overlapping edits, schema or architecture changes and agree on request, response and error examples before parallel client/server work.
4. Deliver the backend before building the UI. Check TASKS.md and PROGRESS.md for approved work and deferred decisions.

## Implementation conventions

- Keep a single modular FastAPI backend. Use snake_case for Python and JSON fields, typed Pydantic boundary models, PascalCase for React components and camelCase for TypeScript locals. Follow established repository patterns as they emerge.
- Keep routes thin. Put provider calls behind backend services and learning rules in deterministic, independently testable functions. Validate AI results before updating learning state.
- Consult official Sarvam references in the spec before wiring a provider. Keep credentials server-side, scope access to the authenticated reader and avoid logging document or answer text.
- Stay inside the MVP exclusions in the spec. Coordinate changes to API contracts before changing either consumer or provider.

## Finish a session

- Check the task's acceptance criteria through its normal entry points. Record exact checks, results, failure cases and any live vs simulated provider coverage. Label unchecked behavior explicitly.
- Update the task row and append a dated handover using the progress template. Include files, blockers and the next task ID. Inspect the final diff and untracked files.
- Preserve the reviewer-facing README.md template. For routine implementation updates, edit only the “What works today” section, including its feature table and verification evidence. Change other README sections only when explicitly requested. Report the integrated Sarvam product count and per-feature language counts in the handover. Distinguish provider coverage from live verification. Put setup and endpoint walkthroughs in BACKEND_TESTING.md.
- Commit, push and merge only with explicit approval for the corresponding action. Leave unrelated changes with their author.
