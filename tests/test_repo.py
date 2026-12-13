"""Tests for the plugin hooks, install.sh and persona files."""
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from bash_support import BASH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Hook events listed in https://code.claude.com/docs/en/hooks
KNOWN_EVENTS = {
    "SessionStart", "Setup", "UserPromptSubmit", "UserPromptExpansion",
    "PreSkillShellCommand", "PreToolUse", "PermissionRequest", "PermissionDenied",
    "PostToolUse", "PostToolUseFailure", "PostToolBatch", "Notification",
    "MessageDisplay", "SubagentStart", "SubagentStop", "TaskCreated",
    "TaskCompleted", "Stop", "StopFailure", "Interrupt", "TeammateIdle",
    "InstructionsLoaded", "ConfigChange", "CwdChanged", "DirectoryAdded",
    "FileChanged", "WorktreeCreate", "WorktreeRemove", "PreCompact",
    "PostCompact", "PreModelSwitch", "PostModelSwitch", "Elicitation",
    "ElicitationResult", "SessionEnd",
}

EXPECTED_MOODS = {
    ("SessionStart", None): "idle",
    ("PreToolUse", "*"): "typing",
    ("PostToolUse", "Bash|PowerShell"): "smug",
    ("PostToolUse", "^(?!(?:Bash|PowerShell)$).+$"): "idle",
    ("PostToolUseFailure", "*"): "angry",
    ("PermissionDenied", "*"): "angry",
    ("Stop", None): "idle",
    ("StopFailure", None): "angry",
}


def load_hooks():
    with open(os.path.join(ROOT, "hooks", "hooks.json")) as f:
        return json.load(f)


class HooksTest(unittest.TestCase):
    def test_events_are_real(self):
        events = set(load_hooks()["hooks"])
        self.assertLessEqual(events, KNOWN_EVENTS)

    def test_mood_mapping(self):
        found = {}
        for event, groups in load_hooks()["hooks"].items():
            for group in groups:
                for hook in group["hooks"]:
                    self.assertEqual(hook["type"], "command")
                    self.assertNotIn("shell", hook)
                    self.assertNotIn("args", hook)
                    if event == "PreToolUse":
                        self.assertEqual(hook["onFailure"], "continue")
                    match = re.search(r'run-python\.sh" mood (\w+)', hook["command"])
                    if match:
                        found[(event, group.get("matcher"))] = match[1]
        self.assertEqual(found, EXPECTED_MOODS)

    def test_tone_hook_uses_plugin_options(self):
        with open(os.path.join(ROOT, ".claude-plugin", "plugin.json")) as f:
            plugin = json.load(f)
        options = plugin["userConfig"]
        tone_hooks = [
            hook
            for group in load_hooks()["hooks"]["SessionStart"]
            for hook in group["hooks"]
            if "tone --plugin-options" in hook["command"]
        ]
        self.assertEqual(len(tone_hooks), 1)
        self.assertEqual(options["cynicism"]["default"], "savage")
        self.assertEqual(options["profanity"]["default"], "strong")
        with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as file:
            config = json.load(file)
        self.assertEqual(plugin["version"], config["version"])
        self.assertEqual(
            {name: options[name]["default"] for name in config["tone_defaults"]},
            config["tone_defaults"],
        )
        self.assertEqual(options["cynicism"]["options"], ["gentle", "classic", "savage"])
        self.assertEqual(options["profanity"]["options"], ["none", "mild", "strong"])

    def check_hook_shell(self, command_prefix, home, *, bash=False):
        mood_file = Path(home, ".paco", "mood")
        env = dict(os.environ, HOME=home, PACO_MOOD_FILE=str(mood_file), CLAUDE_PLUGIN_ROOT=ROOT,
                   PACO_TEST_PYTHON=sys.executable, PACO_TEST_BIN=home,
                   CLAUDE_PLUGIN_OPTION_CYNICISM="gentle", CLAUDE_PLUGIN_OPTION_PROFANITY="none")
        if not bash:
            stub = Path(home, "WindowsApps")
            stub.mkdir()
            (stub / "python.exe").touch()
            env["PATH"] = os.pathsep.join((str(stub), str(Path(sys.executable).parent), env["PATH"]))
        for event, groups in load_hooks()["hooks"].items():
            for group in groups:
                for hook in group["hooks"]:
                    command = hook["command"]
                    if bash:
                        command = ('if command -v cygpath >/dev/null; then '
                                   'PACO_TEST_BIN="$(cygpath -u "$PACO_TEST_BIN")"; fi\n'
                                   'export PATH="$PACO_TEST_BIN:/usr/bin:/bin"\n'
                                   'python() { return 127; }\n' + command)
                    else:
                        command = base64.b64encode(command.encode("utf-16le")).decode("ascii")
                    payload = json.dumps({"hook_event_name": event, "tool_name": "Bash"})
                    with self.subTest(event=event, matcher=group.get("matcher"), shell=command_prefix[0]):
                        r = subprocess.run(
                            [*command_prefix, command], input=payload, encoding="utf-8",
                            capture_output=True, timeout=hook["timeout"], env=env,
                        )
                        self.assertEqual(r.returncode, 0, r.stderr)
                        self.assertNotIn("WindowsApps", r.stderr)
                        if event == "SessionStart" and "tone" in hook["command"]:
                            self.assertIn("Cynicism: gentle", r.stdout)
                            self.assertIn("Profanity: none", r.stdout)
                        else:
                            self.assertEqual(r.stdout, "", "stdout would be parsed as hook output")
                            self.assertEqual(mood_file.read_text().strip(), EXPECTED_MOODS[event, group.get("matcher")])

    @unittest.skipUnless(BASH, "Requires Bash")
    def test_hooks_work_with_only_python3(self):
        with tempfile.TemporaryDirectory() as home:
            python3 = Path(home, "python3")
            python3.write_text('#!/bin/bash\nexec "$PACO_TEST_PYTHON" "$@"\n', encoding="utf-8", newline="\n")
            python3.chmod(0o755)
            self.check_hook_shell([BASH, "-c"], home, bash=True)

    @unittest.skipUnless(os.name == "nt" and (shutil.which("pwsh") or shutil.which("powershell")),
                         "Requires Windows PowerShell")
    def test_hooks_work_without_bash_in_powershell(self):
        for name in ("pwsh", "powershell"):
            if shell := shutil.which(name):
                with tempfile.TemporaryDirectory() as home:
                    self.check_hook_shell([shell, "-NoProfile", "-EncodedCommand"], home)


@unittest.skipUnless(BASH, "Bash is required for installer tests")
class InstallTest(unittest.TestCase):
    def test_bad_markers_leave_both_files_untouched(self):
        for args in ([], ["--uninstall"]):
            with self.subTest(args=args), tempfile.TemporaryDirectory() as home:
                codex = os.path.join(home, ".codex")
                gemini = os.path.join(home, ".gemini")
                os.mkdir(codex)
                os.mkdir(gemini)
                first = os.path.join(codex, "AGENTS.md")
                second = os.path.join(gemini, "GEMINI.md")
                for path, content in (
                    (first, b"<!-- paco-dev:start -->\nold\n<!-- paco-dev:end -->\n"),
                    (second, b"<!-- paco-dev:start -->\nkeep these user instructions\n"),
                ):
                    with open(path, "wb") as file:
                        file.write(content)
                before = self.snapshot(home)
                env = dict(os.environ, HOME=home)
                env.pop("CODEX_HOME", None)
                result = subprocess.run(
                    [BASH, os.path.join(ROOT, "install.sh"), *args],
                    capture_output=True, text=True, env=env, timeout=30,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("markers", result.stderr)
                self.assertEqual(self.snapshot(home), before)

    def run_install(self, home, *args, extra_env=None):
        env = dict(os.environ, HOME=home)
        env.pop("CODEX_HOME", None)
        env.update(extra_env or {})
        r = subprocess.run(
            [BASH, os.path.join(ROOT, "install.sh"), *args],
            capture_output=True, text=True, env=env, timeout=30,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def snapshot(self, home):
        out = {}
        for d, _, files in os.walk(home):
            for name in files:
                p = os.path.join(d, name)
                with open(p, "rb") as f:
                    out[os.path.relpath(p, home).replace(os.sep, "/")] = f.read()
        return out

    def test_clean_home_is_idempotent(self):
        with tempfile.TemporaryDirectory() as home:
            self.run_install(home)
            first = self.snapshot(home)
            self.assertEqual(
                set(first), {".codex/AGENTS.md", ".gemini/GEMINI.md", ".paco/mood"}
            )
            for _ in range(3):
                r = self.run_install(home)
                self.assertNotIn("updated", r.stdout)
            self.assertEqual(self.snapshot(home), first)
            for rel in (".codex/AGENTS.md", ".gemini/GEMINI.md"):
                text = first[rel].decode()
                self.assertEqual(text.count("<!-- paco-dev:start -->"), 1)
                self.assertEqual(text.count("You are Paco"), 1)

    def test_installed_block_matches_agents_md(self):
        with tempfile.TemporaryDirectory() as home:
            self.run_install(home)
            with open(os.path.join(ROOT, "AGENTS.md"), encoding="utf-8") as f:
                src = f.read()
            for rel in (".codex/AGENTS.md", ".gemini/GEMINI.md"):
                with open(os.path.join(home, rel), encoding="utf-8") as f:
                    self.assertIn(src, f.read())

    def test_keeps_existing_content_and_uninstalls_cleanly(self):
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, ".gemini"))
            target = os.path.join(home, ".gemini", "GEMINI.md")
            original = "# My rules\n- prefer tabs\n"
            with open(target, "w") as f:
                f.write(original)
            self.run_install(home)
            self.run_install(home)
            with open(target, encoding="utf-8") as f:
                text = f.read()
            self.assertTrue(text.startswith(original))
            self.assertEqual(text.count("You are Paco"), 1)
            self.run_install(home, "--uninstall")
            with open(target, encoding="utf-8") as f:
                self.assertEqual(f.read(), original)

    def test_updates_block_in_place(self):
        with tempfile.TemporaryDirectory() as home:
            self.run_install(home)
            target = os.path.join(home, ".codex", "AGENTS.md")
            with open(target, encoding="utf-8") as f:
                text = f.read()
            with open(target, "w", encoding="utf-8") as f:
                f.write(text.replace("You are Paco", "You were Paco") + "\n# Mine\n")
            self.run_install(home)
            with open(target, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("You were Paco", text)
            self.assertEqual(text.count("You are Paco"), 1)
            self.assertIn("# Mine", text)

    def test_tone_flags(self):
        with tempfile.TemporaryDirectory() as home:
            self.run_install(home)
            target = os.path.join(home, ".codex", "AGENTS.md")
            with open(target, encoding="utf-8") as f:
                self.assertIn("Cynicism: savage.", f.read())
            self.run_install(home, "--cynicism", "gentle", "--profanity=none")
            with open(target, encoding="utf-8") as f:
                text = f.read()
            self.assertIn("Cynicism: gentle.", text)
            self.assertIn("Profanity: none.", text)
            self.assertNotIn("Cynicism: savage.", text)
            self.assertEqual(text.count("<!-- paco-dev:start -->"), 1)

    def test_rejects_bad_tone_values(self):
        with tempfile.TemporaryDirectory() as home:
            r = subprocess.run(
                [BASH, os.path.join(ROOT, "install.sh"), "--cynicism", "cruel"],
                capture_output=True, text=True, env=dict(os.environ, HOME=home), timeout=30,
            )
            self.assertEqual(r.returncode, 2)
            self.assertFalse(os.path.exists(os.path.join(home, ".codex")))

    def test_respects_codex_home_and_warns_on_override(self):
        with tempfile.TemporaryDirectory() as home:
            codex_home = os.path.join(home, "custom-codex")
            os.makedirs(codex_home)
            with open(os.path.join(codex_home, "AGENTS.override.md"), "w") as f:
                f.write("override\n")
            r = self.run_install(home, extra_env={"CODEX_HOME": codex_home})
            self.assertTrue(os.path.exists(os.path.join(codex_home, "AGENTS.md")))
            self.assertFalse(os.path.exists(os.path.join(home, ".codex")))
            self.assertIn("AGENTS.override.md", r.stderr)

    def test_keeps_existing_mood(self):
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, ".paco"))
            with open(os.path.join(home, ".paco", "mood"), "w") as f:
                f.write("smug\n")
            self.run_install(home)
            with open(os.path.join(home, ".paco", "mood")) as f:
                self.assertEqual(f.read(), "smug\n")


def run_tone(*args, env=None):
    return subprocess.run(
        [BASH, os.path.join(ROOT, "persona", "tone.sh"), *args],
        capture_output=True, text=True, timeout=30,
        env=dict(os.environ, **(env or {})),
    )


@unittest.skipUnless(BASH, "Bash is required for tone tests")
class ToneTest(unittest.TestCase):
    def test_defaults_match_burnout_persona(self):
        for args in ((), ("", ""), ("${user_config.cynicism}", "${user_config.profanity}")):
            r = run_tone(*args)
            self.assertEqual(r.returncode, 0)
            self.assertIn("Cynicism: savage.", r.stdout)
            self.assertIn("Profanity: strong.", r.stdout)

    def test_every_combination(self):
        for cyn in ("gentle", "classic", "savage"):
            for prof in ("none", "mild", "strong"):
                r = run_tone(cyn.upper(), prof)
                self.assertEqual(r.returncode, 0)
                self.assertEqual(r.stderr, "")
                self.assertIn(f"Cynicism: {cyn}.", r.stdout)
                self.assertIn(f"Profanity: {prof}.", r.stdout)
                # The identity rule is present at every level.
                self.assertIn("never change the identity rule", r.stdout)
                self.assertIn("no slurs", r.stdout)

    def test_unknown_values_fall_back_without_failing(self):
        r = run_tone("cruel", "max")
        self.assertEqual(r.returncode, 0)
        self.assertIn("Cynicism: classic.", r.stdout)
        self.assertIn("Profanity: mild.", r.stdout)
        self.assertIn("unknown cynicism", r.stderr)

    def test_env_defaults(self):
        r = run_tone(env={"PACO_CYNICISM": "savage", "PACO_PROFANITY": "none"})
        self.assertIn("Cynicism: savage.", r.stdout)
        self.assertIn("Profanity: none.", r.stdout)


def section(text, heading):
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else None


class PersonaTest(unittest.TestCase):
    FILES = ("AGENTS.md", "output-styles/paco.md", "skills/paco/SKILL.md")

    def read(self, rel):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return f.read()

    def test_rules_identical_everywhere(self):
        for heading in ("Voice (chat replies only)", "Work rules (non-negotiable)", "Pet"):
            texts = {rel: section(self.read(rel), heading) for rel in self.FILES}
            self.assertNotIn(None, texts.values(), heading)
            self.assertEqual(len(set(texts.values())), 1, heading)

    def test_required_rules_present(self):
        rules = section(self.read("AGENTS.md"), "Work rules (non-negotiable)")
        voice = section(self.read("AGENTS.md"), "Voice (chat replies only)")
        self.assertIn("serious mode", rules)
        self.assertIn("drop the act", rules)
        self.assertIn("neutral and professional", rules)
        self.assertIn("Never target identity", voice)
        self.assertIn("never lift the identity rule", rules)

    def test_skill_frontmatter(self):
        text = self.read("skills/paco/SKILL.md")
        self.assertTrue(text.startswith("---\nname: paco\ndescription: "))

    def test_skill_examples_are_short(self):
        examples = section(self.read("skills/paco/SKILL.md"), "Examples")
        replies = [line for line in examples.splitlines() if line.startswith("Paco:")]
        self.assertGreaterEqual(len(replies), 5)
        for reply in replies:
            self.assertLessEqual(len(reply), 220, reply)

    def test_output_style_keeps_coding_instructions(self):
        self.assertIn("keep-coding-instructions: true", self.read("output-styles/paco.md"))


class ManifestTest(unittest.TestCase):
    def test_manifests_have_no_placeholders(self):
        for rel in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
            with open(os.path.join(ROOT, rel)) as f:
                text = f.read()
            json.loads(text)
            self.assertNotIn("YOUR_", text)


if __name__ == "__main__":
    unittest.main()
