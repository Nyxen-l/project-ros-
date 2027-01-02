"""Loopback Ollama traffic must never be sent through an HTTP proxy.

Uses throwaway servers on 127.0.0.1; nothing leaves the machine.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import unittest
from unittest.mock import patch

from rose.core.providers import ChatMessage
from rose.providers.local_http import _is_loopback
from rose.providers.ollama import OllamaChatProvider
from rose.providers.ollama_models import list_ollama_models


def _start_server(test_case, label):
    received = []

    class Handler(BaseHTTPRequestHandler):
        def _reply(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            received.append(self.path)
            body = json.dumps({
                "message": {"content": label},
                "object": "list",
                "data": [{"id": label}],
            }).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_POST = _reply

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test_case.addCleanup(server.server_close)
    test_case.addCleanup(server.shutdown)
    return f"http://127.0.0.1:{server.server_port}", received


class LoopbackProxyTests(unittest.TestCase):
    def setUp(self):
        self.ollama_url, self.ollama_requests = _start_server(self, "ollama")
        self.proxy_url, self.proxy_requests = _start_server(self, "proxy")
        environment = patch.dict(
            "os.environ",
            {"http_proxy": self.proxy_url, "HTTP_PROXY": self.proxy_url},
            clear=True,
        )
        environment.start()
        self.addCleanup(environment.stop)
        # urllib caches its default opener, including the proxy settings.
        opener = patch("urllib.request._opener", None)
        opener.start()
        self.addCleanup(opener.stop)

    def test_loopback_host_classification(self):
        for host in (
            "localhost", "LOCALHOST", "localhost.", "127.0.0.1",
            "127.0.0.2", "::1", "::ffff:127.0.0.1",
        ):
            with self.subTest(host=host):
                self.assertTrue(_is_loopback(host))
        for host in (None, "", "example.com", "192.0.2.1", "::ffff:192.0.2.1"):
            with self.subTest(host=host):
                self.assertFalse(_is_loopback(host))

    def chat(self, base_url):
        provider = OllamaChatProvider(model="m", base_url=base_url, timeout=5)
        return provider.complete([ChatMessage("user", "private prompt")]).content

    def test_loopback_chat_bypasses_proxy(self):
        for base_url in (self.ollama_url, self.ollama_url.replace("127.0.0.1", "localhost")):
            with self.subTest(base_url=base_url):
                self.assertEqual(self.chat(base_url), "ollama")
        self.assertEqual(self.proxy_requests, [])

    def test_loopback_model_discovery_bypasses_proxy(self):
        self.assertEqual(list_ollama_models(self.ollama_url, timeout=5), ("ollama",))
        self.assertEqual(self.proxy_requests, [])

    def test_remote_endpoint_still_uses_configured_proxy(self):
        self.assertEqual(self.chat("http://ollama.example.invalid:11434"), "proxy")
        self.assertEqual(self.ollama_requests, [])


if __name__ == "__main__":
    unittest.main()
