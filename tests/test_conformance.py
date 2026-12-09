import io
import json
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "conformance"))

import run as runner  # noqa: E402

VECTORS = ROOT / "conformance" / "vectors"
SCHEMAS = ROOT / "schemas"

ORACLE = """
import json, sys
from pathlib import Path
vectors = Path(sys.argv[1])
answers = {}
for suite in ("documents", "compatibility", "canonicalization", "signatures"):
    for v in json.loads((vectors / f"{suite}.json").read_text())["vectors"]:
        answers[(suite, v["id"])] = v["expect"]
wrong = sys.argv[2] if len(sys.argv) > 2 else None
for line in sys.stdin:
    request = json.loads(line)
    answer = dict(answers[(request["suite"], request["id"])])
    if request["id"] == wrong:
        answer = {"error": "unsupported"}
    print(json.dumps(answer), flush=True)
"""


def oracle(tmp_path: Path, wrong: str | None = None) -> str:
    script = tmp_path / "oracle.py"
    script.write_text(ORACLE)
    return f"{sys.executable} {script} {VECTORS}" + (f" {wrong}" if wrong else "")


def test_an_adapter_that_answers_correctly_passes(tmp_path: Path) -> None:
    out = io.StringIO()
    assert runner.run(oracle(tmp_path), runner.SUITES, out) == 0
    assert "48 passed, 0 failed" in out.getvalue()


def test_a_wrong_answer_fails_the_run(tmp_path: Path) -> None:
    out = io.StringIO()
    assert runner.run(oracle(tmp_path, "tampered"), runner.SUITES, out) == 1
    assert "FAIL signatures/tampered" in out.getvalue()


def test_a_suite_can_run_alone(tmp_path: Path) -> None:
    out = io.StringIO()
    assert runner.run(oracle(tmp_path), ["canonicalization"], out) == 0
    assert "6 passed, 0 failed" in out.getvalue()


def test_the_patch_applies_json_pointer_escapes() -> None:
    doc = {"a/b": [1, 2], "c~d": {"x": 1}}
    patched = runner.apply_patch(
        doc,
        [
            {"op": "add", "path": "/a~1b/-", "value": 3},
            {"op": "replace", "path": "/c~0d/x", "value": 2},
            {"op": "remove", "path": "/a~1b/0"},
        ],
    )
    assert patched == {"a/b": [2, 3], "c~d": {"x": 2}}
    assert doc == {"a/b": [1, 2], "c~d": {"x": 1}}


@pytest.mark.parametrize(
    "vector",
    [
        v
        for v in json.loads((VECTORS / "documents.json").read_text())["vectors"]
        if v["expect"]["valid"]
    ],
    ids=lambda v: v["id"],
)
def test_valid_documents_match_their_json_schema(vector: dict) -> None:
    if vector["kind"] == "card":
        name, document = (
            "card-extension",
            vector["document"]["capabilities"]["extensions"][0]["params"],
        )
    else:
        name, document = vector["kind"], vector["document"]
    schema = json.loads((SCHEMAS / f"{name}.schema.json").read_text())
    assert [e.message for e in Draft202012Validator(schema).iter_errors(document)] == []


def test_every_vector_has_an_id_description_and_expectation() -> None:
    for suite in runner.SUITES:
        ids = set()
        for vector in json.loads((VECTORS / f"{suite}.json").read_text())["vectors"]:
            assert vector["id"] not in ids
            ids.add(vector["id"])
            assert vector["description"] and vector["expect"]
