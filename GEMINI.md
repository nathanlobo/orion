## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Agent Instructions:
- **Graphify Availability**: If `graphify` is not available or not installed in the active environment, install it immediately via `pip install graphifyy` or `uv tool install graphifyy`.
- **Query First**: When `graphify-out/graph.json` exists, run `graphify query "<question>"` before your first grep, search, or source-file read for a codebase question. Put this rule in every subagent prompt that explores code. Read raw files only for lines the graph or an earlier read already located.
- **Relationships & Concepts**: Use `graphify path "<A>" "<B>"` for tracing relationships and `graphify explain "<concept>"` for focused concepts.
- **Wiki & Navigation**: If `graphify-out/wiki/index.md` exists, use it for broad navigation instead of raw source browsing. Read `graphify-out/GRAPH_REPORT.md` only for broad architecture review or when query/path/explain do not surface enough context.
- **Regular Updates**: After modifying code, run `graphify update .` regularly to keep the knowledge graph current (AST-only, no API cost).
- **Ignore File**: Adhere to `.graphifyignore` to keep build artifacts, caches, large binary model files, and meshes out of the index.
- **PRs and Rebuilds**: A committed `graphify-out/graph.json` is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.

## Project AI tools and skills

Use the tools and skills below when they are relevant and available in the
active assistant environment:

- **Engram** for durable Orion project context and significant verified updates.
- **Graphify** for codebase questions and graph refreshes; follow the query-first
  guidance above.
- **Context7** for current library, framework, SDK, API, CLI, or cloud-service
  documentation.
- **Serena** for semantic code navigation, symbol relationships, and diagnostics.
- Skills: `writing-plans` for multi-step changes, `executing-plans` to carry out
  an approved plan, `test-driven-development` for behavior changes and bug
  fixes, `systematic-debugging` for failures, `verification-before-completion`
  before reporting results, `using-git-worktrees` when work needs isolation,
  and `ponytail` for minimal, scope-conscious implementation.

Check availability first and invoke available tools/skills directly without
asking the user to install them. If something relevant is missing, try the
platform-supported, non-interactive setup route when permitted. Ask the user
to install or enable it manually only when setup requires their approval,
credentials, elevated privileges, or another action the assistant cannot
perform. Do not install unrelated tools or block work on irrelevant tools;
explain any unavailable tool that materially limits the task.

## Engram persistent memory

- Use the `orion` Engram project for project-specific memory.
- At the start of substantial work, load relevant context with Engram before relying on recall.
- Search for an existing bounded topic before saving new project knowledge.
- Update an existing observation instead of duplicating an evolving decision, bug fix, architecture choice, or configuration.
- Save verified discoveries, durable constraints, important tradeoffs, and resumption-relevant pending work.
- Do not save secrets, private data, speculation, raw dumps, or routine progress.
- At explicit handoff or significant session closure, save a structured session summary containing Goal, Instructions, Discoveries, Accomplished, Next Steps, and Relevant Files.
