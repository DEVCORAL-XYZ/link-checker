"""Run with: python3 test_link_checker.py"""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from link_checker import crawl, extract_links

PAGES = {
    "/": '<a href="/about">About</a> <a href="/missing">Gone</a> <a href="mailto:a@b.c">Mail</a>',
    "/about": '<a href="/#top">Home</a> <img src="/missing.png">',
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path in PAGES else 404)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(PAGES.get(self.path, "").encode())

    def log_message(self, *args):
        pass


links = extract_links('<a href="b c#x">1</a><a href="tel:1">2</a><a href="http://[">3</a>', "http://site/a/")
assert links == {"http://site/a/b%20c"}, links

server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
root = f"http://127.0.0.1:{server.server_port}"

results, found_on = crawl(root + "/", max_links=50, timeout=5, workers=4)
assert results == {
    root + "/": 200,
    root + "/about": 200,
    root + "/missing": 404,
    root + "/missing.png": 404,
}, results
assert found_on[root + "/missing.png"] == root + "/about"

limited, _ = crawl(root + "/", max_links=2, timeout=5, workers=4)
assert len(limited) == 2

print("All tests passed")
