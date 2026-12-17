"""Local demo only. Serve the assistant and a read-only copy of current policies."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from string import Template
from urllib.parse import parse_qs, urlsplit

from .help import INDEX
from .main import answer, options

PAGE = Template(Path(__file__).with_name("index.html").read_text(encoding="utf-8"))


def response(text):
    result = answer(text)
    html = f'<p class="{result.kind}">{escape(result.message)}</p>'
    for row in result.rows:
        html += f"""<article>
        <div><strong>{escape(row['title'])}</strong><br>{escape(options(row))}
        <small>{escape(row['product_id'])} / {escape(row['sku'])}</small></div>
        <div><strong>₹{row['price']:,}</strong>{row['stock']} left</div></article>"""
    if result.source:
        s = result.source
        local = s.url.removeprefix("https://nushop.in")
        html += f"""<a href="{escape(local)}">{escape(s.citation())} ↗</a>
        <small>Article URL · <a href="{escape(s.url)}">{escape(s.url)}</a></small>"""
    return html


def policy(path):
    html = ""
    for s in INDEX.values():
        url = urlsplit(s.url)
        if url.path == path:
            if not html:
                html = f"<h2>{escape(s.title)} · v{s.version}</h2>"
            html += f'<h3 id="{escape(url.fragment or "overview")}">{escape(s.heading)}</h3>'
            html += f"<p>{escape(s.body)}</p>"
    return html


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        text = parse_qs(url.query).get("q", [""])[0]
        if url.path == "/":
            content = response(text) if text else ""
        else:
            content = policy(url.path)
            if not content:
                self.send_error(404)
                return
        page = PAGE.substitute(query=escape(text), content=content).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(page)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as server:
        print("Open http://127.0.0.1:8765", flush=True)
        server.serve_forever()
