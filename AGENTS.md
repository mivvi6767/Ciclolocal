# AGENTS.md — mandatory repository instructions

Applies to every human or AI coding agent working in this repository, including Codex and future agents. The goal is safe, reproducible, transferable development. Keep persistent context in Git-tracked documentation, not only in chat or agent memory.

## 1. Before any work

1. Read this file, `spec.md`, `docs/WORK_LOG.md`, and `docs/SPEC_DEVIATIONS.md`. Read README and relevant code/tests for the assigned task. Inspect existing files before editing; do not assume a prior agent completed an item.
2. Run `git status --short --branch` and inspect recent commits when Git exists. If no repo exists, initialize Git in the project root (`git init -b main`) as directed in the spec. Never reset, clean, force-push, overwrite uncommitted changes, or invent credentials or author identity. Never create a nested repo or push without authorization.
3. Append a work-log entry with date/time (ISO 8601), agent/session label, task, starting branch/commit if available, what you plan to do, how you plan to do it, expected tests and likely files. Mark it IN PROGRESS. Record blockers honestly. Do this before editing implementation files.

## 2. While implementing

- Follow the latest explicit user instructions and the current specification. Do not silently change scope, architecture, requirements, safety boundaries or deployment approach. If requirements conflict, record the conflict and resolve it with the user for consequential changes; use a reversible safe implementation for minor blockers.
- Update the work log at meaningful milestones, especially before switching tasks, changing approach, pausing, or handing off. Explain WHAT changed, HOW it works, WHY the approach was chosen, and where to find the relevant code. Keep entries concise but sufficient for a new agent to reproduce the work. Record exact commands for setup, migrations, tests and deployment when relevant, with actual outcomes. Do not log secrets, raw private inputs or excessive command output.
- Keep implementation modular. FastAPI owns business logic, validation, authorization, persistence and AI orchestration. Use application-owned schemas and provider adapter, not vendor-specific AI interfaces throughout the code. Preserve deterministic no-key operation.
- Treat initial UI as replaceable. Separate feature controllers, API client, domain types, design tokens and presentational components. No network/DB/AI logic inside visual primitives. Preserve accessibility and loading/error/unknown states. Update UI guide when architecture changes.
- Use only fictional demo records in demo scope. Live scope accepts only approved, attributable evidence under [the live catalogue specification](docs/LIVE_CATALOGUE_SPEC.md). Do not fabricate inventory, supplier safety, medical claims, test results or deployment status. Unknown is not zero. Never expose individual consumer demand data to businesses. Do not log keys or private health information.
- Use small, focused changes. Avoid unrelated refactors. Keep README, API docs, data dictionary, env examples and tests aligned. Prefer simple approaches and explain tradeoffs.

## 3. Specification deviations — mandatory separate log

Every deviation, including temporary workarounds, skipped requirements, changed technologies, altered endpoints/data contracts, changed acceptance criteria, and meaningful design/architecture decisions contrary to the spec, MUST be recorded in `docs/SPEC_DEVIATIONS.md` as soon as identified (before implementation where possible). This is distinct from the routine work log.

Each deviation entry must include a unique ID, timestamp, agent, affected spec section/requirement, expected behavior, actual/proposed behavior, reason, alternatives considered, impact/risk, approval status, mitigation, verification/rollback plan, affected files and associated commit if available. Link the ID from the work log. Keep status updated (PROPOSED, TEMPORARY, APPROVED, REJECTED, RESOLVED). Explicit user approval is required for material scope changes, weakening safety/privacy, or costly/irreversible actions. Never weaken safety to finish the demo. A minor reversible workaround may be logged and implemented with rationale; it is not automatically approved. Do not retroactively rewrite the spec to hide a deviation. Only revise the baseline with explicit user instruction or approval and record that revision.

If there are no deviations, state `None` in the work-log entry. Never fabricate a deviation or approval.

## 4. Before stopping or handing off (including interrupted/incomplete tasks)

- Update the active work-log entry with actual implementation, affected files, decisions and deviation IDs, commands run and results, untested areas, exact known blockers, current status (DONE, PARTIAL, BLOCKED), next steps in execution order, and how another agent can resume. Preserve history; append corrections rather than erasing previous entries. Do not mark unfinished work DONE.
- Run relevant tests, lint/type checks and builds where feasible. Record observed results in the work log and `docs/TEST_RESULTS.md` when applicable. Do not claim tests passed if they were not run. Include exact reproducible commands and failure messages (redacted if sensitive).
- Inspect `git diff`, `git status`, staged contents and secrets. Make a focused local commit when appropriate and Git identity is available. Include docs in the commit. Record commit reference in a subsequent log entry or handoff message if available; do not claim a self-referential commit hash. Preserve unrelated user changes. If unable to commit, explain why and list remaining changes.
- Leave README with precise run/deploy instructions. For unfinished deployment, record missing credentials/access and the exact remaining steps. Verify public URLs and fresh-phone persistence before calling the app deployed.
- Final response to the user: summarize delivered changes, validation actually performed, deviations, blockers and next action. The repository documentation must be sufficient for an agent that has never seen this conversation.

## 5. Definition of done

A task is done only when its acceptance criteria are satisfied or explicitly marked incomplete; tests and limitations are accurately recorded; documentation is updated; relevant deviation entries exist; and the next agent can resume using repository files alone. An agent should be able to understand the architecture, current implementation, design replacement boundaries, how to run it, and why decisions were made without reading prior chats.
