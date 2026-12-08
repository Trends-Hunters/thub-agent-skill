# THub agent skill

[Українська](README.md) · English

A skill that teaches Claude (and other coding agents) to work with the **THub** (Trends Hunters Hub) GraphQL API: tokens, schema discovery, consignment intake and signing links, items, parties, sales, payouts, cash and reports.

```
.claude-plugin/marketplace.json          marketplace "thub-agent-skill"
plugins/thub-api/
  .claude-plugin/plugin.json             plugin "thub-api"
  skills/thub-graphql/
    SKILL.md                             entry point the agent reads first
    references/*.md                      details per area (loaded on demand)
    scripts/thub_gql.py                  stdlib-only client: query, introspect, upload
    examples/*.graphql                   ready-to-run documents
```

## 1. Get an API token

1. Sign in to THub: https://thub.cloud.1608.dev
2. Open your profile → **API tokens** → **Issue token**, give it a label (for example "Claude — laptop").
3. Copy the `crm_at_…` token right away: it is shown once.
4. The page **API connection** (`/settings/api`) shows the endpoints of the server you are on.

Screenshots of each step are in the Ukrainian [README](README.md#1-отримайте-api-токен) (`docs/img/`).

The token acts **with your rights**, and every action is audited as an agent action under your name. Keep it like a password; revoke it on the same page if it may have leaked.

Set it in your shell (not in any file in a repository):

```bash
export THUB_API_URL=https://thub.cloud.1608.dev
export THUB_API_TOKEN=crm_at_...
```

Check:

```bash
python3 plugins/thub-api/skills/thub-graphql/scripts/thub_gql.py query '{ me { name role } }'
```

### Windows

Claude Code on Windows runs its commands in Git Bash, so the skill's examples work as written; two things differ:

- **Python**: install Python 3.8+ from python.org (tick "Add python.exe to PATH"). Call it as `python` or `py -3`; a bare `python3` is often the Microsoft Store stub that opens the Store instead of running.
- **Variables**: set them once for your Windows user, then restart Claude Code (and the terminal) so it sees them:

  ```powershell
  setx THUB_API_URL "https://thub.cloud.1608.dev"
  setx THUB_API_TOKEN "crm_at_..."
  ```

  Or put them in your user-level `%USERPROFILE%\.claude\settings.json` under `"env"` (never in a project's `.claude/settings.json`, which gets committed).

Check in PowerShell:

```powershell
python plugins\thub-api\skills\thub-graphql\scripts\thub_gql.py query "{ me { name role } }"
```

The script prints UTF-8 itself, so Cyrillic names come out right in any Windows console or pipe.

## 2. Install in Claude Code

From the Git URL of this repository:

```
/plugin marketplace add <git URL of this repository>
/plugin install thub-api@thub-agent-skill
```

Restart Claude Code if asked. The skill `thub-graphql` loads by itself when a task mentions THub, its API, items, sales, payouts and so on. Update later with `/plugin marketplace update thub-agent-skill`.

Without the marketplace: copy `plugins/thub-api/skills/thub-graphql` into `~/.claude/skills/` (for you) or `.claude/skills/` of a project (for the team).

### Claude Desktop

The Claude Desktop app has two modes, and the skill behaves differently in each.

**Code tab (recommended).** This is Claude Code inside the app window. The script runs on your machine and sees your `THUB_API_URL` and `THUB_API_TOKEN`.

1. Set the variables as in section 1. On Windows use `setx` or the system environment variables: Desktop does not read the PowerShell profile. Then quit and reopen Desktop.
2. Open the **Code** tab, click **+** next to the input → **Add plugins**, add the marketplace by this repository's Git URL and install `thub-api`. You can also type the same `/plugin …` commands as above, or copy the `thub-graphql` folder into `~/.claude/skills/`.
3. WSL sessions do not support plugins, so on Windows use a normal local session.

**Regular chat (not recommended yet).** You can upload the skill as a ZIP: **Customize → Skills → + → Upload a skill**. The archive's root must hold the folder `thub-graphql/` with `SKILL.md` inside it. This needs code execution turned on (**Settings → Capabilities**). But in chat the script runs in Anthropic's sandbox, not on your machine:
- it does not see your environment variables, so the token would have to be pasted into the chat, which you must not do;
- outbound access to `thub.cloud.1608.dev` has to be allowed by the organization owner (Team/Enterprise: **Organization settings → Capabilities → network egress**, allowed domains). Personal plans do not seem to allow an arbitrary domain.

The right way to use THub from chat is an MCP connector with sign-in. It does not exist yet.

## 3. Other agents

The skill is a plain folder with a `SKILL.md`, so it works anywhere skills or instruction files are read:

- **Codex, Cursor and other agents reading `.agents/skills`**: copy `plugins/thub-api/skills/thub-graphql` to `.agents/skills/thub-graphql` in your project.
- **Agents that read `AGENTS.md`**: add a line such as
  `For anything about the THub API read path/to/thub-graphql/SKILL.md first, then the reference it points to.`
- **Scripts and bots**: `scripts/thub_gql.py` has no dependencies (Python 3.8+).

## 4. Schema

`thub_gql.py introspect --sdl > thub.graphql` dumps the current schema. Introspection needs a valid token. If a server refuses it (`INTROSPECTION_DISABLED`), use `apps/api/schema.graphql` from the THub repository of the deployed version.

## Safety

- The THub server holds real customer data. Do not create test records there without agreement.
- The skill tells the agent to confirm with you before any call that moves money, stock or documents.
- Never commit tokens. `.gitignore` already excludes `.env*` files.

## Maintaining

Examples are checked against the THub schema. After API changes, re-run the validation (each fenced `graphql` block and `examples/*.graphql` must pass `graphql.validate` against the current `apps/api/schema.graphql`) and bump `version` in `plugins/thub-api/.claude-plugin/plugin.json`.
