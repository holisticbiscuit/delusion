# Install

Pick your agent. Not listed? Most agents read [`AGENTS.md`](AGENTS.md): copy it into your
project, or ask your agent to install [`skills/delusion/SKILL.md`](skills/delusion/SKILL.md)
as a skill.

> Tested end to end: **Claude Code**. The other installs use the same file formats as
> other plugins that ship to these agents, but haven't been run by us yet.
> If one breaks, [open an issue](https://github.com/holisticbiscuit/delusion/issues).

Every rules-file install below is gated: the agent only applies it when you type
`/delusion` or clearly ask for maximum ambition ("100x", "go big", "max effort"...).
Ordinary prompts are left alone.

## Claude Code

```
/plugin marketplace add holisticbiscuit/delusion
```
```
/plugin install delusion@delusion
```

Send them as two separate prompts. Run it with `/delusion:delusion <task>`.

## Codex

```bash
codex plugin marketplace add holisticbiscuit/delusion
codex plugin add delusion@delusion
```

Start a new thread. Run it with `$delusion:delusion <task>`. Also covers the Codex desktop
app after a restart.

## GitHub Copilot CLI

```bash
copilot plugin marketplace add holisticbiscuit/delusion
copilot plugin install delusion@delusion
```

Run it with `/delusion:delusion <task>`.

## Gemini CLI

```bash
gemini extensions install https://github.com/holisticbiscuit/delusion
```

Adds the `/delusion <task>` command and the skill.

## Devin CLI

```bash
devin plugins install holisticbiscuit/delusion
```

Run it with `/delusion:delusion <task>`.

## Grok Build

```bash
grok plugin install holisticbiscuit/delusion --trust
```

Enable it (`/plugins`, then Space on `delusion`) and start a new session.

## Kimi Code

Run `/plugins install https://github.com/holisticbiscuit/delusion`, then `/reload`.

## Qoder

```bash
qodercli plugins install <path-to-a-clone-of-this-repo>
```

Or copy [`.qoder/rules/delusion.md`](.qoder/rules/delusion.md) into your project's `.qoder/rules/`.

## OpenCode

Copy [`.opencode/command/delusion.md`](.opencode/command/delusion.md) into your project's
`.opencode/command/` (or `~/.config/opencode/command/` for every project). Run it with
`/delusion <task>`.

## Goose

```bash
goose plugin install https://github.com/holisticbiscuit/delusion.git
```

## Antigravity CLI

```bash
agy plugin install https://github.com/holisticbiscuit/delusion
```

## Skills CLI (many agents at once)

```bash
npx skills add holisticbiscuit/delusion
```

Copies the skill into the skills folder of the agent you pick (`--agent`, add `--global`
for every project).

## Rules file only

Copy the matching file into your project:

| Agent | File |
|---|---|
| Cursor | [`.cursor/rules/delusion.mdc`](.cursor/rules/delusion.mdc) |
| Windsurf | [`.windsurf/rules/delusion.md`](.windsurf/rules/delusion.md) |
| Cline | [`.clinerules/delusion.md`](.clinerules/delusion.md) |
| GitHub Copilot Chat (VS Code, JetBrains) | [`.github/copilot-instructions.md`](.github/copilot-instructions.md) |
| Kiro | [`.kiro/steering/delusion.md`](.kiro/steering/delusion.md) |
| Aider, Zed, Amp, Jules, Codex IDE extension, Junie | [`AGENTS.md`](AGENTS.md) |

## Uninstall

| Agent | Command |
|---|---|
| Claude Code | `/plugin remove delusion` |
| Codex | `codex plugin remove delusion` |
| Devin CLI | `devin plugins remove delusion` |
| Grok Build | `grok plugin uninstall delusion` |
| Gemini CLI | `gemini extensions uninstall delusion` |
| Skills CLI | `npx skills remove delusion` |
| Rules-file installs | Delete the copied file |
