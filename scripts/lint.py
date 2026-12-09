import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import yaml
from vocab import BASE, ROOT, Vocabulary, extensions, vocabularies

VERSION = re.compile(r"^\d+\.\d+$")
CLASS_NAME = re.compile(r"^[A-Z][A-Za-z0-9]*$")
SNAKE = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")
EXTENSION_NAME = re.compile(r"^org\.[a-z0-9-]+(\.[a-z0-9-]+)*$")
OPEN_VALUES = ("unknown", "other")


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def check_schema(vocab: Vocabulary, problems: list[str]) -> None:
    where = rel(vocab.path)
    schema = vocab.view.schema
    if not VERSION.match(vocab.version):
        problems.append(f"{where}: version {vocab.version!r} must be MAJOR.MINOR, such as 1.0")
    if schema.id != vocab.id:
        problems.append(f"{where}: id must be {vocab.id}")
    prefix = vocab.raw.get("prefixes", {}).get(schema.default_prefix)
    if prefix != f"{vocab.id}#":
        problems.append(f"{where}: the default prefix must map to {vocab.id}#")
    if schema.license != "Apache-2.0":
        problems.append(f"{where}: license must be Apache-2.0")
    if not schema.description:
        problems.append(f"{where}: the vocabulary needs a description")


def check_elements(vocab: Vocabulary, problems: list[str]) -> None:
    where = rel(vocab.path)
    view = vocab.view
    enums = set(view.all_enums())
    for name, element in view.all_types(imports=False).items():
        if not element.description:
            problems.append(f"{where}: type {name} needs a description")
    for name, element in view.all_classes(imports=False).items():
        if not CLASS_NAME.match(name):
            problems.append(f"{where}: class {name} must be UpperCamelCase")
        if not element.description:
            problems.append(f"{where}: class {name} needs a description")
        if element.slot_usage:
            problems.append(f"{where}: class {name} uses slot_usage; declare attributes instead")
        attributes = vocab.raw.get("classes", {}).get(name, {}).get("attributes", {}) or {}
        for slot_name, slot in attributes.items():
            slot = slot or {}
            label = f"{name}.{slot_name}"
            if not SNAKE.match(slot_name):
                problems.append(f"{where}: {label} must be snake_case")
            if not slot.get("description"):
                problems.append(f"{where}: {label} needs a description")
            if not slot.get("range"):
                problems.append(f"{where}: {label} needs an explicit range")
            if slot.get("required") and slot.get("recommended"):
                problems.append(f"{where}: {label} is both required and recommended")
            if slot.get("range") in enums:
                sibling = attributes.get(f"{slot_name}_source_label") or {}
                if sibling.get("range") != "string":
                    problems.append(
                        f"{where}: {label} takes an enum, so it needs {slot_name}_source_label with range string"
                    )
    for name, element in view.all_enums(imports=False).items():
        if not element.description:
            problems.append(f"{where}: enum {name} needs a description")
        values = element.permissible_values
        for open_value in OPEN_VALUES:
            if open_value not in values:
                problems.append(f"{where}: enum {name} must include {open_value}")
        for key, value in values.items():
            if not SNAKE.match(key):
                problems.append(f"{where}: {name}.{key} must be snake_case")
            if not value.description:
                problems.append(f"{where}: {name}.{key} needs a description")


def core_names(core: list[Vocabulary]) -> dict[str, str]:
    names: dict[str, str] = {}
    for vocab in core:
        view = vocab.view
        for collection in (
            view.all_types(imports=False),
            view.all_classes(imports=False),
            view.all_enums(imports=False),
        ):
            for name in collection:
                names[name] = vocab.term(name)
    return names


def check_extension(vocab: Vocabulary, core: list[Vocabulary], problems: list[str]) -> None:
    where = rel(vocab.path)
    folder = vocab.path.parent.name
    if not EXTENSION_NAME.match(vocab.name):
        problems.append(f"{where}: an extension's name must be org.<org>, such as org.acme")
    elif vocab.name != folder and not vocab.name.startswith(f"{folder}."):
        problems.append(
            f"{where}: an extension in extensions/{folder}/ must be named {folder} or {folder}.<area>"
        )
    taken = core_names(core)
    view = vocab.view
    for collection in (
        view.all_types(imports=False),
        view.all_classes(imports=False),
        view.all_enums(imports=False),
    ):
        for name in collection:
            if name in taken:
                problems.append(
                    f"{where}: {name} redefines the core term {taken[name]}; extensions only add"
                )
    for name, element in view.all_classes(imports=False).items():
        if not element.is_a:
            continue
        inherited = set(view.class_slots(element.is_a))
        attributes = vocab.raw.get("classes", {}).get(name, {}).get("attributes", {}) or {}
        for slot_name in attributes:
            if slot_name in inherited:
                problems.append(
                    f"{where}: {name}.{slot_name} redefines a slot of {element.is_a}; extensions only add"
                )


Published = Callable[[Path], tuple[str, str] | None]


def published_in_latest_tag(path: Path) -> tuple[str, str] | None:
    tag = subprocess.run(
        ["git", "describe", "--tags", "--abbrev=0", "--match", "v*"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if tag.returncode != 0:
        return None
    name = tag.stdout.strip()
    shown = subprocess.run(
        ["git", "show", f"{name}:{rel(path)}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return (name, shown.stdout) if shown.returncode == 0 else None


def check_frozen(vocab: Vocabulary, published: Published, problems: list[str]) -> None:
    found = published(vocab.path)
    if found is None:
        return
    tag, before = found
    if (
        str(yaml.safe_load(before).get("version")) == vocab.version
        and before != vocab.path.read_text()
    ):
        problems.append(
            f"{rel(vocab.path)}: {vocab.name}@{vocab.version} was published in {tag} and can't change; "
            "raise its version"
        )


def lint(
    core: list[Vocabulary], added: list[Vocabulary], published: Published = lambda _: None
) -> list[str]:
    problems: list[str] = []
    for vocab in core:
        check_schema(vocab, problems)
        check_elements(vocab, problems)
        check_frozen(vocab, published, problems)
    for vocab in added:
        check_schema(vocab, problems)
        check_elements(vocab, problems)
        check_extension(vocab, core, problems)
    return problems


if __name__ == "__main__":
    problems = lint(vocabularies(), extensions(), published_in_latest_tag)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        sys.exit(1)
    print(f"The vocabulary follows the rules ({BASE}/vocab)")
