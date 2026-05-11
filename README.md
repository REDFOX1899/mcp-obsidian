# mcp-obsidian — AI Project Memory for Claude

> Connect Claude Desktop to your Obsidian vault. Chat with your notes, and never lose project context across AI sessions again.

[![MCP Server](https://glama.ai/mcp/servers/3wko1bhuek/badge)](https://glama.ai/mcp/servers/3wko1bhuek)

---

## The Problem

AI assistants like Claude are stateless — every new conversation starts from zero. When you're building a project over days or weeks, you waste the first 10 minutes of every session re-explaining what you built, what decisions you made, and what's left to do.

Obsidian is where developers already keep their notes. This MCP server bridges the two: Claude can read and write your vault directly, and a set of **Project Memory tools** give Claude a structured way to save and reload full project context across sessions.

---

## The Solution

`mcp-obsidian` is a [Model Context Protocol](https://modelcontextprotocol.io) server that exposes your Obsidian vault as tools Claude Desktop can call. On top of standard vault operations (read, write, search), this fork adds a **Project Memory layer** — five tools designed around the multi-day AI development workflow:

- **Start a project** → scaffold a structured folder with goal, tech stack, and task list
- **End each session** → Claude saves a concise log of what happened and what's next
- **Start a new conversation** → load the full project context in one call
- **Finish a component** → mark the task done in the checklist
- **See all projects** → get a dashboard of progress across every project

---

## Architecture

```mermaid
graph LR
    A[Claude Desktop] -- MCP Protocol\nstdio --> B[mcp-obsidian\nserver]
    B -- HTTPS REST --> C[Obsidian\nLocal REST API\nplugin]
    C -- File I/O --> D[(Obsidian\nVault)]

    style A fill:#4A90D9,color:#fff
    style B fill:#7B68EE,color:#fff
    style C fill:#50C878,color:#fff
    style D fill:#F4A460,color:#fff
```

The server runs as a local process launched by Claude Desktop via the MCP stdio transport. Every tool call goes: Claude → MCP server → Obsidian REST API (localhost:27124) → your vault files on disk.

---

## Multi-Session Project Workflow

```mermaid
sequenceDiagram
    participant U as You
    participant C as Claude Desktop
    participant M as mcp-obsidian
    participant O as Obsidian Vault

    Note over U,O: Day 1 — Starting a project
    U->>C: "Create a project: TaskApp"
    C->>M: obsidian_create_project(...)
    M->>O: Write Projects/TaskApp/README.md
    M->>O: Write Projects/TaskApp/TASKS.md
    M->>O: Create Projects/TaskApp/sessions/

    Note over U,O: End of session
    U->>C: "Save this session"
    C->>M: obsidian_save_session(...)
    M->>O: Append to sessions/2025-01-15.md

    Note over U,O: Day 2 — New conversation
    U->>C: "Load context for TaskApp"
    C->>M: obsidian_get_project_context(...)
    M->>O: Read README + TASKS + last 3 sessions
    M-->>C: Full project state in one block
    C-->>U: "Here's where we left off..."

    Note over U,O: Completing work
    U->>C: "Auth is done, mark it off"
    C->>M: obsidian_update_task(...)
    M->>O: Toggle - [ ] → - [x] in TASKS.md
```

---

## Vault Structure (Project Memory)

When you create a project, the server scaffolds this structure in your vault:

```
Projects/
└── YourProjectName/
    ├── README.md          ← goal, tech stack, key decisions
    ├── TASKS.md           ← markdown checklist of components to build
    └── sessions/
        ├── 2025-01-15.md  ← session log (auto-created each session)
        ├── 2025-01-16.md
        └── ...
```

### README.md (auto-generated)
```markdown
---
project: YourProjectName
created: 2025-01-15
status: active
---

# YourProjectName

## Goal
Build a task manager with user auth and REST API

## Tech Stack
Python, FastAPI, SQLite, React

## Key Decisions
_Decisions will be recorded here as the project evolves._
```

### TASKS.md (auto-generated)
```markdown
# Tasks: YourProjectName

- [ ] Set up FastAPI project structure
- [ ] Implement user auth with JWT
- [ ] Build task CRUD endpoints
- [x] Create React frontend scaffold   ← marked done via obsidian_update_task
- [ ] Deploy to Railway
```

### Session log (auto-generated per session)
```markdown
## Session — 2025-01-16 14:30

### Accomplished
Got JWT auth working end-to-end. /register and /login endpoints live.

### Decisions Made
Using RS256 signing instead of HS256 for better key rotation.

### Problems Solved
Token expiry was not being validated — fixed by adding exp claim check in middleware.

### Next Steps
Build the task CRUD endpoints. Start with GET /tasks.
```

---

## Tools Reference

### Core Vault Tools

| Tool | Description |
|------|-------------|
| `obsidian_list_files_in_vault` | List all files and directories in the vault root |
| `obsidian_list_files_in_dir` | List files in a specific directory |
| `obsidian_get_file_contents` | Read a single file |
| `obsidian_batch_get_file_contents` | Read multiple files at once, concatenated |
| `obsidian_put_content` | Create or fully overwrite a file |
| `obsidian_append_content` | Append content to a new or existing file |
| `obsidian_patch_content` | Insert content relative to a heading, block reference, or frontmatter field |
| `obsidian_delete_file` | Delete a file or directory (requires `confirm: true`) |
| `obsidian_simple_search` | Full-text search across all vault files |
| `obsidian_complex_search` | JsonLogic search — filter by path pattern, tags, content regex |
| `obsidian_get_periodic_note` | Get the current daily/weekly/monthly/quarterly/yearly note |
| `obsidian_get_recent_periodic_notes` | Get the most recent N periodic notes |
| `obsidian_get_recent_changes` | List recently modified files, filterable by days |

### Project Memory Tools

| Tool | When to Use |
|------|-------------|
| `obsidian_create_project` | Once, at the start of a new multi-day project |
| `obsidian_save_session` | At the end of every session |
| `obsidian_get_project_context` | First thing in every new conversation |
| `obsidian_update_task` | When a component or feature is finished |
| `obsidian_list_projects` | To see all projects and their progress at a glance |

#### `obsidian_create_project`

Creates the full project scaffold in `Projects/<name>/`.

```
project_name  (required)  Name used as the folder
goal          (required)  The problem being solved
tech_stack    (optional)  Tools and frameworks
initial_tasks (optional)  Array of task strings for TASKS.md
```

#### `obsidian_save_session`

Appends a dated entry to `Projects/<name>/sessions/YYYY-MM-DD.md`. Multiple calls on the same day accumulate in the same file.

```
project_name    (required)  Project to log against
accomplished    (required)  What was built or explored
next_steps      (required)  What to work on next session
decisions       (optional)  Key technical or design decisions
problems_solved (optional)  Bugs or blockers resolved
```

#### `obsidian_get_project_context`

Reads README + TASKS + last N session logs and returns them as a single assembled block — everything Claude needs to resume work in a new conversation.

```
project_name  (required)  Project to load
num_sessions  (optional)  How many recent session logs to include (default: 3)
```

#### `obsidian_update_task`

Finds a task in `TASKS.md` by partial text match (case-insensitive) and toggles its checkbox.

```
project_name  (required)  Project containing TASKS.md
task_text     (required)  Partial text of the task to find
completed     (optional)  true = mark done, false = mark undone (default: true)
```

#### `obsidian_list_projects`

Scans `Projects/` and returns each project with its task completion ratio and last session date.

```
(no arguments)
```

Example output:
```
# Projects

- **TaskApp** — 3/7 tasks done | last session: 2025-01-16
- **BlogEngine** — 7/7 tasks done | last session: 2025-01-10
- **CLITool** — 0/4 tasks done | no sessions yet
```

---

## How the Context Load Works

```mermaid
flowchart TD
    A[obsidian_get_project_context] --> B[Read README.md\ngoal + stack + decisions]
    A --> C[Read TASKS.md\nfull checklist]
    A --> D[List sessions/ folder\nsorted by date]
    D --> E[Read last N\nsession files]
    B --> F[Assemble single\ncontext block]
    C --> F
    E --> F
    F --> G[Return to Claude\nwith task count\ne.g. 3/7 done]
```

All reads happen in parallel against the Obsidian REST API. The assembled output includes the task completion count `(done/total)` so Claude immediately knows project progress without reading the raw checklist.

---

## Example Prompts

### Starting a project
> "Create a new project called BlogEngine. The goal is to build a markdown-based blog with an RSS feed. Stack is Go and a SQLite. Initial tasks: set up Go module, implement markdown parser, build HTTP server, add RSS endpoint, write tests, deploy."

### Ending a session
> "Save this session. We got the markdown parser working — it handles frontmatter and code blocks. Decided to use goldmark library instead of rolling our own. Next: build the HTTP server and routing layer."

### Starting a new conversation
> "Load context for BlogEngine"

Claude will call `obsidian_get_project_context` and immediately respond with a summary of where things stand — no re-explaining needed.

### Marking progress
> "The HTTP server is done, mark it off"

Claude calls `obsidian_update_task` with `task_text: "HTTP server"` and `completed: true`.

---

## Configuration

### Prerequisites

1. [Obsidian](https://obsidian.md) with the [Local REST API](https://github.com/coddingtonbear/obsidian-local-rest-api) community plugin installed and enabled
2. Copy the API key from the plugin settings (Obsidian → Settings → Local REST API)

### Claude Desktop Config

**MacOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`  
**Windows:** `%APPDATA%/Claude/claude_desktop_config.json`

<details>
<summary>Using uvx (published package — recommended)</summary>

```json
{
  "mcpServers": {
    "mcp-obsidian": {
      "command": "uvx",
      "args": ["mcp-obsidian"],
      "env": {
        "OBSIDIAN_API_KEY": "<your_api_key_here>"
      }
    }
  }
}
```
</details>

<details>
<summary>Using local source (for development)</summary>

```json
{
  "mcpServers": {
    "mcp-obsidian": {
      "command": "uv",
      "args": [
        "--directory",
        "/path/to/mcp-obsidian",
        "run",
        "mcp-obsidian"
      ],
      "env": {
        "OBSIDIAN_API_KEY": "<your_api_key_here>"
      }
    }
  }
}
```
</details>

### Optional Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OBSIDIAN_API_KEY` | — | **Required.** From Obsidian → Settings → Local REST API |
| `OBSIDIAN_HOST` | `127.0.0.1` | Hostname of the Obsidian REST API |
| `OBSIDIAN_PORT` | `27124` | Port of the Obsidian REST API |
| `OBSIDIAN_PROTOCOL` | `https` | `http` or `https` |

---

## Development

```bash
# Clone
git clone https://github.com/REDFOX1899/mcp-obsidian
cd mcp-obsidian

# Install dependencies
uv sync

# Run with MCP Inspector (browser-based tool debugger)
npx @modelcontextprotocol/inspector uv --directory . run mcp-obsidian

# Watch server logs when running via Claude Desktop
tail -f ~/Library/Logs/Claude/mcp-server-mcp-obsidian.log
```

---

## Credits

Based on [mcp-obsidian](https://github.com/MarkusPfundstein/mcp-obsidian) by [@MarkusPfundstein](https://github.com/MarkusPfundstein).

This fork adds the **Project Memory** layer (5 tools) on top of the original vault tools, designed for multi-day AI-assisted development workflows.
