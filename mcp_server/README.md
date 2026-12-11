# Garm MCP server

The universal adapter: exposes the Garm loop — recall, init, autopsy,
validate, confirm, list, premise add/kill/reopen/list — as MCP tools (10 total),
so **any** MCP-capable agent (Claude Desktop, Cursor, Windsurf, Codex CLI,
…) can use a dossier bank directly. No Claude Code hook required.

This is the one non-stdlib part of Garm: it needs the official MCP
Python SDK. The core stays stdlib-only.

## Install + connect (one command)

```bash
pip install "garm-memory[mcp] @ git+https://github.com/ArchonLancelot/Garm"
garm connect claude-code    # or claude-desktop, cursor, codex
```

`garm connect` merges the server entry into the tool's config (backed
up first; `--dry-run` previews, `--force` replaces a different existing
entry) and points it at `~/.garm/dossiers` unless `--dir` says
otherwise. Restart the tool and the `garm_*` tools are live.

## Manual route (from a clone)

```bash
pip install mcp          # or: pip install -r mcp_server/requirements.txt
python -m mcp_server --dir /path/to/dossiers   # from the repo root
```

The server itself lives in the package as `garm.mcp_server` (entry
point `garm-mcp`); the repo-root `mcp_server/` package is a
compatibility shim so the clone route above keeps working.

Bank resolution per call: explicit `dir` argument → `GARM_DIR` env var →
`--dir` flag → `./dossiers`.

## Manual config blocks

**Claude Desktop** — `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "garm": {
      "command": "python3",
      "args": ["-m", "mcp_server", "--dir", "/path/to/dossiers"],
      "cwd": "/path/to/Garm"
    }
  }
}
```

**Cursor** — `~/.cursor/mcp.json` takes the same `mcpServers` block.

**Codex CLI** — `~/.codex/config.toml` (stdio servers; needs the repo root
on `PYTHONPATH` so both packages import):

```toml
[mcp_servers.garm]
command = "python3"
args = ["-m", "mcp_server", "--dir", "/path/to/dossiers"]

[mcp_servers.garm.env]
PYTHONPATH = "/path/to/Garm"
```

## Tools

| Tool | What it does |
|---|---|
| `garm_recall(task, top=3, failure_class?, include_dead=false, dir?)` | Rank dossiers for a task description. Lexical scoring: signature matches ×2, task matches ×1, confirmed dossiers +up to 5. v0.2.6 hybrid: math symbols canonicalized to words, query terms expand through a curated synonym map — paraphrases match, still no embeddings. Dead routes (premise killed) excluded unless `include_dead` is true — then marked `premise_dead`. |
| `garm_init(task, agent, failure_class, outcome="failed", dir?)` | Scaffold a dossier, returns its path. Fill the sections, then validate. |
| `garm_autopsy(task, agent, failure_class, outcome="failed", answers?, dir?)` | Assisted drafting: turn interview answers into a dossier draft. `answers` maps answer keys to text (lists allowed for `what_was_tried`/`premises`; `claims` takes claim dicts or strict-format strings, `trigger` a when/then dict or lines). Unanswered sections stay as guidance; partial drafts are written but reported invalid with the missing sections named. Nothing is invented. |
| `garm_validate(path)` | Validate a dossier. Rejects missing sections and untouched placeholder text. |
| `garm_confirm(id, insight=false, note?, dir?)` | Bump confirmed_fixes (or confirmed_insights) and rebuild the index. Optional one-line note (max 140 chars) stored on the dossier so the track record is auditable. |
| `garm_list(dir?)` | List all valid dossiers: id, task, class, confirms, origin, outcome. |
| `garm_premise_add(statement, depends_on?, dir?)` | Register a load-bearing premise; returns its id. |
| `garm_premise_kill(id, by, dir?)` | Close the big route: the premise and everything under it dies transitively; index rebuilt. |
| `garm_premise_reopen(id, by, dir?)` | Reopen a killed premise: it and its inherited kills come back; independently killed premises stay dead; index rebuilt. |
| `garm_premise_list(dir?)` | List premises: id, statement, deps, status, killer, reopened-by, dead flag. |

## Tests

```bash
python -m unittest discover -s mcp_server/tests -t .
```

Skipped automatically when the `mcp` package isn't installed.
