import copy
import datetime as dt

import pytest

from calu.data import ValidationError, load_all, parse

BASE = {
    "id": "x", "name": "Universidad X", "short": "UX", "region": "ES-MD", "course": "2026-2027",
    "programs": ["grado"],
    "sources": {"cal": {"title": "Calendario", "url": "https://x.es/cal.pdf",
                        "published": "2026-05-01", "sha256": "a" * 64}},
    "events": [
        {"type": "clases", "start": "2026-09-07", "end": "2026-12-18", "semester": 1, "name": "C1", "source": "cal"},
        {"type": "examenes_ordinaria", "start": "2027-01-08", "end": "2027-01-21", "semester": 1, "name": "E1", "source": "cal"},
        {"type": "clases", "start": "2027-01-25", "end": "2027-05-14", "semester": 2, "name": "C2", "source": "cal"},
        {"type": "fin_curso", "start": "2027-07-31", "name": "Fin", "source": "cal"},
    ],
}


def mod(fn):
    raw = copy.deepcopy(BASE)
    fn(raw)
    return raw


def test_base_ok():
    u = parse(copy.deepcopy(BASE))
    assert u.course_bounds == (dt.date(2026, 9, 1), dt.date(2027, 9, 30))


def test_real_data_loads():
    unis = load_all()
    assert {u.id for u in unis} >= {"uv", "uah"}
    for u in unis:
        assert u.events


@pytest.mark.parametrize("fn, msg", [
    (lambda r: r["sources"]["cal"].update(url="http://x.es/cal.pdf"), "https"),
    (lambda r: r["sources"]["cal"].pop("sha256"), "sha256"),
    (lambda r: r["sources"]["cal"].update(published="ayer"), "fecha"),
    (lambda r: r["events"][0].update(source="otra"), "no declarada"),
    (lambda r: r["events"][0].update(type="fiesta"), "tipo"),
    (lambda r: r["events"][0].pop("semester"), "semestre"),
    (lambda r: r["events"][0].update(end="2026-09-01"), "antes de empezar"),
    (lambda r: r["events"][3].update(start="2027-10-15"), "fuera del curso"),
    (lambda r: r["events"][2].update(start="2026-12-01"), "solapan"),
    (lambda r: r["events"].pop(2), "algún semestre"),
    (lambda r: r["events"][1].update(start="2026-09-01"), "antes que las clases"),
    (lambda r: r["events"].pop(3), "exactamente un"),
    (lambda r: r.update(programs=["doctorado"]), "programas"),
    (lambda r: r.update(course="26-27"), "curso"),
    (lambda r: r.pop("region"), "region"),
])
def test_rejects(fn, msg):
    with pytest.raises(ValidationError, match=msg):
        parse(mod(fn))


def test_uv_key_dates():
    uv = {u.id: u for u in load_all()}["uv"]
    by = {(e.type, e.semester): e for e in uv.events}
    assert by[("clases", 1)].start == dt.date(2026, 9, 14)
    assert by[("examenes_ordinaria", 1)].end == dt.date(2027, 1, 29)
    assert by[("examenes_extraordinaria", None)].start == dt.date(2027, 6, 14)


def test_uah_extraordinaria_por_cuatrimestre():
    uah = {u.id: u for u in load_all()}["uah"]
    ex = sorted(e.start for e in uah.events if e.type == "examenes_extraordinaria")
    assert ex == [dt.date(2027, 6, 10), dt.date(2027, 6, 24)]
