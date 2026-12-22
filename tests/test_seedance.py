import contextlib
import http.server
import importlib.util
import io
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "seedance-budget" / "scripts" / "seedance.py"
spec = importlib.util.spec_from_file_location("seedance", SCRIPT)
sd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sd)


class Api(http.server.BaseHTTPRequestHandler):
    posts, polls, mode, cdn, seen_auth = 0, 0, "ok", "", []

    def log_message(self, *_):
        pass

    def send(self, code, body, kind="application/json", extra=()):
        raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        Api.posts += 1
        self.rfile.read(int(self.headers["Content-Length"]))
        if Api.mode == "500":
            return self.send(500, {"error": {"message": "upstream"}})
        if Api.mode == "403":
            return self.send(403, {"error": {"message": "Insufficient balance"}})
        self.send(200, {"id": "task_1"})

    def do_GET(self):
        if self.path.endswith("/content"):
            return self.send(302, b"", extra=[("Location", Api.cdn + "/file.mp4")])
        Api.polls += 1
        if Api.mode == "flaky" and Api.polls == 1:
            return self.send(429, {"error": {"message": "slow down"}})
        if Api.polls < 3:
            return self.send(200, {"id": "task_1", "status": "running"})
        if Api.mode == "failed":
            return self.send(200, {"id": "task_1", "status": "failed", "error": {"message": "blocked"}})
        self.send(200, {"id": "task_1", "status": "succeeded"})


class Cdn(Api):
    def do_GET(self):
        Api.seen_auth.append(self.headers.get("Authorization"))
        self.send(200, b"video-bytes", "video/mp4")


def serve(handler):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}"


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api, sd.BASE = serve(Api)
        cls.cdn, Api.cdn = serve(Cdn)

    @classmethod
    def tearDownClass(cls):
        for s in (cls.api, cls.cdn):
            s.shutdown()
            s.server_close()

    def setUp(self):
        Api.posts = Api.polls = 0
        Api.mode, Api.seen_auth = "ok", []
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        os.environ.update(PXROUTER_API_KEY="test-key", SEEDANCE_POLL="0", SEEDANCE_BACKOFF="0",
                          SEEDANCE_LEDGER=str(self.root / "ledger.json"))

    def tearDown(self):
        self.dir.cleanup()

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = sd.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def gen(self, *extra):
        return self.run_cli("generate", "--prompt", "a mug", "--out", str(self.root / "a.mp4"), *extra)

    def test_estimates(self):
        _, out, _ = self.run_cli("estimate", "--resolution", "720p", "--seconds", "5", "--takes", "12")
        self.assertEqual(json.loads(out)["usd_total"], 2.61)
        _, out, _ = self.run_cli("estimate", "--resolution", "720p", "--ref-seconds", "3")
        self.assertEqual(json.loads(out)["usd_per_take"], 0.348)

    def test_plan_is_honest_about_small_jobs(self):
        _, out, _ = self.run_cli("plan", "--shots", "1", "--takes", "2")
        self.assertEqual(json.loads(out)["cheaper"], "all_at_final")
        _, out, _ = self.run_cli("plan", "--shots", "1", "--takes", "6")
        self.assertEqual(json.loads(out)["cheaper"], "draft_then_final")

    def test_full_run_and_key_not_leaked(self):
        code, out, err = self.gen()
        self.assertEqual(code, 0, err)
        self.assertEqual((self.root / "a.mp4").read_bytes(), b"video-bytes")
        self.assertEqual(Api.seen_auth, [None])
        self.assertNotIn("test-key", out + err)
        _, out, _ = self.run_cli("keep", "task_1")
        self.assertEqual(json.loads(out)["usd_per_kept_clip"], 0.161)

    def test_limits_stop_before_submit(self):
        self.assertEqual(self.gen("--resolution", "4k")[0], 1)
        self.assertEqual(self.gen("--budget", "0.10")[0], 1)
        self.assertEqual(Api.posts, 0)

    def test_budget_counts_earlier_takes(self):
        self.gen()
        self.assertEqual(self.run_cli("generate", "--prompt", "x", "--out", str(self.root / "b.mp4"),
                                      "--budget", "0.30")[0], 1)
        self.assertEqual(Api.posts, 1)

    def test_submit_never_retried(self):
        Api.mode = "500"
        code, _, err = self.gen()
        self.assertEqual((code, Api.posts), (1, 1))
        self.assertIn("may still have been created", err)

    def test_clear_rejection(self):
        Api.mode = "403"
        self.assertIn("Insufficient balance", self.gen()[2])

    def test_failed_take_not_counted(self):
        Api.mode = "failed"
        self.assertIn("blocked", self.gen()[2])
        self.assertEqual(json.loads(self.run_cli("report")[1])["estimated_usd"], 0)

    def test_poll_retries(self):
        Api.mode = "flaky"
        self.assertEqual(self.gen()[0], 0)

    def test_timeout_then_resume(self):
        code, _, err = self.gen("--timeout", "0")
        self.assertEqual(code, 1)
        self.assertIn("resume", err)
        self.assertEqual(self.run_cli("resume", "task_1", "--out", str(self.root / "a.mp4"))[0], 0)
        self.assertEqual(Api.posts, 1)

    def test_input_checks(self):
        self.assertEqual(self.gen("--ref-video", "https://e.com/a.mp4")[0], 1)
        self.assertEqual(self.gen("--first-frame", "local.png")[0], 1)
        self.assertEqual(self.gen("--last-frame", "https://e.com/a.png")[0], 1)
        self.assertEqual(self.gen("--model", "seedance-2.0-yh", "--seconds", "20")[0], 1)
        self.assertEqual(Api.posts, 0)

    def test_missing_key_and_dry_run(self):
        del os.environ["PXROUTER_API_KEY"]
        self.assertEqual(self.gen("--dry-run")[0], 0)
        self.assertIn("PXROUTER_API_KEY", self.gen()[2])
        self.assertEqual(Api.posts, 0)


if __name__ == "__main__":
    unittest.main()
