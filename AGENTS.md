# Agent Memory Protocol

This repository uses Engram persistent memory.

- Work in the `orion` Engram project.
- Search relevant prior memories before implementation or debugging when prior context may materially affect the result.
- Update an existing memory when a fact evolves instead of creating a duplicate.
- Save only durable verified knowledge: architectural decisions, bug fixes, configuration changes, important discoveries, constraints, and pending work.
- Do not store secrets, private data, speculation, or routine progress.
- At a significant handoff or session closure, save a structured session summary.

## AI tools and skills

Prefer the following project tools when they are available and relevant:

- **Engram** for durable Orion project context and significant verified updates.
- **Graphify** for codebase questions and keeping the project graph current; follow the query-first guidance in `GEMINI.md`.
- **Context7** for current library, framework, SDK, API, CLI, or cloud-service documentation.
- **Serena** for semantic code navigation, symbol relationships, and diagnostics.

For applicable coding work, use these skills when available: `writing-plans`
for multi-step changes, `executing-plans` when carrying out an approved plan,
`test-driven-development` for behavior changes and bug fixes,
`systematic-debugging` for failures and unexpected behavior,
`verification-before-completion` before reporting results,
`using-git-worktrees` when work needs isolation, and `ponytail` for minimal,
scope-conscious implementation.

Check whether the relevant tool or skill is already available in the active
assistant environment and use it directly without asking the user to install
it. If it is missing, try the platform-supported, non-interactive setup route
when permitted. Ask the user to install or enable it manually only when setup
requires their approval, credentials, elevated privileges, or another action
the assistant cannot perform. Do not install unrelated tools or block a task
on tools that are not relevant to it; explain any unavailable tool that
materially limits the work.
