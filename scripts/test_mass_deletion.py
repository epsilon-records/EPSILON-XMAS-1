"""Tests for mass_deletion.py, against real throwaway git repositories."""

import base64
import contextlib
import http.server
import io
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import mass_deletion as guard


class Limits(unittest.TestCase):
    def test_boundaries(self):
        cases = [
            (100, 5000, False),
            (101, 5000, True),
            (100, 1000, False),  # exactly 100 and exactly 10%
            (101, 1010, True),
            (10, 100, False),
            (11, 100, True),
            (6, 64, False),
            (7, 64, True),
            (1, 10, False),
            (1, 9, True),  # under ten files, any deletion is over 10%
            (0, 1, False),
            (0, 0, False),
        ]
        for deleted, total, blocked in cases:
            with self.subTest(deleted=deleted, total=total):
                self.assertIs(guard.too_many(deleted, total), blocked)


class SignIn(unittest.TestCase):
    def test_token_reaches_the_server_and_nowhere_else(self):
        received = []

        class Refuse(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                received.append(self.headers["Authorization"])
                self.send_error(403)

            def log_message(self, *_):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Refuse)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}/owner/repo"
        secret = base64.b64encode(b"x-access-token:not-a-real-token").decode()
        with (
            tempfile.TemporaryDirectory() as repo,
            mock.patch.dict("os.environ", GH_TOKEN="not-a-real-token"),
            self.assertRaises(subprocess.CalledProcessError) as failure,
        ):
            try:
                guard.fetch(repo, url, "main", "0" * 40)
            finally:
                config = (Path(repo) / "config").read_text()
        self.assertEqual(received, [f"Basic {secret}"])
        for text in (config, str(failure.exception)):
            self.assertNotIn(secret, text)
            self.assertNotIn("not-a-real-token", text)

    def test_no_token_means_no_sign_in(self):
        with mock.patch.dict("os.environ", GH_TOKEN=""):
            self.assertEqual(guard.sign_in("https://github.com/owner/repo"), {})


class Repository(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("config", "uploadpack.allowFilter", "true")
        self.git("config", "uploadpack.allowAnySHA1InWant", "true")
        self.git("config", "core.fsync", "none")  # throwaway data
        for number in range(40):
            self.write(f"dir/{number}", "".join(f"{number} line {n}\n" for n in range(20)))
        self.commit()
        self.git("switch", "--quiet", "-c", "pr")

    def git(self, *args):
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")
        command = ["git", "-C", str(self.root), *identity, "-c", "commit.gpgsign=false", *args]
        return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def commit(self):
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "-m", "change")

    def delete(self, numbers):
        for number in numbers:
            (self.root / f"dir/{number}").unlink()

    def run_guard(self, head=None):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = guard.main([self.root.as_uri(), "main", head or self.git("rev-parse", "pr")])
        return code, output.getvalue()

    def assert_guard(self, code, deleted, total=40):
        actual, output = self.run_guard()
        self.assertIn(f"Deletes {deleted} of {total} files", output)
        self.assertEqual(actual, code)

    def test_exactly_ten_percent_passes(self):
        self.delete(range(4))
        self.commit()
        self.assert_guard(0, 4)

    def test_over_ten_percent_fails(self):
        self.delete(range(5))
        self.commit()
        self.assert_guard(1, 5)

    def test_over_one_hundred_files_fails_in_a_big_repository(self):
        self.git("switch", "--quiet", "main")
        for number in range(1100):
            self.write(f"dir/{number}", f"{number}\n")
        self.commit()
        self.git("switch", "--quiet", "-C", "pr")
        self.delete(range(100))
        self.commit()
        self.assert_guard(0, 100, 1100)
        self.delete([100])
        self.commit()
        self.assert_guard(1, 101, 1100)

    def test_renames_are_not_deletions(self):
        self.git("mv", "dir", "moved")
        self.commit()
        self.assert_guard(0, 0)

    def test_edited_renames_are_not_deletions(self):
        self.git("mv", "dir", "moved")
        for path in (self.root / "moved").iterdir():
            path.write_text(path.read_text() + "one more line\n")
        self.commit()
        self.assert_guard(0, 0)

    def test_one_new_file_hides_only_one_deletion(self):
        self.git("switch", "--quiet", "main")
        for number in range(40):
            self.write(f"dir/{number}", "identical\n")
        self.commit()
        self.git("switch", "--quiet", "-C", "pr")
        self.delete(range(10))
        self.write("new", "identical\n")
        self.commit()
        self.assert_guard(1, 9)

    def test_additions_do_not_raise_the_limit(self):
        self.delete(range(5))
        for number in range(100):
            self.write(f"new/{number}", f"unrelated {number}\n")
        self.commit()
        self.assert_guard(1, 5)

    def test_files_added_to_main_later_are_not_deletions(self):
        self.commit()
        self.git("switch", "--quiet", "main")
        for number in range(20):
            self.write(f"later/{number}", f"later {number}\n")
        self.commit()
        self.assert_guard(0, 0, 60)

    def test_files_main_already_deleted_do_not_count(self):
        self.delete(range(10))
        self.commit()
        self.git("switch", "--quiet", "main")
        self.delete(range(10))
        self.commit()
        self.assert_guard(0, 0, 30)

    def test_deletions_inside_a_merge_commit_count(self):
        self.git("switch", "--quiet", "main")
        self.write("later", "later\n")
        self.commit()
        self.git("switch", "--quiet", "pr")
        self.git("merge", "--quiet", "--no-commit", "--no-ff", "main")
        self.delete(range(10))
        self.commit()
        self.assert_guard(1, 10, 41)

    def test_hostile_file_names_stay_on_one_escaped_line(self):
        self.git("switch", "--quiet", "main")
        self.write("dir/\n::error::spoof \u202e", "content of a hostile file\n")
        self.commit()
        self.git("switch", "--quiet", "-C", "pr")
        self.git("rm", "--quiet", "-r", "dir")
        self.commit()
        code, output = self.run_guard()
        self.assertEqual(code, 1)
        self.assertNotIn("\n::", output)
        self.assertIn("\\n::error::spoof \\u202e", output)

    def test_errors_are_never_a_pass(self):
        self.git("switch", "--quiet", "--orphan", "unrelated")
        self.write("dir/0", "x")
        self.commit()
        unrelated = self.git("rev-parse", "HEAD")
        for head in (unrelated, "0" * 40, "f" * 40):
            with self.subTest(head=head), self.assertRaises(subprocess.CalledProcessError):
                self.run_guard(head)
        with self.assertRaises(ValueError):
            self.run_guard("--upload-pack=x")


if __name__ == "__main__":
    unittest.main()
