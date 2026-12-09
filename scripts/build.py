import json
import logging
import shutil
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from linkml.generators.jsonschemagen import JsonSchemaGenerator
from linkml.generators.pydanticgen import PydanticGenerator
from linkml.generators.typescriptgen import TypescriptGenerator
from vocab import ROOT, Vocabulary, level, vocabularies

DIALECT = "https://json-schema.org/draft/2020-12/schema"

logging.getLogger("linkml.generators.typescriptgen").setLevel(logging.ERROR)


def json_schema(vocab: Vocabulary) -> dict:
    schema = json.loads(JsonSchemaGenerator(str(vocab.path), mergeimports=True).serialize())
    schema["$schema"] = DIALECT
    schema["$id"] = f"{vocab.id}/schema.json"
    Draft202012Validator.check_schema(schema)
    return schema


def terms(vocab: Vocabulary) -> list[dict]:
    view = vocab.view
    found: list[dict] = []
    for name, element in view.all_types(imports=False).items():
        found.append(
            {
                "term": vocab.term(name),
                "uri": vocab.uri(name),
                "kind": "type",
                "definition": element.description,
                "base": element.typeof,
                "pattern": element.pattern,
            }
        )
    for name, element in view.all_classes(imports=False).items():
        slots = []
        for slot_name in view.class_slots(name):
            slot = view.induced_slot(slot_name, name)
            slots.append(
                {
                    "term": vocab.term(name, slot_name),
                    "uri": vocab.uri(name, slot_name),
                    "definition": slot.description,
                    "level": level(slot),
                    "range": slot.range,
                    "multivalued": bool(slot.multivalued),
                }
            )
        found.append(
            {
                "term": vocab.term(name),
                "uri": vocab.uri(name),
                "kind": "class",
                "definition": element.description,
                "slots": slots,
            }
        )
    for name, element in view.all_enums(imports=False).items():
        found.append(
            {
                "term": vocab.term(name),
                "uri": vocab.uri(name),
                "kind": "enum",
                "definition": element.description,
                "values": [
                    {"value": key, "definition": value.description}
                    for key, value in element.permissible_values.items()
                ],
            }
        )
    return found


def build(out: Path) -> list[dict]:
    if out.exists():
        shutil.rmtree(out)
    for kind in ("jsonschema", "typescript", "pydantic"):
        (out / kind).mkdir(parents=True)
    index = []
    for vocab in vocabularies():
        stem = f"{vocab.name}-{vocab.version}"
        schema = json_schema(vocab)
        (out / "jsonschema" / f"{stem}.schema.json").write_text(json.dumps(schema, indent=2) + "\n")
        (out / "typescript" / f"{stem}.ts").write_text(
            TypescriptGenerator(str(vocab.path)).serialize()
        )
        (out / "pydantic" / f"{vocab.name}_{vocab.version.replace('.', '_')}.py").write_text(
            PydanticGenerator(str(vocab.path)).serialize()
        )
        index.append(
            {
                "vocabulary": vocab.name,
                "version": vocab.version,
                "uri": vocab.id,
                "title": vocab.view.schema.title,
                "definition": vocab.view.schema.description,
                "schema": schema["$id"],
                "terms": terms(vocab),
            }
        )
    (out / "terms.json").write_text(json.dumps(index, indent=2) + "\n")
    return index


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
    built = build(out)
    count = sum(len(v["terms"]) for v in built)
    print(f"Built {len(built)} vocabularies and {count} terms into {out}")
