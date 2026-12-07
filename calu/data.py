"""Carga y validación de `data/*.yaml` (un archivo por universidad).

Reglas (cada una tiene su test):
- cada evento cita una fuente declarada en el archivo;
- cada fuente es https, trae fecha de publicación y el sha256 del PDF que se leyó;
- los tipos de evento son conocidos y `end` >= `start`;
- las fechas caen dentro del curso (1-09 del primer año a 30-09 del segundo);
- `clases`, `semestre` y `examenes_ordinaria` llevan semestre (1 o 2) y cada semestre tiene
  `clases` o, si las fija cada centro, un periodo `semestre` (sin mezclar en la misma universidad);
- los periodos de clases no se solapan y los exámenes ordinarios de un semestre empiezan
  después de que empiecen sus clases;
- hay como mucho un `fin_curso` (algunos calendarios marco, como el de la UB o la US, no lo fijan).
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

TYPES = (
    "clases",
    "semestre",
    "examenes_ordinaria",
    "examenes_extraordinaria",
    "vacaciones",
    "festivo",
    "no_lectivo",
    "fin_curso",
)
SEMESTER_REQUIRED = ("clases", "semestre", "examenes_ordinaria")
PROGRAMS = ("grado", "master")


class ValidationError(Exception):
    pass


@dataclass
class Event:
    type: str
    start: dt.date
    end: dt.date
    name: str
    source: str
    ref: str = ""
    semester: int | None = None


@dataclass
class University:
    id: str
    name: str
    short: str
    region: str
    course: str
    programs: list[str]
    sources: dict
    events: list[Event]
    notes: list[str] = field(default_factory=list)
    path: Path | None = None

    @property
    def course_bounds(self) -> tuple[dt.date, dt.date]:
        y1, y2 = (int(x) for x in self.course.split("-"))
        return dt.date(y1, 9, 1), dt.date(y2, 9, 30)


def _date(v, where: str) -> dt.date:
    if isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError as exc:
        raise ValidationError(f"{where}: fecha no válida {v!r}") from exc


def parse(raw: dict, path: Path | None = None) -> University:
    where = str(path or raw.get("id", "?"))
    for key in ("id", "name", "short", "region", "course", "programs", "sources", "events"):
        if key not in raw:
            raise ValidationError(f"{where}: falta `{key}`")
    if not re.fullmatch(r"\d{4}-\d{4}", str(raw["course"])):
        raise ValidationError(f"{where}: curso no válido {raw['course']!r}")
    bad = [p for p in raw["programs"] if p not in PROGRAMS]
    if bad or not raw["programs"]:
        raise ValidationError(f"{where}: programas no válidos {raw['programs']!r}")
    sources = raw["sources"]
    for sid, s in sources.items():
        u = urlparse(str(s.get("url", "")))
        if u.scheme != "https" or not u.netloc:
            raise ValidationError(f"{where}: la fuente `{sid}` no es https")
        if not s.get("title"):
            raise ValidationError(f"{where}: la fuente `{sid}` no tiene título")
        _date(s.get("published"), f"{where}: fuente `{sid}`")
        if not re.fullmatch(r"[0-9a-f]{64}", str(s.get("sha256", ""))):
            raise ValidationError(f"{where}: la fuente `{sid}` no trae sha256")
    events = []
    for i, e in enumerate(raw["events"]):
        w = f"{where}: evento {i}"
        if e.get("type") not in TYPES:
            raise ValidationError(f"{w}: tipo desconocido {e.get('type')!r}")
        if e.get("source") not in sources:
            raise ValidationError(f"{w}: fuente no declarada {e.get('source')!r}")
        if not e.get("name"):
            raise ValidationError(f"{w}: sin nombre")
        start = _date(e.get("start"), w)
        end = _date(e.get("end", start), w)
        if end < start:
            raise ValidationError(f"{w}: termina antes de empezar")
        sem = e.get("semester")
        if e["type"] in SEMESTER_REQUIRED and sem not in (1, 2):
            raise ValidationError(f"{w}: `{e['type']}` necesita semestre 1 o 2")
        if sem is not None and sem not in (1, 2):
            raise ValidationError(f"{w}: semestre no válido {sem!r}")
        events.append(Event(e["type"], start, end, e["name"], e["source"], str(e.get("ref", "")), sem))
    uni = University(raw["id"], raw["name"], raw["short"], raw["region"], str(raw["course"]),
                     list(raw["programs"]), sources, events, list(raw.get("notes", [])), path)
    validate(uni)
    return uni


def validate(uni: University) -> None:
    lo, hi = uni.course_bounds
    for e in uni.events:
        if e.start < lo or e.end > hi:
            raise ValidationError(f"{uni.id}: «{e.name}» cae fuera del curso {uni.course}")
    kinds = {e.type for e in uni.events} & {"clases", "semestre"}
    if len(kinds) != 1:
        raise ValidationError(f"{uni.id}: usa `clases` o `semestre`, uno de los dos")
    kind = kinds.pop()
    clases = sorted((e for e in uni.events if e.type == kind), key=lambda e: e.start)
    if {e.semester for e in clases} != {1, 2}:
        raise ValidationError(f"{uni.id}: faltan las clases de algún semestre")
    for a, b in zip(clases, clases[1:]):
        if b.start <= a.end:
            raise ValidationError(f"{uni.id}: se solapan «{a.name}» y «{b.name}»")
    first_class = {s: min(e.start for e in clases if e.semester == s) for s in (1, 2)}
    for e in uni.events:
        if e.type == "examenes_ordinaria" and e.start <= first_class[e.semester]:
            raise ValidationError(f"{uni.id}: «{e.name}» empieza antes que las clases de su semestre")
    if sum(e.type == "fin_curso" for e in uni.events) > 1:
        raise ValidationError(f"{uni.id}: hay más de un `fin_curso`")


def load(path: Path) -> University:
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    uni = parse(raw, path)
    if uni.id != path.stem:
        raise ValidationError(f"{path}: el id ({uni.id}) no coincide con el nombre del archivo")
    return uni


def load_all(data_dir: Path = DATA) -> list[University]:
    unis = [load(p) for p in sorted(data_dir.glob("*.yaml"))]
    ids = [u.id for u in unis]
    if len(ids) != len(set(ids)):
        raise ValidationError("ids de universidad repetidos")
    return unis
