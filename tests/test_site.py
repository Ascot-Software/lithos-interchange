import json
import re
from pathlib import Path

import pytest
from spec_site import site

HREF = re.compile(r'href="(/[^"#]*)(?:#([^"]*))?"')
ID = re.compile(r'id="([^"]+)"')


@pytest.fixture(scope="module")
def out(tmp_path_factory) -> Path:
    target = tmp_path_factory.mktemp("site")
    site(target)
    return target


def resolve(out: Path, href: str) -> Path:
    target = out / href.lstrip("/")
    return target / "index.html" if href.endswith("/") or target.is_dir() else target


def test_every_internal_link_resolves(out: Path) -> None:
    broken = []
    for html in out.rglob("*.html"):
        for href, anchor in HREF.findall(html.read_text()):
            target = resolve(out, href)
            if not target.exists():
                broken.append(f"{html.relative_to(out)} -> {href}")
            elif anchor and f'id="{anchor}"' not in target.read_text():
                broken.append(f"{html.relative_to(out)} -> {href}#{anchor}")
    assert broken == []


def test_every_term_uri_has_an_anchor(out: Path) -> None:
    for vocabulary in json.loads((out / "vocab" / "terms.json").read_text()):
        ids = set(
            ID.findall(
                resolve(
                    out, f"/vocab/{vocabulary['vocabulary']}/{vocabulary['version']}/"
                ).read_text()
            )
        )
        for term in vocabulary["terms"]:
            uris = [term["uri"]] + [slot["uri"] for slot in term.get("slots", [])]
            for uri in uris:
                assert uri.startswith(
                    f"https://interchange.lithoscloud.com/vocab/{vocabulary['vocabulary']}/"
                )
                assert uri.split("#", 1)[1] in ids, uri


def test_schema_ids_match_where_they_are_served(out: Path) -> None:
    for path in out.rglob("*.json"):
        data = json.loads(path.read_text())
        if isinstance(data, dict) and "$id" in data:
            assert data["$id"] == f"https://interchange.lithoscloud.com/{path.relative_to(out)}"


def test_the_custom_domain_is_set(out: Path) -> None:
    assert (out / "CNAME").read_text() == "interchange.lithoscloud.com\n"
    assert (out / ".nojekyll").exists()
