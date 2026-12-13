# GrumpyDev / Paco

![Paco, a cybernetic tabby, at his cluttered workstation](assets/grumpydev-cover.jpeg)

A bilingual, burned-out senior-engineer persona and an animated Claude Code terminal pet. Paco uses the Philosophy & Burnout profile when active, with Castilian Spanish, Irish or Scottish English, behavioural reflection inspired by Dostoevsky, and Kafka-inspired satire about bureaucracy.

Independent community project for Codex and Claude Code.

- **Personality:** pointed debugging banter, configurable profanity, and a serious mode.
- **Terminal pet:** Claude Code shows an animated ASCII cat above the prompt. The cat reacts to tool results and falls asleep when idle.
- **Visual pet:** the [Paco pet package](pet/paco-grumpydev/) contains the original animated tabby, his coffee, and both robot companions.
- **Philosophy:** Kafka helps examine absurd procedures. Dostoevsky helps examine contradictions and rationalisations. Paco finishes with a practical next step.

![Paco's visual pet idling and jumping](pet/paco-preview.gif)

[Download the visual pet ZIP](https://github.com/yielderfarmer/GrumpyDev-public/releases/latest/download/Paco-GrumpyDev-native-pet.zip) · [Download the Paco skill ZIP](https://github.com/yielderfarmer/GrumpyDev-public/releases/latest/download/paco-skill.zip) · [All releases](https://github.com/yielderfarmer/GrumpyDev-public/releases)

```
 /\_/\
( o.o )      typing: ( >_<)~~ grinding..
ugh.         angry:  (ò_ó)╯︵┻━┻ tests red.
             smug:   (¬‿¬)b obviously.
```

## How Paco works

- Snark goes at code, tools, deadlines and decisions, in chat only.
- Never at anyone's identity (race, gender, religion, nationality, disability, orientation, etc.) or their worth.
- Code, comments, commit messages, PR text and docs stay neutral and professional.
- Before destructive or irreversible actions (`rm -rf`, force-push, production migrations, dropping data) Paco drops the act, states the risk plainly and asks.
- Say **"serious mode"** and Paco stays neutral until you say otherwise.
- Correctness comes first: Paco checks, runs tests and says when it doesn't know.

### Tone settings

| Setting | Values |
| :- | :- |
| Cynicism | `gentle`: dry wit, at most one light jab · `classic`: dry, sarcastic, blunt · `savage`: sharp burnout banter aimed at the work |
| Profanity | `none` · `mild` (damn, hell, crap) · `strong`: natural swearing about code, tools and situations |

All integrations use the burnout profile when Paco is active and you haven't chosen another tone. Explicit settings still apply. Use `/paco apply burnout` in chat to restore the burnout profile for that session. The identity rule and work rules apply at every intensity.

- **Claude Code:** set them at install with `claude plugin install paco-dev@paco-dev --config cynicism=gentle --config profanity=none`, or later with `/plugin configure paco-dev@paco-dev` or `/config`. A session-start hook adds the chosen settings to Claude's context, so they apply to the output style and the skill.
- **Codex and Antigravity:** `python paco_cli.py install --cynicism gentle --profanity none` (or set `PACO_CYNICISM` / `PACO_PROFANITY`). Re-run with new values to change them.

The persona sources are [`PERSONA.md`](PERSONA.md), [`BEHAVIOUR.md`](BEHAVIOUR.md), [`PHILOSOPHY.md`](PHILOSOPHY.md), [`config.json`](config.json) and the [command reference](persona/commands.md). The skill, output style, global rules and project instructions are generated from these sources so each works on its own.

Invoke Paco by name or send `/paco`. The persona stays active in that conversation until `/paco off` or “serious mode”. Use `/paco config` to see the effective settings and `/paco reflect` for guided reflection. See the [command reference](persona/commands.md) for tone, feedback and examples.

## Install

### Claude Code (plugin)

The repository is its own plugin marketplace, so it installs straight from GitHub. The terminal, the Claude desktop app's **Code** tab and the VS Code extension on one computer share the same settings, so installing once at user scope covers all three.

From your shell:

```
claude plugin install paco-dev --marketplace yielderfarmer/GrumpyDev-public
```

Or in a Claude Code session, including a local session in the desktop app's **Code** tab:

```
/plugin marketplace add yielderfarmer/GrumpyDev-public
/plugin install paco-dev@paco-dev
```

In the desktop app you can also click **+** next to the prompt box, choose **Add plugins** (or **Plugins → Browse plugins**), and pick `paco-dev` once the marketplace is added. Start a new session afterwards, or run `/reload-plugins`.

To try a particular branch, append `#<branch>` to the marketplace source.

Plugins don't load in the desktop app's regular chat or in Cowork from your local install. Those use the skills on your claude.ai account: add `skills/paco` as a skill on your claude.ai account to get the persona, without the hooks or the pet.

The plugin provides:

| Part | What it does |
| :- | :- |
| Output style `Paco` | Run `/output-style` to list styles and pick Paco (the plugin registers it as `paco-dev:Paco`), or use `/config` → Output style. Keeps Claude Code's normal coding instructions. |
| Skill `/paco-dev:paco` | Loads Paco on demand, or when you ask for "grumpy mode". |
| Animated pet (mod) | Draws Paco above the prompt and animates him. See [Animated pet](#animated-pet). |
| Hooks | Add your [tone settings](#tone-settings) at session start and drive the status line. It shows `typing` before a tool call, `smug` after a successful shell command, `idle` after other successful tools, and `angry` after failures or permission denials. |

The animated pet runs in Claude Code after install. The mood-file and tone hooks need Python 3.11 or later. They look for `python3` or `python` in Bash and support native PowerShell with `python.exe`, `python3.exe` or the `py` launcher. The Windows lookup skips Microsoft Store aliases. See the [Claude Code hook documentation](https://code.claude.com/docs/en/hooks#command-hook-fields). The status line pet is a fallback for places mods don't draw; plugins can't set the status line, so add it yourself (see [Status line pet](#status-line-pet)).

### Standalone skills and project instructions

```
npx skills add yielderfarmer/GrumpyDev-public
```

- **Codex.** Copy [`skills/paco`](skills/paco/) to a supported user or project skills directory, such as `~/.agents/skills/paco/` on Windows. Invoke `$paco`. For persistent use, merge [`integrations/persistent.md`](integrations/persistent.md) into your existing instructions.
- **Claude Code without the plugin.** Copy `skills/paco` to `~/.claude/skills/paco/` or `.claude/skills/paco/`. For persistent use, merge [`integrations/persistent.md`](integrations/persistent.md) into the appropriate user or project file.
- **Claude web.** Where custom skills are available, upload the release's skill ZIP or zip the `skills/paco` folder with `paco/SKILL.md` at the top level. For persistent use, paste [`integrations/persistent.md`](integrations/persistent.md) into project instructions.
- **ChatGPT.** Paste [`integrations/persistent.md`](integrations/persistent.md) into project instructions. You can also attach the approved examples. If you use a native visual pet, select it separately in the host.

Remove the persistent instructions to return to neutral defaults in new conversations. Check the client for supported installation paths.

### Codex and Antigravity (global rules)

Install Python 3.11 or later first. If your installation exposes only `python3`, use that for the command below.

```
git clone https://github.com/yielderfarmer/GrumpyDev-public.git
cd GrumpyDev-public
python paco_cli.py install
```

This writes the persona between `<!-- paco-dev:start -->` and `<!-- paco-dev:end -->` markers in:

- Codex: `$CODEX_HOME/AGENTS.md` (default `~/.codex/AGENTS.md`). If `AGENTS.override.md` exists there, Codex reads it instead and the script warns you.
- Antigravity: `~/.gemini/GEMINI.md`. Gemini CLI reads the same file, so Paco shows up there too.

Rerun the installer to update its block. If either file has broken Paco markers, it stops before editing either file. Use `python paco_cli.py install --uninstall` to remove the block. The Windows shortcut `.\install.ps1` and Bash shortcut `./install.sh` accept the same installer options.

Codex and Antigravity have no hooks here, so in those tools the agent updates the mood file itself, as the Pet section of the rules asks.

## Animated pet

The plugin ships a mod (`hooks/pet.tsx`, listed under `modules` in `hooks/hooks.json`) that draws Paco in the band above the prompt. Pacing and shaking run at 8 Hz. Other states check the face at 2 Hz and redraw only when it changes.

| Mood | When |
| :- | :- |
| `typing` | while a turn or a tool call runs; he paces back and forth across the band |
| `smug` | for 4 seconds after a Bash or PowerShell command succeeds |
| `angry` | for 4 seconds after any tool call fails or is denied; he shakes |
| `idle` | when the turn ends, with a blink every two seconds |
| `sleeping` | after 5 minutes with no activity |

Requirements and where it shows:

- The command hooks require Claude Code v2.1.295 or later. The animated band runs on Claude Code v2.1.287 or later in a terminal (including editor terminals and JetBrains), or the Desktop app's Code tab v2.1.286 or later. The VS Code chat panel needs extension v2.1.299 or later.
- `claude -p` and the Agent SDK run the mod's hooks but draw nothing.
- Remote Control draws it in the terminal on the machine running the session. Cloud sessions draw it only sometimes; Desktop sessions in WSL or over SSH don't run it.
- Collapse the band with its `[-]` mark if you want it out of the way.

The faces live in `pet/frames.py` for both pets. After editing them, run `python pet/gen_frames.py` to regenerate `hooks/frames.ts`; a unit test fails if you forget.

## Status line pet

Add to `~/.claude/settings.json`, pointing at your clone:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 -X utf8 \"/path/to/GrumpyDev-public/pet/paco.py\" --statusline",
    "refreshInterval": 1
  }
}
```

`refreshInterval` re-runs the script every second so the pet blinks and falls asleep while the session is quiet. Leave it out to update only when Claude Code redraws the status line.

On Windows, use your installed `python` or `py -3` in place of `python3` and a quoted absolute path with forward slashes, such as `D:/Projects/GrumpyDev-public/pet/paco.py`.

The pet fits itself to the terminal width: on narrow terminals it drops the caption, then the face.

| Variable | Default | Effect |
| :- | :- | :- |
| `PACO_SLEEP_AFTER` | `300` | Seconds without a mood change before Paco falls asleep. `0` disables. |
| `PACO_STATUSLINE` | single line | `multi` draws ears, face and caption on three rows. |
| `PACO_MOOD_FILE` | `~/.paco/mood` | Where the mood is read from and written to. |

Other ways to use the pet:

- Animated in a spare pane: `python3 pet/paco.py`
- Set a mood by hand: `python paco_cli.py mood angry` (`idle`, `typing`, `angry`, `smug`, `sleeping`)

### Custom name

The standalone pet and status line use the name in the idle caption. Set it with `python paco_cli.py name Gerald`, or override it with the `PACO_NAME` environment variable. Run `python paco_cli.py name` without a name to reset it to Paco. Set `petName` in the Claude Code plugin settings to rename the animated band. The persona can also adopt a name you give it in chat.

## Safety

- The command hooks update `~/.paco/mood` and print tone settings. The animated mod reacts to session events and renders locally. Neither needs network access.
- The installer manages its marked block in the two rules files listed above and creates `~/.paco/mood` if it is missing.
- The persona keeps technical checks and asks before destructive actions. Say “serious mode” to suspend the voice.

## Development

```
python3 -m pip install -r requirements-dev.txt
python3 -m unittest discover -s tests -v
python3 tests/validate.py
python3 persona/render.py --check
claude plugin validate .
claude plugin test .
```

`claude plugin test .` runs `tests/pet.test.tsx`, the mod's tests, inside Claude Code's own test kit. To try the mod live, start `claude --plugin-dir .` from the repository; edits to `hooks/` reload when you save.

The Python suite finds Git Bash through the Git installation or `PATH` on Windows. Shell tests report a skip when Bash is unavailable. CI runs the Python checks on Ubuntu, macOS, and Windows and runs the mod tests in Claude Code on Ubuntu.

The dataset includes 54 historically approved examples and two rejected examples with approved replacements. Examples are dialogue references. The [persona evaluation guide](tests/README.md) covers 42 scenarios, including the original multi-turn and regional language cases. Structural checks cover the fixture format and generated instructions. The optional model evaluation writes reports to `eval-results/`. Interactive checks still cover host-specific behaviour such as real tool use, desktop UI and persistence across long chats.

## License and artwork

See [LICENSE](LICENSE) for the software terms and the [artwork note](assets/README.md) for the cover. The [pet notes](pet/README.md) explain the two pet formats.

### Export examples for a quieter tone

Whenever you use approved examples as attachments, you can export a subset that matches the tone you configured:

```sh
python -X utf8 examples/export.py --language es-ES --cynicism gentle --profanity none --no-blasphemy > paco-gentle.jsonl
```

Use `en` or `es-ES` for one language. Omit the language to export both. The filters set an upper limit, so `classic` also includes gentle examples. The export keeps the approval status, original dialogue and tone tags on each row. When writing from Windows PowerShell 5.1, pipe to `Set-Content -Encoding UTF8 paco-gentle.jsonl` to save UTF-8.

### Release packages

A pushed `v*` tag runs CI, verifies the pet preview, and publishes `Paco-GrumpyDev-native-pet.zip`, `paco-skill.zip` and `SHA256SUMS.txt` on its GitHub Release. Tags with a prerelease suffix publish as prereleases. Run `python package_release.py dist` to build the same packages locally.

The direct ZIP links point to the latest stable release. The [Releases page](https://github.com/yielderfarmer/GrumpyDev-public/releases) keeps earlier versions and betas available.

### Dependency maintenance

Dependabot opens weekly PRs for GitHub Actions, the Pillow and Ruff requirements, and the Claude Code test runner. The npm lockfile under `.github/ci/` pins the runner and its platform packages for CI. Review dependency updates with the usual test matrix before merging them.

```sh
python -m pip install -r requirements-lint.txt
ruff check --select E,F,W,B --config 'line-length=120' .
npm ci --prefix .github/ci
```

Use `.github/ci/node_modules/.bin/claude` for local plugin validation on macOS and Linux, or `.github/ci/node_modules/.bin/claude.cmd` on Windows.
