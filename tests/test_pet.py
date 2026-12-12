"""Tests for pet/frames.py and pet/paco.py."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

from bash_support import BASH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PET = os.path.join(ROOT, "pet")
sys.path.insert(0, PET)

import frames  # noqa: E402
import paco  # noqa: E402


class TempDirCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name
        self.mood_file = os.path.join(self.tmp, "mood")

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, content, mode="w"):
        with open(self.mood_file, mode) as f:
            f.write(content)


class FramesTest(unittest.TestCase):
    def test_expected_moods_exist(self):
        self.assertEqual(
            set(frames.FRAMES), {"idle", "typing", "angry", "smug", "sleeping"}
        )
        self.assertIn(frames.DEFAULT_MOOD, frames.FRAMES)

    def test_every_mood_animates(self):
        for mood, fs in frames.FRAMES.items():
            self.assertGreaterEqual(len(fs), 2, mood)
            for face, caption in fs:
                self.assertTrue(face.strip(), mood)
                self.assertTrue(caption.strip(), mood)
                self.assertNotIn("\n", face + caption)

    def test_idle_has_blink_frame(self):
        faces = [face for face, _ in frames.FRAMES["idle"]]
        self.assertIn("( -.- )", faces)
        self.assertGreater(faces.count("( o.o )"), faces.count("( -.- )"))


class ReadMoodTest(TempDirCase):
    def read(self, now=None, idle_limit=0):
        return paco.read_mood(self.mood_file, now=now, idle_limit=idle_limit)

    def test_missing_file_falls_back_to_idle(self):
        self.assertEqual(self.read(), "idle")

    def test_valid_moods(self):
        for mood in frames.FRAMES:
            self.write(mood + "\n")
            self.assertEqual(self.read(), mood)

    def test_whitespace_and_case_are_ignored(self):
        self.write("  SMUG \n\n")
        self.assertEqual(self.read(), "smug")

    def test_unknown_mood_falls_back_to_idle(self):
        self.write("furious")
        self.assertEqual(self.read(), "idle")

    def test_empty_file_falls_back_to_idle(self):
        self.write("")
        self.assertEqual(self.read(), "idle")

    def test_binary_garbage_falls_back_to_idle(self):
        self.write(b"\xff\xfe\x00angry\x80", mode="wb")
        self.assertEqual(self.read(), "idle")

    def test_huge_file_is_not_read_whole(self):
        self.write("angry" + "x" * 1_000_000)
        self.assertEqual(self.read(), "idle")

    def test_directory_instead_of_file_falls_back_to_idle(self):
        os.mkdir(self.mood_file)
        self.assertEqual(self.read(), "idle")

    @unittest.skipIf(os.name == "nt" or os.geteuid() == 0, "root ignores file modes")
    def test_unreadable_file_falls_back_to_idle(self):
        self.write("angry")
        os.chmod(self.mood_file, 0)
        try:
            self.assertEqual(self.read(), "idle")
        finally:
            os.chmod(self.mood_file, 0o600)

    def test_sleeps_after_idle_limit(self):
        self.write("idle")
        mtime = os.stat(self.mood_file).st_mtime
        self.assertEqual(self.read(now=mtime + 299, idle_limit=300), "idle")
        self.assertEqual(self.read(now=mtime + 300, idle_limit=300), "sleeping")

    def test_any_stale_mood_sleeps(self):
        self.write("typing")
        mtime = os.stat(self.mood_file).st_mtime
        self.assertEqual(self.read(now=mtime + 3600, idle_limit=300), "sleeping")

    def test_zero_idle_limit_never_sleeps(self):
        self.write("angry")
        mtime = os.stat(self.mood_file).st_mtime
        self.assertEqual(self.read(now=mtime + 10**6, idle_limit=0), "angry")

    def test_env_overrides(self):
        self.write("smug")
        env = {"PACO_MOOD_FILE": self.mood_file, "PACO_SLEEP_AFTER": "0"}
        with unittest.mock.patch.dict(os.environ, env):
            self.assertEqual(paco.read_mood(), "smug")
        with unittest.mock.patch.dict(os.environ, {"PACO_SLEEP_AFTER": "soon"}):
            self.assertEqual(paco.sleep_after(), paco.DEFAULT_SLEEP_AFTER)
        for invalid in ("nan", "inf", "-inf"):
            with unittest.mock.patch.dict(os.environ, PACO_SLEEP_AFTER=invalid):
                self.assertEqual(paco.sleep_after(), paco.DEFAULT_SLEEP_AFTER)


class FrameCyclingTest(unittest.TestCase):
    def test_cycles_through_every_frame_in_order(self):
        for mood, fs in frames.FRAMES.items():
            step = frames.FRAME_SECONDS
            seen = [paco.frame(mood, i * step) for i in range(len(fs))]
            self.assertEqual(seen, fs, mood)

    def test_wraps_around(self):
        fs = frames.FRAMES["idle"]
        step = frames.FRAME_SECONDS
        self.assertEqual(paco.frame("idle", len(fs) * step), fs[0])
        self.assertEqual(paco.frame("idle", (len(fs) + 1) * step + 0.4), fs[1])

    def test_frame_is_stable_within_a_tick(self):
        self.assertEqual(paco.frame("smug", 10.0), paco.frame("smug", 10.9))

    def test_unknown_mood_uses_default_frames(self):
        self.assertEqual(paco.frame("nope", 0), frames.FRAMES[frames.DEFAULT_MOOD][0])


class NameTest(TempDirCase):
    def test_idle_caption_uses_saved_name_and_environment_override(self):
        os.mkdir(os.path.join(self.tmp, ".paco"))
        with open(os.path.join(self.tmp, ".paco", "name"), "w", encoding="utf-8") as file:
            file.write("Gerald\n")
        with unittest.mock.patch.dict(os.environ, HOME=self.tmp, PACO_NAME=""):
            self.assertEqual(paco.render_full("idle", 0)[-1], "Gerald: ugh.")
            with unittest.mock.patch.dict(os.environ, PACO_NAME="  Álex  "):
                self.assertEqual(paco.render_statusline("idle", 0, 80)[0], "( o.o ) Álex: ugh.")

    def test_invalid_names_fall_back_to_paco(self):
        with unittest.mock.patch.dict(os.environ, HOME=self.tmp, PACO_NAME="\x1b[2J"):
            self.assertEqual(paco.render_full("idle", 0)[-1], "Paco: ugh.")


class WidthTest(unittest.TestCase):
    def test_display_width_counts_wide_characters(self):
        self.assertEqual(paco.display_width("abc"), 3)
        self.assertEqual(paco.display_width("益"), 2)
        self.assertEqual(paco.display_width("︵"), 2)
        self.assertEqual(paco.display_width("é"), 1)
        self.assertEqual(paco.display_width("x\u200d\ufe0f"), 1)

    def test_truncate(self):
        self.assertEqual(paco.truncate("hello", 10), "hello")
        self.assertEqual(paco.truncate("hello world", 6), "hello…")
        self.assertEqual(paco.truncate("hello", 0), "")
        self.assertLessEqual(paco.display_width(paco.truncate("(ಠ益ಠ) red", 4)), 4)


class StatuslineTest(unittest.TestCase):
    def test_fits_every_width(self):
        for mood, fs in frames.FRAMES.items():
            for i in range(len(fs)):
                for cols in range(0, 121):
                    for multi in (False, True):
                        rows = paco.render_statusline(mood, i, cols, multi)
                        for row in rows:
                            self.assertLessEqual(
                                paco.display_width(row),
                                max(0, cols - paco.STATUSLINE_MARGIN),
                                (mood, i, cols, multi, row),
                            )
                            self.assertNotIn("\n", row)

    def test_wide_terminal_shows_face_and_caption(self):
        self.assertEqual(paco.render_statusline("typing", 0, 80), ["( >_<)~  grinding."])

    def test_narrow_terminal_drops_caption_first(self):
        self.assertEqual(paco.render_statusline("idle", 0, 12), ["( o.o )"])

    def test_tiny_terminal_prints_nothing(self):
        self.assertEqual(paco.render_statusline("idle", 0, 5), [])

    def test_multi_line(self):
        self.assertEqual(
            paco.render_statusline("typing", 0, 80, multi=True),
            [frames.EARS, "( >_<)~ ", "grinding."],
        )


class ScriptsTest(TempDirCase):
    def run_script(self, args, cols="80", stdin="{}", extra_env=None):
        if args[0] == "bash":
            if not BASH:
                self.skipTest("Bash is required for this shell integration test")
            args = [BASH, *args[1:]]
        env = dict(os.environ, HOME=self.tmp, COLUMNS=cols, PACO_SLEEP_AFTER="0")
        env.pop("PACO_MOOD_FILE", None)
        env.update(extra_env or {})
        return subprocess.run(
            args, input=stdin, capture_output=True, text=True, env=env, timeout=30
        )

    def test_set_mood_writes_file(self):
        r = self.run_script(["bash", os.path.join(PET, "set_mood.sh"), "angry"])
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.tmp, ".paco", "mood")) as f:
            self.assertEqual(f.read(), "angry\n")

    def test_set_mood_rejects_unknown_mood(self):
        r = self.run_script(["bash", os.path.join(PET, "set_mood.sh"), "x; rm -rf /"])
        self.assertEqual(r.returncode, 1)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".paco", "mood")))

    def test_set_mood_exits_zero_when_unwritable(self):
        blocker = os.path.join(self.tmp, "file")
        open(blocker, "w").close()
        r = self.run_script(
            ["bash", os.path.join(PET, "set_mood.sh"), "smug"],
            extra_env={"PACO_MOOD_FILE": os.path.join(blocker, "mood")},
        )
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_statusline_script(self):
        self.run_script(["bash", os.path.join(PET, "set_mood.sh"), "smug"])
        r = self.run_script(["bash", os.path.join(PET, "statusline.sh")], cols="80")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(r.stdout.strip(), [f"{f} {c}" for f, c in frames.FRAMES["smug"]])

    def test_tiny_statusline_writes_no_bytes(self):
        r = self.run_script([sys.executable, os.path.join(PET, "paco.py"), "--statusline"], cols="5")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "")

    def test_statusline_falls_back_when_python3_does_not_run(self):
        stub = Path(self.tmp) / "python3"
        stub.write_text("#!/usr/bin/env bash\nexit 1\n", encoding="utf-8", newline="\n")
        stub.chmod(0o755)
        invocation = (
            'dir="$1"; if command -v cygpath >/dev/null; then dir="$(cygpath -u "$dir")"; fi; '
            'export PATH="$dir:$PATH"; bash "$2"'
        )
        r = self.run_script(
            ["bash", "-c", invocation, "test-python-fallback", self.tmp,
             os.path.join(PET, "statusline.sh")]
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Paco:", r.stdout)

    def test_set_name_rejects_controls_and_resets_whitespace(self):
        command = ["bash", os.path.join(PET, "set_name.sh")]
        name_file = os.path.join(self.tmp, ".paco", "name")
        self.assertEqual(self.run_script([*command, "  Gerald  "]).returncode, 0)
        with open(name_file, encoding="utf-8") as file:
            self.assertEqual(file.read(), "Gerald\n")
        # Generate the characters inside Bash so Windows argument conversion
        # cannot strip embedded tabs or line breaks before the script sees them.
        for escape, bad in ((r"\033", "A\x1bB"), (r"\n", "A\nB"), (r"\t", "A\tB")):
            with self.subTest(escape=escape):
                shell = f"""bash "$1" $'A{escape}B'"""
                result = self.run_script(["bash", "-c", shell, "test-name", command[1]])
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn(bad, result.stdout + result.stderr)
        with open(name_file, encoding="utf-8") as file:
            self.assertEqual(file.read(), "Gerald\n")
        self.assertEqual(self.run_script([*command, "   "]).returncode, 0)
        self.assertFalse(os.path.exists(name_file))

    @unittest.skipUnless(BASH, "Bash is required for the status line")
    def test_statusline_script_without_columns(self):
        env = dict(os.environ, HOME=self.tmp)
        env.pop("COLUMNS", None)
        r = subprocess.run(
            [BASH, os.path.join(PET, "statusline.sh")],
            input="{}", capture_output=True, text=True, env=env, timeout=30,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.strip())

    def test_once(self):
        r = self.run_script([sys.executable, os.path.join(PET, "paco.py"), "--once"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[0], frames.EARS)


class BandFramesTest(unittest.TestCase):
    def test_band_frames_match_frames_py(self):
        import gen_frames
        with open(gen_frames.OUT, encoding="utf-8", newline="") as f:
            self.assertEqual(
                f.read().replace("\r\n", "\n"), gen_frames.render(),
                "hooks/frames.ts is stale: run python pet/gen_frames.py",
            )


if __name__ == "__main__":
    unittest.main()
