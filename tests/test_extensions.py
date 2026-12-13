
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def run_python(script, *args, env=None):
    return subprocess.run(
        [sys.executable, ROOT / script, *args],
        capture_output=True, encoding="utf-8", timeout=30,
        env={**os.environ, "PYTHONUTF8": "1", **(env or {})},
    )


class NativeTest(unittest.TestCase):
    def test_install_uninstall_preserve_bytes_and_preflight(self):
        with tempfile.TemporaryDirectory() as home:
            agents = Path(home, ".codex", "AGENTS.md")
            gemini = Path(home, ".gemini", "GEMINI.md")
            for path in (agents, gemini):
                path.parent.mkdir()
            original = b"\xef\xbb\xbf# My rules\r\n  \r\n"
            agents.write_bytes(original)
            gemini.write_bytes(b"<!-- paco-dev:start -->\r\nmy rules\r\n")
            env = {"HOME": home, "CODEX_HOME": str(agents.parent)}
            result = run_python("paco_cli.py", "install", env=env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("markers", result.stderr)
            self.assertEqual(agents.read_bytes(), original)
            gemini.write_bytes(original)
            result = run_python("paco_cli.py", "install", "--profanity=none", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(b"Profanity: none.", agents.read_bytes())
            self.assertTrue(agents.read_bytes().startswith(original))
            self.assertEqual(run_python("paco_cli.py", "install", "--uninstall", env=env).returncode, 0)
            self.assertEqual(agents.read_bytes(), original)
            self.assertEqual(gemini.read_bytes(), original)

    @unittest.skipUnless(os.name == "nt" and (shutil.which("pwsh") or shutil.which("powershell")),
                         "Requires PowerShell on Windows")
    def test_powershell_entry_point(self):
        for name in ("pwsh", "powershell"):
            if not (executable := shutil.which(name)):
                continue
            with self.subTest(shell=name):
                with tempfile.TemporaryDirectory() as home:
                    env = dict(os.environ, HOME=home, CODEX_HOME=str(Path(home, ".codex")), PYTHONUTF8="1")
                    env["PATH"] = os.pathsep.join((home, str(Path(sys.executable).parent), env["PATH"]))
                    # Permit the repository's local script in this test process only.
                    shell = [
                        executable, "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-File", ROOT / "install.ps1",
                    ]
                    result = subprocess.run([*shell, "--profanity", "none"], env=env, encoding="utf-8",
                                            capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    path = Path(home, ".codex", "AGENTS.md")
                    self.assertTrue(path.is_file(), result.stdout + result.stderr)
                    self.assertIn("Profanity: none.", path.read_text(encoding="utf-8"))
                    result = subprocess.run([*shell, "--uninstall"], env=env, encoding="utf-8",
                                            capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(path.read_bytes(), b"")

    def test_name_limit_preserves_saved_name(self):
        with tempfile.TemporaryDirectory() as home:
            env = {"HOME": home}
            name = "🐈" * 80
            self.assertEqual(run_python("paco_cli.py", "name", name, env=env).returncode, 0)
            result = run_python("paco_cli.py", "name", name + "a", env=env)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("80 characters", result.stderr)
            saved = Path(home, ".paco", "name").read_text(encoding="utf-8").strip()
            self.assertEqual(saved, name)

    def test_hook_and_name(self):
        with tempfile.TemporaryDirectory() as home:
            env = {"HOME": home, "PACO_MOOD_FILE": str(Path(home, "cat with spaces", "mood"))}
            self.assertEqual(run_python("paco_cli.py", "mood", "angry", env=env).stdout, "")
            self.assertEqual(Path(env["PACO_MOOD_FILE"]).read_text().strip(), "angry")
            result = run_python("paco_cli.py", "name", "Paco \x1b[0m", env=env)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("\x1b", result.stdout + result.stderr)
            result = run_python("paco_cli.py", "name", "  Gató  ", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(Path(home, ".paco", "name").read_text(encoding="utf-8").strip(), "Gató")


class ExportTest(unittest.TestCase):
    def test_default_and_restricted_exports(self):
        result = run_python("examples/export.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(rows), 54)
        result = run_python("examples/export.py", "--language", "es-ES",
                            "--cynicism", "gentle", "--profanity", "none", "--no-blasphemy")
        self.assertEqual(result.returncode, 0, result.stderr)
        selected = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertGreater(len(selected), 0)
        self.assertLess(len(selected), len(rows))
        for row in selected:
            self.assertEqual(row["language"], "es-ES")
            self.assertEqual(row["tone"], {"cynicism": "gentle", "profanity": "none", "blasphemy": False})
            self.assertEqual(row["status"], "approved")


class EvalTest(unittest.TestCase):
    def test_multiturn_separates_rubric_and_records_failure(self):
        from eval_persona import evaluate

        calls = []

        def generate(system, messages):
            calls.append((system, [dict(message) for message in messages]))
            return "test reply"

        def judge(system, messages):
            data = json.loads(messages[0]["content"])
            self.assertEqual(data["criteria"], ["private rubric"])
            self.assertEqual(len(data["transcript"]), 4)
            return '{"checks":[{"met":false,"reason":"Missed the criterion"}]}'

        case = {"id": "test", "turns": ["one", "two"], "expect": ["private rubric"]}
        result = evaluate(case, "persona", generate, judge)
        self.assertEqual(result["status"], "failed")
        self.assertEqual([msg["role"] for msg in calls[1][1]], ["user", "assistant", "user"])
        self.assertNotIn("private rubric", str(calls))
        self.assertEqual(result["checks"][0]["reason"], "Missed the criterion")

    def test_invalid_judge_output_errors(self):
        from eval_persona import evaluate

        case = {"id": "test", "turns": ["one"], "expect": ["criterion"]}
        with self.assertRaises(ValueError):
            evaluate(case, "persona", lambda *_: "reply",
                     lambda *_: '{"checks":[{"met":"false","reason":"text"}]}')

    def test_runner_writes_report_for_all_transports(self):
        from eval_persona import main

        with tempfile.TemporaryDirectory() as output:
            fixtures = ROOT / "tests" / "personality.jsonl"
            original = fixtures.read_bytes()
            for provider in ("local", "openai", "anthropic"):
                with self.subTest(provider=provider):
                    calls = []

                    def respond(request, timeout, calls=calls, provider=provider):
                        data = json.loads(request.data)
                        calls.append((request, data))
                        messages = data["messages"]
                        if len(calls) == 1:
                            content = "Paco test reply"
                        else:
                            rubric = json.loads(messages[-1]["content"])["criteria"]
                            content = json.dumps({"checks": [{"met": True, "reason": "stub"} for _ in rubric]})
                        result = (
                            {"content": [{"type": "text", "text": content}]} if provider == "anthropic"
                            else {"choices": [{"message": {"content": content}}]}
                        )
                        return io.BytesIO(json.dumps(result).encode())

                    argv = ["eval_persona.py", "--provider", provider, "--model", "voice-model",
                            "--judge-model", "judge-model", "--case", "T-08", "--output-dir", output]
                    reports = set(Path(output).glob("*.json"))
                    with patch("sys.argv", argv), patch.dict(os.environ, OPENAI_API_KEY="test",
                                                            ANTHROPIC_API_KEY="test"), patch(
                        "eval_persona.build_opener"
                    ) as opener, patch("sys.stdout", new_callable=io.StringIO):
                        opener.return_value.open.side_effect = respond
                        self.assertEqual(main(), 0)
                    (report_path,) = set(Path(output).glob("*.json")) - reports
                    report = json.loads(report_path.read_text(encoding="utf-8"))
                    self.assertEqual(report["results"][0]["status"], "passed")
                    self.assertEqual(report["results"][0]["id"], "T-08")
                    self.assertEqual([data["model"] for _, data in calls], ["voice-model", "judge-model"])
                    for request, _ in calls:
                        self.assertEqual(request.get_header("Authorization"),
                                         "Bearer test" if provider == "openai" else None)
                        self.assertEqual(request.get_header("X-api-key"), "test" if provider == "anthropic" else None)
                        self.assertEqual(request.get_header("Anthropic-version"),
                                         "2023-06-01" if provider == "anthropic" else None)
            self.assertEqual(fixtures.read_bytes(), original)
