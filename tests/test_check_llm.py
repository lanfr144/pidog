import contextlib
import importlib.util
import io
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    spec.loader.exec_module(mod)
    return mod


cl, tts = load("check_llm"), load("check_tts")
WAV = b"RIFF\x24\x00\x00\x00WAVEfmt "


class Handler(BaseHTTPRequestHandler):
    mode = {"vision": "red", "tts_mp3": "real"}

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        if self.headers.get("Authorization") != "Bearer good-key":
            self._send(401, b"{}")
            return False
        return True

    def do_GET(self):
        if self._auth() and self.path == "/v1/models":
            self._send(200, json.dumps({"data": [{"id": "fast-model"}]}).encode())

    def do_POST(self):
        if not self._auth():
            return
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/v1/chat/completions":
            content = req["messages"][0]["content"]
            text = Handler.mode["vision"] if isinstance(content, list) else "OK"
            self._send(200, json.dumps({"choices": [{"message": {"content": text}}]}).encode())
        elif self.path == "/v1/audio/speech":
            if req["response_format"] == "mp3" and Handler.mode["tts_mp3"] != "real":
                self._send(200, WAV, "audio/wav")      # a server that ignores the format
            elif req["response_format"] == "mp3":
                self._send(200, b"ID3\x03\x00" + b"x" * 20, "audio/mpeg")
            else:
                self._send(200, WAV + b"x" * 20, "audio/wav")


class ClaudeHandler(BaseHTTPRequestHandler):
    """A fake Claude API: x-api-key + anthropic-version, /v1/models and /v1/messages."""

    def log_message(self, *a):
        pass

    def _send(self, code, body):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        if self.headers.get("x-api-key") != "claude-key" or not self.headers.get("anthropic-version") or self.headers.get("Authorization"):
            self._send(401, b"{}")
            return False
        return True

    def do_GET(self):
        if self._auth() and self.path == "/v1/models":
            self._send(200, json.dumps({"data": [{"id": "claude-fast"}]}).encode())

    def do_POST(self):
        if not self._auth():
            return
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        content = req["messages"][0]["content"]
        has_picture = isinstance(content, list) and any(b.get("type") == "image" and b["source"]["type"] == "base64" for b in content)
        text = "Red" if has_picture else "OK"
        self._send(200, json.dumps({"content": [{"type": "text", "text": text}]}).encode())


class LlmCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}/v1"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved_env = dict(os.environ)
        self.saved_root = (cl.ROOT, tts.ROOT)
        cl.ROOT = tts.ROOT = Path(self.tmp.name)      # no .env here, and LLM_STATUS is written in the temp folder
        os.environ.update({"SCHOOL_BASE_URL": self.base, "SCHOOL_API_KEY": "good-key", "AI_MODEL_FAST": "fast-model",
                           "EXTERNAL_LLM_BASE_URL": "", "EXTERNAL_LLM_API_KEY": "", "LLM_PROVIDER": "auto",
                           "DATA_DIR": self.tmp.name})
        Handler.mode.update({"vision": "red", "tts_mp3": "real"})

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.saved_env)
        cl.ROOT, tts.ROOT = self.saved_root
        self.tmp.cleanup()

    def run_main(self, mod, argv=()):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = mod.main(list(argv))
        return code, buf.getvalue()

    def test_school_ok_writes_available(self):
        code, out = self.run_main(cl, ["--provider", "school"])
        self.assertEqual(code, 0, out)
        self.assertIn("vision question OK", out)
        self.assertEqual((Path(self.tmp.name) / "LLM_STATUS").read_text().strip(), "available")
        self.assertNotIn("good-key", out)

    def test_wrong_key_writes_unavailable_and_hides_key(self):
        os.environ["SCHOOL_API_KEY"] = "bad-key"
        code, out = self.run_main(cl, ["--provider", "school"])
        self.assertEqual(code, 1)
        self.assertIn("key refused", out)
        self.assertNotIn("bad-key", out)
        self.assertEqual((Path(self.tmp.name) / "LLM_STATUS").read_text().strip(), "unavailable")

    def test_unreachable_school_falls_back_to_external(self):
        os.environ.update({"SCHOOL_BASE_URL": "http://127.0.0.1:9/v1", "EXTERNAL_LLM_BASE_URL": self.base,
                           "EXTERNAL_LLM_API_KEY": "good-key", "EXTERNAL_LLM_MODEL_FAST": "fast-model"})
        code, out = self.run_main(cl)
        self.assertEqual(code, 0, out)
        self.assertIn("route now: external", out)
        self.assertEqual((Path(self.tmp.name) / "LLM_STATUS").read_text().strip(), "unavailable")

    def test_forced_school_does_not_fall_back(self):
        os.environ.update({"SCHOOL_BASE_URL": "http://127.0.0.1:9/v1", "LLM_PROVIDER": "school", "EXTERNAL_LLM_BASE_URL": self.base,
                           "EXTERNAL_LLM_API_KEY": "good-key"})
        code, out = self.run_main(cl)
        self.assertEqual(code, 1)
        self.assertIn("NOT working", out)

    def test_vision_failure_is_reported_but_text_still_available(self):
        Handler.mode["vision"] = "I cannot see"
        code, out = self.run_main(cl, ["--provider", "school", "--no-write"])
        self.assertIn("vision question FAIL", out)
        self.assertEqual(code, 0)
        self.assertFalse((Path(self.tmp.name) / "LLM_STATUS").exists())

    def test_claude_style_api(self):
        srv = HTTPServer(("127.0.0.1", 0), ClaudeHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            os.environ.update({"EXTERNAL_LLM_BASE_URL": f"http://127.0.0.1:{srv.server_port}/v1", "EXTERNAL_LLM_API_KEY": "claude-key",
                               "EXTERNAL_LLM_MODEL_FAST": "claude-fast", "EXTERNAL_LLM_API_STYLE": "anthropic"})
            code, out = self.run_main(cl, ["--provider", "external", "--no-write"])
        finally:
            srv.shutdown()
        self.assertIn("API style anthropic", out)
        self.assertIn("models        OK", out)
        self.assertIn("text question OK", out)
        self.assertIn("vision question OK", out)
        self.assertNotIn("claude-key", out)

    def test_api_style_from_the_address(self):
        self.assertEqual(cl.api_style("https://api.anthropic.com/v1"), "anthropic")
        self.assertEqual(cl.api_style("https://api.mistral.ai/v1"), "openai")
        self.assertEqual(cl.api_style("http://127.0.0.1:9/v1", "anthropic"), "anthropic")

    def test_png_is_valid(self):
        png = cl.red_square_png()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        try:
            import cv2
            import numpy as np
            img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)
            self.assertEqual(img.shape[:2], (32, 32))
            self.assertEqual(tuple(img[5, 5]), (0, 0, 255))   # BGR red
        except ImportError:
            pass

    def test_tts_both_formats(self):
        code, out = self.run_main(tts)
        self.assertEqual(code, 0, out)
        self.assertIn("VOICE_AUDIO_FORMAT=wav", out)
        self.assertTrue((Path(self.tmp.name) / "voice_test" / "test.mp3").is_file())

    def test_tts_server_that_ignores_the_format(self):
        Handler.mode["tts_mp3"] = "ignored"
        code, out = self.run_main(tts)
        self.assertEqual(code, 0)
        self.assertIn("not a real mp3", out)
        self.assertIn("VOICE_AUDIO_FORMAT=wav", out)

    def test_tts_wrong_key(self):
        os.environ["SCHOOL_API_KEY"] = "bad-key"
        code, out = self.run_main(tts)
        self.assertEqual(code, 1)
        self.assertNotIn("bad-key", out)


if __name__ == "__main__":
    unittest.main()
