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
    (lambda r: r["events"].append(dict(r["events"][3])), "más de un"),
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


def test_semestre_en_lugar_de_clases():
    def as_sem(r):
        for e in r["events"]:
            if e["type"] == "clases":
                e["type"] = "semestre"
    parse(mod(as_sem))  # válido: cada semestre tiene su periodo hábil


def test_rejects_mezcla_clases_y_semestre():
    with pytest.raises(ValidationError, match="uno de los dos"):
        parse(mod(lambda r: r["events"][0].update(type="semestre")))


def test_ugr_key_dates():
    ugr = {u.id: u for u in load_all()}["ugr"]
    by = {(e.type, e.semester): e for e in ugr.events}
    assert by[("clases", 1)].start == dt.date(2026, 9, 14)
    assert by[("clases", 2)].end == dt.date(2027, 5, 31)
    assert by[("examenes_ordinaria", 2)].start == dt.date(2027, 6, 4)
    assert by[("examenes_extraordinaria", 1)].end == dt.date(2027, 2, 12)


def test_uca_sin_clases_generales():
    uca = {u.id: u for u in load_all()}["uca"]
    types = {e.type for e in uca.events}
    assert "clases" not in types and "examenes_ordinaria" not in types
    sem = sorted((e.start, e.end) for e in uca.events if e.type == "semestre")
    assert sem == [(dt.date(2026, 9, 21), dt.date(2027, 2, 7)), (dt.date(2027, 2, 8), dt.date(2027, 7, 31))]
    assert any("Anexo II" in n for n in uca.notes)


def test_us_key_dates_caso_general():
    us = {u.id: u for u in load_all()}["us"]
    by = {(e.type, e.semester): e for e in us.events}
    assert (by[("clases", 1)].start, by[("clases", 1)].end) == (dt.date(2026, 9, 7), dt.date(2026, 12, 18))
    assert (by[("clases", 2)].start, by[("clases", 2)].end) == (dt.date(2027, 1, 26), dt.date(2027, 5, 24))
    assert by[("examenes_ordinaria", 1)].end == dt.date(2027, 1, 25)
    assert by[("examenes_extraordinaria", 2)].end == dt.date(2027, 7, 10)
    assert not any(e.type == "fin_curso" for e in us.events)
    assert any("caso excepcional" in n for n in us.notes)


def test_ub_marco_sin_fin_de_curso():
    ub = {u.id: u for u in load_all()}["ub"]
    sem = sorted((e.start, e.end) for e in ub.events if e.type == "semestre")
    assert sem == [(dt.date(2026, 9, 14), dt.date(2027, 1, 29)), (dt.date(2027, 2, 1), dt.date(2027, 6, 30))]
    assert {e.start for e in ub.events if e.type == "examenes_ordinaria"} == {dt.date(2027, 1, 8), dt.date(2027, 6, 1)}
    assert not any(e.type == "fin_curso" for e in ub.events)


def test_fin_curso_opcional():
    raw = mod(lambda r: r["events"].pop(3))
    assert not any(e.type == "fin_curso" for e in parse(raw).events)


def test_ucm_examenes_partidos_por_navidad():
    ucm = {u.id: u for u in load_all()}["ucm"]
    ex1 = sorted((e.start, e.end) for e in ucm.events if e.type == "examenes_ordinaria" and e.semester == 1)
    assert ex1 == [(dt.date(2026, 12, 14), dt.date(2026, 12, 18)), (dt.date(2027, 1, 8), dt.date(2027, 1, 15))]
    navidad = next(e for e in ucm.events if e.name == "Vacaciones de Navidad")
    assert ex1[0][1] < navidad.start and navidad.end < ex1[1][0]
    clases = sorted((e.start, e.end) for e in ucm.events if e.type == "clases")
    assert clases == [(dt.date(2026, 9, 2), dt.date(2026, 12, 11)), (dt.date(2027, 1, 18), dt.date(2027, 5, 7))]


def test_upv_semestres_y_tercer_periodo_sin_agosto():
    upv = {u.id: u for u in load_all()}["upv"]
    sem = sorted((e.start, e.end) for e in upv.events if e.type == "semestre")
    assert sem == [(dt.date(2026, 9, 7), dt.date(2027, 1, 29)), (dt.date(2027, 2, 1), dt.date(2027, 6, 25))]
    extra = [e for e in upv.events if e.type == "examenes_extraordinaria"]
    assert not any(e.start.month == 8 or e.end.month == 8 for e in extra)
    assert [e.start for e in upv.events if e.type == "fin_curso"] == [dt.date(2027, 8, 31)]


def test_uva_solo_cuatrimestres():
    uva = {u.id: u for u in load_all()}["uva"]
    assert sorted((e.start, e.end) for e in uva.events) == [
        (dt.date(2026, 9, 7), dt.date(2027, 2, 5)), (dt.date(2027, 2, 8), dt.date(2027, 6, 25))]
    assert any("no lectivos" in n for n in uva.notes)
