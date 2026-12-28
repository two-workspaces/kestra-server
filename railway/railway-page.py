"""Serves the page that says why Kestra isn't running (see railway-notice).
/ shows it and /ping passes, so Railway keeps the deploy up. While the start script is still at
work /ping answers 503: a deploy counts as healthy only once Kestra itself answers. Everything
else is 503 too, so that no webhook sender or API client takes the page for an answer.
"""
import os
import sys
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port, folder = int(sys.argv[1]), sys.argv[2]


class Page(BaseHTTPRequestHandler):
    def answer(self):
        path = self.path.split("?")[0]
        pending = os.path.exists(f"{folder}/pending")
        ok = path == "/" or (path == "/ping" and not pending)
        with open(f"{folder}/index.html", "rb") as f:
            body = f.read()
        self.send_response(200 if ok else 503)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = answer

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    address_family = socket.AF_INET6

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


try:
    server = Server(("::", port), Page)
except OSError:
    server = ThreadingHTTPServer(("0.0.0.0", port), Page)
server.serve_forever()
