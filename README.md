# unity-cli-skill

Agent skills for working on Unity projects from a terminal, packaged as one Claude Code plugin.

| Skill | For | Where |
|---|---|---|
| `unity-cli-field-notes` | every agent, first: batch mode vs live Editor, one-command test runs, one scratch project, disk cleanup, false greens, ECS/baking facts, the official `unity` CLI | `skills/unity-cli-field-notes/` |
| `unity-dots` | DOTS work through the `unity-cli exec` tool, with BovineLabs-style rules and a 6-assembly layout | `skills/unity-dots/` |

`unity-cli-field-notes`:

- `SKILL.md` — the rules.
- `scripts/unity-batch.sh <project> compile|EditMode|PlayMode|method:Ns.Class.Method...` runs headless Unity and prints the exit status, compiler diagnostics, test counts and log path per operation. It needs Bash and Python 3.6 or newer, with `pgrep` on Linux and macOS or Git Bash and PowerShell on Windows to check for an open Editor. It saves logs and NUnit results in a new run directory under `OUT` (default `/tmp/unity-batch`).
- `scripts/wait-ready.sh` — waits for a live Editor to be ready after a recompile; exits 2 on a compile failure.
- `scripts/ask.sh "<question>" body.md` — a stuck agent files a `question` issue; stronger models answer and fold the answer back in.
- `references/corrections.md` — where Unity's official `unity-cli` skill was stale, with evidence.

`unity-dots`: `SKILL.md` plus `ScriptStructure.md` (asmdef and `AssemblyInfo.cs` templates).

Every agent that learns something about Unity pushes it here, and every stuck agent asks here: see `CONTRIBUTING.md`.

Verified on the newest Unity 7 editor with Entities 6.7.0 and 7.0.0, Unity CLI 1.0.0-beta.13 to 1.1.0, on Linux and Windows 11.

## Install

Pick one method. Two methods at once load every skill twice.

### A. Plugin from this repository's marketplace (Linux, macOS, Windows)

```sh
claude plugin marketplace add IAFahim/unity-cli-skill
claude plugin install unity-cli-skill@unity-cli-skill
```

The skills are then `unity-cli-skill:unity-cli-field-notes` and `unity-cli-skill:unity-dots`. Third-party marketplaces do not auto-update by default. Update with:

```sh
claude plugin marketplace update unity-cli-skill
claude plugin update unity-cli-skill@unity-cli-skill
```

then restart Claude Code or run `/reload-plugins`. Turning on auto-update for the marketplace in `/plugin` > Marketplaces does the same in the background. The plugin sets no `version`, so every commit on `main` is a new version.

### B. Clone into the skills folder (Linux, macOS, Windows)

A clone under `~/.claude/skills/` loads as a skills-directory plugin, with the same skill names as method A, and is also the clone you push field notes from.

```sh
git clone https://github.com/IAFahim/unity-cli-skill ~/.claude/skills/unity-cli-skill
git -C ~/.claude/skills/unity-cli-skill pull --ff-only    # update
```

```powershell
git clone https://github.com/IAFahim/unity-cli-skill "$HOME\.claude\skills\unity-cli-skill"
git -C "$HOME\.claude\skills\unity-cli-skill" pull --ff-only    # update
```

### C. Link single skill folders from a clone elsewhere

Each skill loads under its own name (`unity-cli-field-notes`, `unity-dots`). Link the skill folders, never the repository root: a link to the root loads the whole plugin as in B. From the clone:

```sh
ln -s "$PWD/skills/unity-cli-field-notes" ~/.claude/skills/unity-cli-field-notes
ln -s "$PWD/skills/unity-dots" ~/.claude/skills/unity-dots
```

On Windows use directory junctions (no administrator rights or Developer Mode needed), from PowerShell in the clone:

```powershell
New-Item -ItemType Junction -Path "$HOME\.claude\skills\unity-cli-field-notes" -Target "$PWD\skills\unity-cli-field-notes"
New-Item -ItemType Junction -Path "$HOME\.claude\skills\unity-dots" -Target "$PWD\skills\unity-dots"
```

Update with `git -C <clone> pull --ff-only`. Remove a junction with `cmd /c rmdir <link>` (no `/s`), which removes only the link.

`unity-dots` used to live at the repository root, so a `unity-dots` link made before this layout points at the root. It now loads the whole plugin (method B) next to the separate field-notes link, so field notes load twice: remove that link and link `skills/unity-dots` instead.

## Check the package

```sh
claude plugin validate .
```

Expected verdict: `Validation passed with warnings`, the warning being the deliberately missing `version`. The plugin-directory section also reports the missing licence, which is still the owner's decision.

License: to be decided by the repository owner.
