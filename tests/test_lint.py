import shutil
from pathlib import Path

import pytest
import yaml
from lint import lint
from vocab import VOCABULARY, extensions, vocabularies


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    shutil.copytree(VOCABULARY, tmp_path / "vocabulary")
    (tmp_path / "extensions").mkdir()
    return tmp_path


def edit(path: Path, change) -> None:
    data = yaml.safe_load(path.read_text())
    change(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def run(workspace: Path) -> list[str]:
    return lint(vocabularies(workspace / "vocabulary"), extensions(workspace / "extensions"))


def write_extension(workspace: Path, folder: str, body: dict) -> None:
    target = workspace / "extensions" / folder
    target.mkdir(parents=True)
    (target / "ext.yaml").write_text(yaml.safe_dump(body, sort_keys=False))


def extension(name: str, classes: dict) -> dict:
    uri = f"https://interchange.lithoscloud.com/vocab/{name}/1.0"
    return {
        "id": uri,
        "name": name,
        "description": "An organization's own terms.",
        "version": "1.0",
        "license": "Apache-2.0",
        "prefixes": {"linkml": "https://w3id.org/linkml/", name: f"{uri}#"},
        "default_prefix": name,
        "imports": ["linkml:types", "../../vocabulary/core", "../../vocabulary/marketing"],
        "classes": classes,
    }


def test_the_published_vocabulary_follows_the_rules(workspace: Path) -> None:
    assert run(workspace) == []


def test_every_term_needs_a_definition(workspace: Path) -> None:
    edit(
        workspace / "vocabulary" / "marketing.yaml",
        lambda d: d["classes"]["Lead"].pop("description"),
    )
    edit(
        workspace / "vocabulary" / "marketing.yaml",
        lambda d: d["classes"]["Lead"]["attributes"]["email"].pop("description"),
    )
    problems = run(workspace)
    assert any("class Lead needs a description" in p for p in problems)
    assert any("Lead.email needs a description" in p for p in problems)


def test_every_slot_needs_an_explicit_range(workspace: Path) -> None:
    edit(
        workspace / "vocabulary" / "party.yaml",
        lambda d: d["classes"]["Person"]["attributes"]["job_title"].pop("range"),
    )
    assert any("Person.job_title needs an explicit range" in p for p in run(workspace))


def test_enums_stay_open(workspace: Path) -> None:
    edit(
        workspace / "vocabulary" / "marketing.yaml",
        lambda d: d["enums"]["LeadStatus"]["permissible_values"].pop("other"),
    )
    edit(
        workspace / "vocabulary" / "marketing.yaml",
        lambda d: d["classes"]["Lead"]["attributes"].pop("status_source_label"),
    )
    problems = run(workspace)
    assert any("enum LeadStatus must include other" in p for p in problems)
    assert any("Lead.status takes an enum, so it needs status_source_label" in p for p in problems)


def test_the_id_and_prefix_follow_the_version(workspace: Path) -> None:
    edit(workspace / "vocabulary" / "bizops.yaml", lambda d: d.update(version="1.1"))
    problems = run(workspace)
    assert any(
        "id must be https://interchange.lithoscloud.com/vocab/bizops/1.1" in p for p in problems
    )
    assert any("default prefix must map to" in p for p in problems)


def test_an_extension_may_add_terms(workspace: Path) -> None:
    write_extension(
        workspace,
        "org.acme",
        extension(
            "org.acme",
            {
                "TradeShowLead": {
                    "description": "A lead met at a trade show.",
                    "is_a": "Lead",
                    "attributes": {
                        "booth": {
                            "description": "The booth where they stopped.",
                            "range": "string",
                        },
                    },
                }
            },
        ),
    )
    assert run(workspace) == []


def test_an_extension_may_not_redefine_a_core_term(workspace: Path) -> None:
    write_extension(
        workspace,
        "org.acme",
        extension(
            "org.acme",
            {
                "Campaign": {
                    "description": "Acme's own campaign.",
                    "attributes": {"name": {"description": "Its name.", "range": "string"}},
                },
                "TradeShowLead": {
                    "description": "A lead met at a trade show.",
                    "is_a": "Lead",
                    "attributes": {
                        "email": {"description": "A different email.", "range": "string"}
                    },
                },
            },
        ),
    )
    problems = run(workspace)
    assert any("Campaign redefines the core term marketing@1.0#Campaign" in p for p in problems)
    assert any("TradeShowLead.email redefines a slot of Lead" in p for p in problems)


def test_an_extension_lives_under_its_organization(workspace: Path) -> None:
    write_extension(workspace, "org.acme", extension("acme", {}))
    assert any("an extension's name must be org.<org>" in p for p in run(workspace))


def test_a_published_version_is_frozen(workspace: Path) -> None:
    path = workspace / "vocabulary" / "party.yaml"
    before = path.read_text()
    edit(
        path,
        lambda d: d["classes"]["Person"]["attributes"]["job_title"].update(
            description="Their title."
        ),
    )
    found = lint(
        vocabularies(workspace / "vocabulary"),
        [],
        lambda p: ("v1.0.0", before) if p.name == "party.yaml" else None,
    )
    assert any("party@1.0 was published in v1.0.0 and can't change" in p for p in found)


def test_a_new_version_may_change(workspace: Path) -> None:
    path = workspace / "vocabulary" / "party.yaml"
    before = path.read_text()
    uri = "https://interchange.lithoscloud.com/vocab/party/1.1"

    def bump(d: dict) -> None:
        d.update(version="1.1", id=uri)
        d["prefixes"]["party"] = f"{uri}#"

    edit(path, bump)
    found = lint(
        vocabularies(workspace / "vocabulary"),
        [],
        lambda p: ("v1.0.0", before) if p.name == "party.yaml" else None,
    )
    assert found == []
