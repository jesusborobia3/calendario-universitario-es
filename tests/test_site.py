import datetime as dt
import re
from html.parser import HTMLParser
from urllib.parse import unquote

from calu.data import load_all
from calu.links import classify, collect, report, run
from calu.site import REGIONS, build_site, gcal, render, summary, webcal

BUILT = dt.date(2026, 12, 9)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs, self.ids = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "href" in a:
            self.hrefs.append(a["href"])
        if "id" in a:
            self.ids.append(a["id"])


def test_site_builds_and_local_links_exist(tmp_path):
    build_site(tmp_path, built=BUILT)
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    p = Links()
    p.feed(html)
    local = [h for h in p.hrefs if not re.match(r"^(https?|webcal):|^#", h)]
    assert local, "sin enlaces locales"
    for h in local:
        assert (tmp_path / h).exists(), h
    for f in ("app.js", "style.css", ".nojekyll", "universidades.json", "eventos.csv"):
        assert (tmp_path / f).exists()


def test_every_university_has_card_and_subscriptions():
    unis = load_all()
    p = Links()
    p.feed(render(unis, BUILT))
    for u in unis:
        assert u.id in p.ids
        assert webcal(f"ics/{u.id}.ics") in p.hrefs
        assert gcal(f"ics/{u.id}.ics") in p.hrefs
        assert f"ics/{u.id}.ics" in p.hrefs


def test_every_source_is_linked_with_hash():
    unis = load_all()
    html = render(unis, BUILT)
    for u in unis:
        for s in u.sources.values():
            assert s["url"].replace("&", "&amp;") in html
            assert s["sha256"][:12] in html


def test_every_region_is_known():
    for u in load_all():
        assert u.region in REGIONS, u.region


def test_webcal_and_google():
    w = webcal("ics/uv.ics")
    assert w == "webcal://jesusborobia3.github.io/calendario-universitario-es/ics/uv.ics"
    g = gcal("ics/uv.ics")
    assert g.startswith("https://calendar.google.com/calendar/r?cid=")
    assert unquote(g.split("cid=", 1)[1]) == w


def test_summary_uses_semestre_when_no_classes():
    unis = {u.id: u for u in load_all()}
    assert "Periodo hábil" in summary(unis["uca"])
    assert "Periodo hábil" not in summary(unis["uv"])
    # la UCM parte los exámenes del 1.er semestre por Navidad: salen los dos tramos
    ucm = summary(unis["ucm"])
    assert "lun 14 dic 2026 – vie 18 dic 2026" in ucm and "vie 15 ene 2027" in ucm


def test_loose_extraordinary_listed():
    unis = {u.id: u for u in load_all()}
    assert "Tercera convocatoria" in summary(unis["us"])


def test_render_is_deterministic():
    unis = load_all()
    assert render(unis, BUILT) == render(unis, BUILT)


# ---------- comprobador de fuentes ----------

ENT = {"where": ["uv:calendario"], "sha256": "a" * 64}


def test_pdf_same_hash_is_ok():
    st, rec = classify("u", ENT, {"status": 200, "pdf": True, "sha256": "a" * 64}, {})
    assert st == "ok" and rec["fails"] == 0


def test_pdf_changed():
    st, rec = classify("u", ENT, {"status": 200, "pdf": True, "sha256": "b" * 64}, {})
    assert st == "pdf_changed" and rec["seen_sha256"] == "b" * 64


def test_one_failure_is_flaky_two_is_down_then_recovered():
    st1, r1 = classify("u", ENT, {"status": 500}, {})
    assert st1 == "flaky"
    st2, r2 = classify("u", ENT, {"status": 0, "error": "TimeoutError"}, r1)
    assert st2 == "down"
    st3, _ = classify("u", ENT, {"status": 200, "pdf": True, "sha256": "a" * 64}, r2)
    assert st3 == "recovered"


def test_blocked_not_reported():
    st, _ = classify("u", ENT, {"status": 403}, {})
    assert st == "blocked"
    assert report({"u": (st, {"where": ["x"], "status": 403})}) == ""


def test_report_lists_changes():
    res = run({"https://a/1.pdf": ENT}, {}, fetcher=lambda u: {"status": 200, "pdf": True, "sha256": "c" * 64},
              pause=0)
    text = report(res)
    assert "El PDF ha cambiado" in text and "uv:calendario" in text


def test_collect_covers_all_sources():
    unis = load_all()
    urls = collect(unis)
    assert sum(len(v["where"]) for v in urls.values()) == sum(len(u.sources) for u in unis)
    assert all(u.startswith("https://") for u in urls)
