from dataclasses import dataclass
from pathlib import Path

import yaml
from linkml_runtime.utils.schemaview import SchemaView

BASE = "https://interchange.lithoscloud.com"
ROOT = Path(__file__).resolve().parent.parent
VOCABULARY = ROOT / "vocabulary"
EXTENSIONS = ROOT / "extensions"


@dataclass
class Vocabulary:
    path: Path
    view: SchemaView
    raw: dict

    @property
    def name(self) -> str:
        return self.view.schema.name

    @property
    def version(self) -> str:
        return str(self.view.schema.version)

    @property
    def id(self) -> str:
        return f"{BASE}/vocab/{self.name}/{self.version}"

    def term(self, element: str, slot: str | None = None) -> str:
        return f"{self.name}@{self.version}#{element}" + (f".{slot}" if slot else "")

    def uri(self, element: str, slot: str | None = None) -> str:
        return f"{self.id}#{element}" + (f".{slot}" if slot else "")


def load(path: Path) -> Vocabulary:
    return Vocabulary(path=path, view=SchemaView(str(path)), raw=yaml.safe_load(path.read_text()))


def vocabularies(directory: Path = VOCABULARY) -> list[Vocabulary]:
    return [load(path) for path in sorted(directory.glob("*.yaml"))]


def extensions(directory: Path = EXTENSIONS) -> list[Vocabulary]:
    return [load(path) for path in sorted(directory.glob("*/*.yaml"))]


def level(slot) -> str:
    if slot.required:
        return "required"
    if slot.recommended:
        return "recommended"
    return "optional"
