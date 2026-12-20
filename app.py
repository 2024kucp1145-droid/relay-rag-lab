"""Local read-only question explorer. No third-party assets."""
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit
from relay import BOOKS, ask

EXAMPLES = ["How long until Studio lights dim?", "What is the wind alert threshold?",
            "How long is the Studio camera dimming delay?"]


def page(question):
    cards = []
    for mode in ("guarded", "identity"):
        result = ask(question, mode)
        links = ""
        for i, (key, score) in enumerate(result["hits"]):
            book = BOOKS[key]
            links += f"""<details {'open' if not i else ''}>
            <summary>{key} &nbsp; {escape(book.title)} <b>{score:.2f}</b></summary>
            <pre>{escape(book.body)}</pre></details>"""
        cards.append(f"""<article><small>{mode.upper()}</small>
        <h2>{escape(result['answer'])}</h2>{links}</article>""")
    samples = "".join(f'<button name="q" value="{escape(q)}">{label}</button>'
                      for q, label in zip(EXAMPLES, ["Paraphrase", "Missing site", "Wrong device"]))
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Relay | Evidence explorer</title>
    <style>
    *{{box-sizing:border-box}}body{{background:#f3f5f1;color:#142f32;margin:6vh auto;
    max-width:1040px;padding:20px;font:16px/1.5 system-ui}}small,b{{color:#087061}}
    small{{font-weight:750;letter-spacing:2px}}h1{{font-size:clamp(32px,5vw,58px);margin:10px 0}}
    form,section{{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}}
    input,button,article{{font:inherit;border:1px solid #bccdc6;border-radius:10px;
    background:white;color:inherit;padding:12px}}input{{flex:1;min-width:140px}}
    button,summary{{cursor:pointer}}button:hover,.go{{background:#114840;color:white}}
    article{{flex:1 1 320px;padding:24px}}h2{{font-size:21px;min-height:95px}}
    details{{border-top:1px solid #dce4df;padding:14px 0}}b{{float:right}}
    pre{{white-space:pre-wrap;background:#ecf6f2;padding:14px;font:14px/1.6 monospace}}
    </style><main><small>RELAY &nbsp; / &nbsp; 24 FICTIONAL IoT RUNBOOKS</small>
    <h1>Which source backs the answer?</h1>
    <form><input aria-label="Question" name="q" maxlength="300" required value="{escape(question)}">
    <button class="go">Compare →</button></form><form>{samples}</form>
    <section>{''.join(cards)}</section>
    Expand a source to inspect its settings. Scores rank sources within each column.
    Both modes use template generation. Run the FLAN comparison from the CLI.</main></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/":
            return self.send_error(404)
        q = parse_qs(url.query).get("q", EXAMPLES)[0][:300]
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page(q).encode())


if __name__ == "__main__":
    print("Open http://127.0.0.1:8765")
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()

