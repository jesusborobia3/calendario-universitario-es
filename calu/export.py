"""Exportadores deterministas: un ICS por universidad, `universidades.json` y `eventos.csv`.

DTSTAMP sale de la fecha de publicación más reciente de las fuentes, no del reloj, así que con
los mismos YAML sale el mismo byte a byte.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
from pathlib import Path

from .data import Event, University

PRODID = "-//calendario-universitario-es//ES"
UID_DOMAIN = "calendario-universitario-es"
DISCLAIMER = ("Calendario académico general de la universidad. Tu facultad puede fijar otras fechas: "
              "manda el calendario de tu centro.")
TYPE_LABELS = {
    "clases": "Clases",
    "semestre": "Semestre",
    "examenes_ordinaria": "Exámenes (ordinaria)",
    "examenes_extraordinaria": "Exámenes (extraordinaria)",
    "vacaciones": "Periodo no lectivo",
    "festivo": "Festivo",
    "no_lectivo": "Día no lectivo",
    "fin_curso": "Fin de curso",
}


def ics_escape(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n"))


def fold(line: str) -> str:
    """Pliega a 75 octetos (RFC 5545 3.1) sin partir caracteres UTF-8."""
    out, cur, size = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        limit = 75 if not out else 74
        if size + n > limit:
            out.append(cur)
            cur, size = "", 0
        cur += ch
        size += n
    out.append(cur)
    return "\r\n ".join(out)


def event_uid(u: University, e: Event) -> str:
    key = "|".join([u.id, u.course, e.type, e.start.isoformat(), e.end.isoformat(), e.name])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:20] + "@" + UID_DOMAIN


def stamp(u: University) -> str:
    pub = max(dt.date.fromisoformat(str(s["published"])) for s in u.sources.values())
    return pub.strftime("%Y%m%dT000000Z")


def sorted_events(u: University) -> list[Event]:
    return sorted(u.events, key=lambda e: (e.start, e.end, e.type, e.name))


def source_text(u: University, e: Event) -> str:
    s = u.sources[e.source]
    ref = f" ({e.ref})" if e.ref else ""
    return f"Fuente: {s['title']}{ref}. {s['url']}"


def to_ics(u: University) -> str:
    title = f"Calendario académico {u.course} · {u.short}"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:{PRODID}",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{ics_escape(title)}",
        f"X-WR-CALDESC:{ics_escape(DISCLAIMER)}",
        "X-WR-TIMEZONE:Europe/Madrid",
        "REFRESH-INTERVAL;VALUE=DURATION:P1D",
        "X-PUBLISHED-TTL:P1D",
    ]
    ts = stamp(u)
    for e in sorted_events(u):
        transp = "TRANSPARENT" if e.type in ("clases", "semestre", "vacaciones") else "OPAQUE"
        lines += [
            "BEGIN:VEVENT",
            f"UID:{event_uid(u, e)}",
            f"DTSTAMP:{ts}",
            f"DTSTART;VALUE=DATE:{e.start.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{(e.end + dt.timedelta(days=1)).strftime('%Y%m%d')}",
            f"SUMMARY:{ics_escape(f'{u.short}: {e.name}')}",
            f"DESCRIPTION:{ics_escape(source_text(u, e) + ' ' + DISCLAIMER)}",
            f"CATEGORIES:{ics_escape(TYPE_LABELS[e.type])}",
            f"TRANSP:{transp}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(l) for l in lines) + "\r\n"


def to_dict(u: University) -> dict:
    return {
        "id": u.id,
        "name": u.name,
        "short": u.short,
        "region": u.region,
        "course": u.course,
        "programs": u.programs,
        "notes": u.notes,
        "sources": {k: {**v, "published": str(v["published"])} for k, v in u.sources.items()},
        "events": [
            {"type": e.type, "start": e.start.isoformat(), "end": e.end.isoformat(),
             "semester": e.semester, "name": e.name, "source": e.source, "ref": e.ref}
            for e in sorted_events(u)
        ],
    }


CSV_HEADER = ["university", "course", "type", "semester", "start", "end", "name", "source_url"]


def to_csv(unis: list[University]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CSV_HEADER)
    for u in unis:
        for e in sorted_events(u):
            w.writerow([u.id, u.course, e.type, e.semester or "", e.start.isoformat(),
                        e.end.isoformat(), e.name, u.sources[e.source]["url"]])
    return buf.getvalue()


def build(unis: list[University], out: Path) -> list[Path]:
    (out / "ics").mkdir(parents=True, exist_ok=True)
    written = []
    for u in unis:
        p = out / "ics" / f"{u.id}.ics"
        p.write_bytes(to_ics(u).encode("utf-8"))
        written.append(p)
    p = out / "universidades.json"
    p.write_text(json.dumps([to_dict(u) for u in unis], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    written.append(p)
    p = out / "eventos.csv"
    p.write_text(to_csv(unis), encoding="utf-8")
    written.append(p)
    return written
