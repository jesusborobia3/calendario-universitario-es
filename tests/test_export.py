import csv
import io
import json

from icalendar import Calendar

from calu.data import load_all
from calu.export import build, fold, to_csv, to_ics


def test_ics_parses_and_matches_events():
    for u in load_all():
        text = to_ics(u)
        cal = Calendar.from_ical(text)
        evs = [c for c in cal.walk() if c.name == "VEVENT"]
        assert len(evs) == len(u.events)
        uids = [str(e["UID"]) for e in evs]
        assert len(uids) == len(set(uids))
        for line in text.split("\r\n"):
            assert len(line.encode("utf-8")) <= 75


def test_ics_dtend_exclusive():
    uv = {u.id: u for u in load_all()}["uv"]
    cal = Calendar.from_ical(to_ics(uv))
    ev = next(c for c in cal.walk("VEVENT") if "segundo semestre (1" in str(c["SUMMARY"]))
    assert ev["DTSTART"].dt.isoformat() == "2027-05-24"
    assert ev["DTEND"].dt.isoformat() == "2027-06-12"


def test_deterministic(tmp_path):
    unis = load_all()
    a, b = tmp_path / "a", tmp_path / "b"
    build(unis, a)
    build(unis, b)
    for p in a.rglob("*"):
        if p.is_file():
            assert p.read_bytes() == (b / p.relative_to(a)).read_bytes()


def test_json_and_csv(tmp_path):
    unis = load_all()
    build(unis, tmp_path)
    data = json.loads((tmp_path / "universidades.json").read_text(encoding="utf-8"))
    assert [d["id"] for d in data] == [u.id for u in unis]
    rows = list(csv.DictReader(io.StringIO(to_csv(unis))))
    assert len(rows) == sum(len(u.events) for u in unis)
    assert all(r["source_url"].startswith("https://") for r in rows)


def test_fold_utf8():
    s = "SUMMARY:" + "á" * 80
    for part in fold(s).split("\r\n"):
        assert len(part.encode("utf-8")) <= 75
