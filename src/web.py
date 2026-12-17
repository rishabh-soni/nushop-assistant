"""Local demo only. Serve the assistant and a read-only copy of current policies."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from string import Template
from urllib.parse import parse_qs, urlsplit

from .help import INDEX
from .main import MODES, PREVIEW_SIZE, answer, options

PAGE = Template(Path(__file__).with_name("index.html").read_text(encoding="utf-8"))


def response(text, mode):
    result = answer(text, mode)
    html = f'<small>Used {escape(result.route)}</small>'
    html += f'<p class="{result.kind}">{escape(result.message)}</p>'
    total = len(result.rows)
    if total:
        html += f'<strong>{total} {"match" if total == 1 else "matches"}</strong>'
    for index, row in enumerate(result.rows):
        if index == PREVIEW_SIZE:
            html += (f'<details><summary><span>Show More ({total - PREVIEW_SIZE})</span>'
                     '<span>Show Less</span></summary>')
        html += f"""<article>
        <div><strong>{escape(row['title'])}</strong><br>{escape(options(row))}
        <small>{escape(row['product_id'])} / {escape(row['sku'])}</small></div>
        <div><strong>₹{row['price']:,}</strong>{row['stock']} left</div></article>"""
    if total > PREVIEW_SIZE:
        html += '</details>'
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
    def do_POST(self):
        if self.path != "/" or self.headers.get("Origin") not in {
            "http://127.0.0.1:8765", "http://localhost:8765"
        }:
            self.send_error(403)
            return
        length = self.headers.get("Content-Length", "")
        if not length.isdecimal() or len(length) > 4 or int(length) > 8192:
            self.send_error(400)
            return
        form = parse_qs(self.rfile.read(int(length)).decode(errors="replace"))
        mode = form.get("mode", ["openai"])[0]
        text = form.get("example", form.get("q", [""]))[0]
        if mode not in MODES:
            self.send_error(400)
            return
        self.render(text, response(text, mode), mode)

    def do_GET(self):
        url = urlsplit(self.path)
        text = parse_qs(url.query).get("q", [""])[0]
        if url.path == "/":
            # A link can prefill the input. Only an explicit submission runs the model.
            content = ""
        else:
            content = policy(url.path)
            if not content:
                self.send_error(404)
                return
        self.render(text, content)

    def render(self, text, content, mode="openai"):
        labels = {"openai": "GPT-4.1 mini", "rules": "Rules only · offline"}
        choices = "".join(f'<option value="{k}" {"selected" if k == mode else ""}>{v}</option>'
                          for k, v in labels.items())
        page = PAGE.substitute(query=escape(text), content=content, choices=choices).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        # Keep Origin on local form submissions without sending referrers off-site.
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(page)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as server:
        print("Open http://127.0.0.1:8765", flush=True)
        server.serve_forever()
