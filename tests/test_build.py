import json
from pathlib import Path

import pytest
from build import DIALECT, build
from jsonschema import Draft202012Validator

VALID = [
    ("core", "Money", {"amount": "1250.50", "currency": "USD"}),
    ("core", "Quantity", {"value": "3", "unit": "h"}),
    (
        "party",
        "Person",
        {
            "given_name": "Ada",
            "family_name": "Lovelace",
            "email": "ada@example.com",
            "phone": "+14155550100",
            "contact_points": [{"label": "Work", "email": "ada@work.example"}],
        },
    ),
    ("party", "Organization", {"name": "Analytical Engines", "country": "GB"}),
    (
        "marketing",
        "Lead",
        {
            "email": "ada@example.com",
            "status": "other",
            "status_source_label": "Warm",
            "created_at": "2026-12-09T14:30:00-08:00",
        },
    ),
    (
        "marketing",
        "Campaign",
        {
            "name": "Winter launch",
            "channel": "email",
            "budget": {"amount": "5000", "currency": "USD"},
        },
    ),
    (
        "marketing",
        "Consent",
        {
            "email": "ada@example.com",
            "purpose": "Marketing email",
            "status": "granted",
            "recorded_at": "2026-12-09T14:30:00Z",
        },
    ),
    (
        "marketing",
        "EngagementEvent",
        {"kind": "link_clicked", "occurred_at": "2026-12-09T14:30:00Z"},
    ),
    ("bizops", "Task", {"title": "Send the contract", "status": "to_do", "due_on": "2026-12-12"}),
    ("bizops", "Meeting", {"title": "Kickoff", "starts_at": "2026-12-10T09:00:00Z"}),
]

INVALID = [
    ("core", "Money", {"amount": 12.5, "currency": "USD"}, "an amount is a decimal string"),
    ("core", "Money", {"amount": "12.50", "currency": "usd"}, "a currency is an ISO 4217 code"),
    ("party", "Organization", {"country": "GB"}, "an organization needs a name"),
    ("marketing", "Lead", {"status": "warm"}, "a status outside the enum goes in the source label"),
    (
        "marketing",
        "Consent",
        {
            "email": "ada@example.com",
            "purpose": "x",
            "status": "granted",
            "recorded_at": "yesterday",
        },
        "a timestamp is RFC 3339",
    ),
    ("bizops", "Task", {"title": "x", "due_on": "2026-12-12T09:00:00Z"}, "a due day has no time"),
    (
        "bizops",
        "Meeting",
        {"title": "x", "starts_at": "2026-12-10T09:00:00Z", "room": "4"},
        "a term rejects fields it doesn't define",
    ),
]


@pytest.fixture(scope="module")
def out(tmp_path_factory) -> Path:
    target = tmp_path_factory.mktemp("dist")
    build(target)
    return target


def validator(out: Path, vocabulary: str, cls: str) -> Draft202012Validator:
    schema = json.loads((out / "jsonschema" / f"{vocabulary}-1.0.schema.json").read_text())
    return Draft202012Validator(
        {"$schema": DIALECT, "$defs": schema["$defs"], "$ref": f"#/$defs/{cls}"}
    )


@pytest.mark.parametrize(("vocabulary", "cls", "record"), VALID)
def test_valid_records_pass(out: Path, vocabulary: str, cls: str, record: dict) -> None:
    errors = [e.message for e in validator(out, vocabulary, cls).iter_errors(record)]
    assert errors == []


@pytest.mark.parametrize(("vocabulary", "cls", "record", "why"), INVALID)
def test_invalid_records_fail(out: Path, vocabulary: str, cls: str, record: dict, why: str) -> None:
    assert list(validator(out, vocabulary, cls).iter_errors(record)), why


def test_every_schema_is_2020_12_with_a_stable_id(out: Path) -> None:
    for path in (out / "jsonschema").glob("*.schema.json"):
        schema = json.loads(path.read_text())
        assert schema["$schema"] == DIALECT
        name, version = path.name.removesuffix(".schema.json").rsplit("-", 1)
        assert (
            schema["$id"]
            == f"https://interchange.lithoscloud.com/vocab/{name}/{version}/schema.json"
        )


def test_every_term_has_a_definition_level_and_range(out: Path) -> None:
    index = json.loads((out / "terms.json").read_text())
    for vocabulary in index:
        for term in vocabulary["terms"]:
            assert term["definition"], term["term"]
            assert term["uri"].startswith(f"{vocabulary['uri']}#")
            for slot in term.get("slots", []):
                assert slot["definition"], slot["term"]
                assert slot["level"] in {"required", "recommended", "optional"}
                assert slot["range"], slot["term"]


def test_term_uris_follow_the_contract_form(out: Path) -> None:
    index = json.loads((out / "terms.json").read_text())
    terms = {slot["term"] for v in index for t in v["terms"] for slot in t.get("slots", [])}
    assert "party@1.0#ContactPoint.email" in terms
    assert "marketing@1.0#Lead.status" in terms


def test_typescript_and_pydantic_are_generated(out: Path) -> None:
    assert "export interface Lead" in (out / "typescript" / "marketing-1.0.ts").read_text()
    assert "class Lead(" in (out / "pydantic" / "marketing_1_0.py").read_text()
