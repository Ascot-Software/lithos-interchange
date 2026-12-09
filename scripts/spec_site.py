import json
import shutil
import sys
import tempfile
from html import escape
from pathlib import Path

import markdown
from build import build
from vocab import ROOT

DOMAIN = "interchange.lithoscloud.com"
NAV = [
    ("/", "Overview"),
    ("/spec/settings/", "Settings"),
    ("/spec/contract/", "Contract"),
    ("/ext/card/v1/", "Card extension"),
    ("/spec/compatibility/", "Compatibility"),
    ("/spec/messages/", "Messages and signing"),
    ("/vocab/", "Vocabulary"),
    ("/spec/conformance/", "Conformance"),
]
STYLE = """
:root { color-scheme: light dark; --fg: #1f1d1a; --muted: #6b665e; --line: #e4e0d8; --bg: #fbfaf7;
  --code: #f2efe8; --accent: #2b5fd9; }
@media (prefers-color-scheme: dark) { :root { --fg: #ece9e3; --muted: #a39d93; --line: #34312c;
  --bg: #161513; --code: #22201d; --accent: #8fb0ff; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--fg);
  font: 16px/1.6 ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
.layout { display: grid; grid-template-columns: 220px minmax(0, 1fr); max-width: 1120px; margin: 0 auto; }
nav { position: sticky; top: 0; align-self: start; padding: 32px 16px; height: 100vh; overflow: auto; }
nav .brand { font-weight: 600; margin-bottom: 16px; display: block; color: var(--fg); }
nav a { display: block; padding: 4px 8px; border-radius: 6px; color: var(--muted); text-decoration: none; }
nav a[aria-current] { color: var(--fg); background: var(--code); }
main { padding: 32px 32px 96px; min-width: 0; }
h1 { font-size: 2rem; line-height: 1.2; margin-top: 0; }
h2 { margin-top: 2.5rem; padding-top: 1rem; border-top: 1px solid var(--line); }
a { color: var(--accent); }
code, pre { font: 0.875em/1.5 ui-monospace, SFMono-Regular, Menlo, monospace; background: var(--code); }
code { padding: 1px 4px; border-radius: 4px; }
pre { padding: 16px; border-radius: 8px; overflow: auto; }
pre code { padding: 0; background: none; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; font-size: 0.95em; }
th, td { text-align: left; vertical-align: top; padding: 8px 10px; border-bottom: 1px solid var(--line); }
th { font-weight: 600; }
tr:target { background: var(--code); }
.muted { color: var(--muted); }
footer { margin-top: 64px; color: var(--muted); font-size: 0.875em; }
@media (max-width: 760px) { .layout { display: block; } nav { position: static; height: auto; padding: 16px; } }
"""


def page(path: str, title: str, body: str) -> str:
    links = "\n".join(
        f'<a href="{href}"{" aria-current=page" if href == path else ""}>{escape(label)}</a>'
        for href, label in NAV
    )
    full = title if title == "Lithos Interchange" else f"{title} · Lithos Interchange"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(full)}</title>
<link rel="icon" href="data:,">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<div class="layout">
<nav><a class="brand" href="/">Lithos Interchange</a>
{links}
<a href="https://github.com/Ascot-Software/lithos-interchange">Source</a>
</nav>
<main>
{body}
<footer>Lithos Interchange is published under Apache-2.0.</footer>
</main>
</div>
</body>
</html>
"""


def front_matter(text: str) -> tuple[dict[str, str], str]:
    _, head, body = text.split("---\n", 2)
    meta = dict(line.split(": ", 1) for line in head.strip().splitlines())
    return meta, body


def render(text: str) -> str:
    return markdown.markdown(text, extensions=["tables", "fenced_code"])


def write(out: Path, path: str, html: str) -> None:
    target = out / path.strip("/") / "index.html" if path != "/" else out / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html)


def where_defined(index: list[dict]) -> dict[str, str]:
    found: dict[str, str] = {}
    for vocabulary in index:
        for term in vocabulary["terms"]:
            name = term["term"].split("#", 1)[1]
            found.setdefault(
                name, f"/vocab/{vocabulary['vocabulary']}/{vocabulary['version']}#{name}"
            )
    return found


def range_link(name: str, links: dict[str, str]) -> str:
    return (
        f'<a href="{links[name]}"><code>{escape(name)}</code></a>'
        if name in links
        else f"<code>{escape(name)}</code>"
    )


def vocabulary_page(vocabulary: dict, links: dict[str, str]) -> str:
    base = f"/vocab/{vocabulary['vocabulary']}/{vocabulary['version']}"
    parts = [
        f"<h1>{escape(vocabulary['title'])} <span class=muted>{vocabulary['vocabulary']}@{vocabulary['version']}</span></h1>",
        f"<p>{escape(vocabulary['definition'])}</p>",
        f'<p class=muted>URI <code>{escape(vocabulary["uri"])}</code> · <a href="{base}/schema.json">JSON Schema</a></p>',
    ]
    for kind, heading in (("type", "Types"), ("class", "Classes"), ("enum", "Enums")):
        terms = [t for t in vocabulary["terms"] if t["kind"] == kind]
        if not terms:
            continue
        parts.append(f"<h2>{heading}</h2>")
        for term in terms:
            name = term["term"].split("#", 1)[1]
            parts.append(f'<h3 id="{escape(name)}">{escape(name)}</h3>')
            parts.append(f"<p>{escape(term['definition'])}</p>")
            parts.append(f"<p class=muted><code>{escape(term['term'])}</code></p>")
            if kind == "type":
                parts.append(
                    f"<p>A <code>{escape(term['base'])}</code>"
                    + (
                        f" matching <code>{escape(term['pattern'])}</code>"
                        if term.get("pattern")
                        else ""
                    )
                    + ".</p>"
                )
            elif kind == "class":
                rows = "".join(
                    f'<tr id="{escape(slot["term"].split("#", 1)[1])}"><td><code>{escape(slot["term"].rsplit(".", 1)[1])}</code></td>'
                    f"<td>{range_link(slot['range'], links)}{' list' if slot['multivalued'] else ''}</td>"
                    f"<td>{slot['level']}</td><td>{escape(slot['definition'])}</td></tr>"
                    for slot in term["slots"]
                )
                parts.append(
                    f"<table><tr><th>Slot</th><th>Type</th><th>Level</th><th>Meaning</th></tr>{rows}</table>"
                )
            else:
                rows = "".join(
                    f'<tr id="{escape(name)}.{escape(value["value"])}"><td><code>{escape(value["value"])}</code></td>'
                    f"<td>{escape(value['definition'])}</td></tr>"
                    for value in term["values"]
                )
                parts.append(f"<table><tr><th>Value</th><th>Meaning</th></tr>{rows}</table>")
    return "\n".join(parts)


def site(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "style.css").write_text(STYLE.lstrip())
    (out / "CNAME").write_text(f"{DOMAIN}\n")
    (out / ".nojekyll").write_text("")

    with tempfile.TemporaryDirectory() as scratch:
        dist = Path(scratch)
        index = build(dist)
        links = where_defined(index)
        for vocabulary in index:
            base = f"vocab/{vocabulary['vocabulary']}/{vocabulary['version']}"
            write(
                out,
                base,
                page(f"/{base}/", vocabulary["title"], vocabulary_page(vocabulary, links)),
            )
            shutil.copy(
                dist
                / "jsonschema"
                / f"{vocabulary['vocabulary']}-{vocabulary['version']}.schema.json",
                out / base / "schema.json",
            )
        (out / "vocab").mkdir(exist_ok=True)
        (out / "vocab" / "terms.json").write_text(json.dumps(index, indent=2) + "\n")

    for source in sorted((ROOT / "spec").glob("*.md")):
        meta, body = front_matter(source.read_text())
        html = render(body)
        if meta["path"] == "/vocab/":
            rows = "".join(
                f'<tr><td><a href="/vocab/{v["vocabulary"]}/{v["version"]}/">{escape(v["title"])}</a></td>'
                f"<td><code>{v['vocabulary']}@{v['version']}</code></td><td>{escape(v['definition'])}</td></tr>"
                for v in index
            )
            html += f"<h2>Vocabularies</h2><table><tr><th>Vocabulary</th><th>Name</th><th>Covers</th></tr>{rows}</table>"
        write(out, meta["path"], page(meta["path"], meta["title"], html))

    (out / "schemas" / "v1").mkdir(parents=True)
    for name in ("settings", "contract"):
        shutil.copy(
            ROOT / "schemas" / f"{name}.schema.json", out / "schemas" / "v1" / f"{name}.schema.json"
        )
    shutil.copy(
        ROOT / "schemas" / "card-extension.schema.json", out / "ext" / "card" / "v1" / "schema.json"
    )
    shutil.copytree(ROOT / "conformance" / "vectors", out / "conformance" / "vectors")
    shutil.copy(ROOT / "conformance" / "run.py", out / "conformance" / "run.py")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
    site(target)
    print(f"Built the spec site into {target}")
