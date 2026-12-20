"""Web estática: `python -m calu site _site`.

Escribe los ICS, el JSON y el CSV de `export.build` y, encima, `index.html` con una ficha por
universidad: un resumen por semestre (clases o periodo hábil, exámenes ordinarios y
extraordinarios), la lista completa de fechas con la página del PDF de donde salen, las notas y
las fuentes con su sha256, y botones para suscribirse (`webcal://`, Google Calendar y descarga).
Todo sale en el HTML sin JS; `app.js` solo filtra por comunidad y universidad y atenúa lo pasado.
"""
from __future__ import annotations

import datetime as dt
import html
from pathlib import Path
from urllib.parse import quote

from .data import University, load_all
from .export import DISCLAIMER, TYPE_LABELS, build, sorted_events

SITE = "https://jesusborobia3.github.io/calendario-universitario-es/"
REPO = "https://github.com/jesusborobia3/calendario-universitario-es"
REGIONS = {
    "ES-AN": "Andalucía", "ES-AR": "Aragón", "ES-AS": "Asturias", "ES-IB": "Illes Balears",
    "ES-CN": "Canarias", "ES-CB": "Cantabria", "ES-CL": "Castilla y León",
    "ES-CM": "Castilla-La Mancha", "ES-CT": "Cataluña", "ES-VC": "Comunitat Valenciana",
    "ES-EX": "Extremadura", "ES-GA": "Galicia", "ES-MD": "Comunidad de Madrid",
    "ES-MC": "Región de Murcia", "ES-NC": "Navarra", "ES-PV": "País Vasco", "ES-RI": "La Rioja",
    "ES-CE": "Ceuta", "ES-ML": "Melilla",
}
PROGRAM_NAMES = {"grado": "grado", "master": "máster"}
MONTHS = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
WEEKDAYS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")

e = html.escape


def fmt(d: dt.date) -> str:
    return f"{WEEKDAYS[d.weekday()]} {d.day} {MONTHS[d.month - 1]} {d.year}"


def fmt_range(a: dt.date, b: dt.date) -> str:
    return fmt(a) if a == b else f"{fmt(a)} – {fmt(b)}"


def webcal(rel: str) -> str:
    return "webcal://" + SITE.removeprefix("https://") + rel


def gcal(rel: str) -> str:
    return "https://calendar.google.com/calendar/r?cid=" + quote(webcal(rel), safe="")


def subscribe_links(rel: str) -> str:
    return (f'<p class="sub">Suscribirse: '
            f'<a href="{e(webcal(rel))}">webcal</a> · '
            f'<a href="{e(gcal(rel))}" rel="noopener">Google Calendar</a> · '
            f'<a href="{e(rel)}" download>descargar .ics</a></p>')


def _ranges(u: University, type_: str, sem: int | None) -> str:
    evs = [x for x in sorted_events(u) if x.type == type_ and (sem is None or x.semester == sem)]
    return "<br>".join(fmt_range(x.start, x.end) for x in evs) or "—"


def summary(u: University) -> str:
    """Tabla corta: una fila por semestre con clases (o periodo hábil) y exámenes."""
    kind = "clases" if any(x.type == "clases" for x in u.events) else "semestre"
    head = "Clases" if kind == "clases" else "Periodo hábil (clases según el centro)"
    rows = []
    for sem in (1, 2):
        extra = [x for x in u.events if x.type == "examenes_extraordinaria" and x.semester == sem]
        rows.append(f"<tr><td>{sem}.º</td><td class='d'>{_ranges(u, kind, sem)}</td>"
                    f"<td class='d'>{_ranges(u, 'examenes_ordinaria', sem)}</td>"
                    f"<td class='d'>{'<br>'.join(fmt_range(x.start, x.end) for x in sorted(extra, key=lambda x: x.start)) or '—'}</td></tr>")
    loose = [x for x in u.events if x.type == "examenes_extraordinaria" and x.semester is None]
    out = ['<table class="course"><thead><tr><th>Semestre</th>'
           f'<th>{e(head)}</th><th>Ordinaria</th><th>Extraordinaria</th></tr></thead><tbody>',
           *rows, "</tbody></table>"]
    if loose:
        out.append("<p class='small'>Otras convocatorias extraordinarias: "
                   + "; ".join(f"{e(x.name)} ({fmt_range(x.start, x.end)})"
                               for x in sorted(loose, key=lambda x: x.start)) + "</p>")
    fin = [x for x in u.events if x.type == "fin_curso"]
    if fin:
        out.append(f"<p class='small'>Fin de curso: {fmt(fin[0].start)}.</p>")
    return "\n".join(out)


def uni_card(u: University) -> str:
    progs = ", ".join(PROGRAM_NAMES[p] for p in u.programs)
    region = REGIONS.get(u.region, u.region)
    out = [f'<section class="uni" id="{e(u.id)}" data-id="{e(u.id)}" data-region="{e(u.region)}">',
           f'<h2>{e(u.name)} ({e(u.short)}) <a class="anchor" href="#{e(u.id)}">#</a></h2>',
           f'<p class="small">{e(region)} · {e(progs)}</p>',
           subscribe_links(f"ics/{u.id}.ics"),
           summary(u),
           "<details><summary>Todas las fechas</summary>",
           '<table class="events"><thead><tr><th>Fechas</th><th>Qué</th><th>Dónde lo dice</th>'
           "</tr></thead><tbody>"]
    for x in sorted_events(u):
        src = u.sources[x.source]
        ref = e(x.ref) if x.ref else e(x.source)
        out.append(f'<tr data-end="{x.end.isoformat()}"><td class="d">{fmt_range(x.start, x.end)}</td>'
                   f'<td><span class="tag {x.type}">{e(TYPE_LABELS[x.type])}</span> {e(x.name)}</td>'
                   f'<td><a href="{e(src["url"])}" rel="noopener">{ref}</a></td></tr>')
    out.append("</tbody></table></details>")
    if u.notes:
        out.append("<details><summary>Notas</summary><ul>")
        out.extend(f"<li>{e(n)}</li>" for n in u.notes)
        out.append("</ul></details>")
    out.append('<details><summary>Fuentes</summary><ul class="small">')
    for key, s in u.sources.items():
        out.append(f'<li><b>{e(key)}</b>: <a href="{e(s["url"])}" rel="noopener">{e(s["title"])}</a>'
                   f" · publicado el {e(str(s['published']))}"
                   f" · SHA-256 <code>{e(str(s['sha256'])[:12])}…</code></li>")
    out.append("</ul></details></section>")
    return "\n".join(out)


def render(unis: list[University], built: dt.date) -> str:
    course = unis[0].course
    regions = sorted({u.region for u in unis}, key=lambda r: REGIONS.get(r, r))
    reg_opts = "\n".join(f'<option value="{e(r)}">{e(REGIONS.get(r, r))}</option>' for r in regions)
    uni_opts = "\n".join(f'<option value="{e(u.id)}">{e(u.short)} · {e(u.name)}</option>' for u in unis)
    cards = "\n".join(uni_card(u) for u in unis)
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Calendario académico {course} de las universidades españolas en ICS</title>
<meta name="description" content="Calendario académico {course} de {len(unis)} universidades españolas (clases, exámenes y periodos no lectivos) para suscribirse en Google Calendar, Outlook o el móvil, con el PDF oficial de cada fecha.">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header>
<h1>Calendario académico {course}</h1>
<p>Las fechas generales de {len(unis)} universidades (clases, exámenes y periodos no lectivos) en un calendario al que te suscribes una vez. Cada fecha sale del PDF oficial que aprobó la universidad, enlazado con la página o el apartado.</p>
<p class="warn">{e(DISCLAIMER)}</p>
</header>
<nav class="row">
<label>Comunidad <select id="region"><option value="">Todas</option>
{reg_opts}
</select></label>
<label>Universidad <select id="uni"><option value="">Todas</option>
{uni_opts}
</select></label>
</nav>
<p class="small">«webcal» abre la app de calendario del sistema (iPhone, Mac, Outlook); «Google Calendar» la añade a tu cuenta. Si se corrige una fecha, la suscripción se actualiza sola.</p>
<main>
{cards}
</main>
<section id="falta">
<h2>¿No está la tuya?</h2>
<p>Solo entran universidades con un calendario general publicado en PDF. Algunas (UMA, UAB, UPV/EHU) solo lo publican por facultad. Si tienes el PDF general de la tuya, <a href="{REPO}/issues/new">abre una issue</a> con el enlace o copia <code>data/uv.yaml</code> y manda una PR.</p>
</section>
<section>
<h2>Datos</h2>
<ul>
<li><a href="universidades.json">universidades.json</a>: universidades, eventos, notas y fuentes.</li>
<li><a href="eventos.csv">eventos.csv</a>: una fila por evento.</li>
</ul>
</section>
<footer>
<p>Generado el {built.isoformat()} · <a href="{REPO}">código y datos</a> (MIT) · ¿Una fecha mal? <a href="{REPO}/issues/new">Abre una issue</a> con el PDF.</p>
</footer>
<script src="app.js"></script>
</body>
</html>
"""


APP_JS = """// Filtra por comunidad y universidad y atenúa lo que ya ha pasado. Sin JS se ve todo.
(function () {
  var regSel = document.getElementById('region');
  var uniSel = document.getElementById('uni');
  var today = new Date().toISOString().slice(0, 10);
  document.querySelectorAll('tr[data-end]').forEach(function (tr) {
    if (tr.getAttribute('data-end') < today) tr.classList.add('past');
  });
  function apply() {
    var r = regSel.value, u = uniSel.value;
    document.querySelectorAll('section.uni').forEach(function (sec) {
      sec.hidden = (!!r && sec.getAttribute('data-region') !== r) ||
                   (!!u && sec.getAttribute('data-id') !== u);
    });
    var q = [];
    if (r) q.push('c=' + r);
    if (u) q.push('u=' + u);
    history.replaceState(null, '', q.length ? '?' + q.join('&') : location.pathname);
  }
  var p = new URLSearchParams(location.search);
  var hash = location.hash.slice(1);
  if (p.get('c')) regSel.value = p.get('c');
  if (p.get('u')) uniSel.value = p.get('u'); else if (hash && document.getElementById(hash)) uniSel.value = hash;
  regSel.addEventListener('change', apply);
  uniSel.addEventListener('change', apply);
  apply();
})();
"""

STYLE = """:root { --fg: #1b1b1b; --muted: #5c5c5c; --line: #ddd; --accent: #0b5cad; --warn: #fff4d6; }
* { box-sizing: border-box; }
body { font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; color: var(--fg); margin: 0 auto; max-width: 980px; padding: 1rem; }
h1 { margin-bottom: .2rem; }
h2 { border-bottom: 1px solid var(--line); padding-bottom: .2rem; margin-top: 2rem; }
a { color: var(--accent); }
a.anchor { font-size: .8em; text-decoration: none; color: var(--muted); }
.warn { background: var(--warn); padding: .5rem .75rem; border-radius: 4px; }
.row { display: flex; flex-wrap: wrap; gap: 1rem; margin: .5rem 0; position: sticky; top: 0; background: #fff; padding: .4rem 0; }
label { display: flex; flex-direction: column; font-size: .9rem; gap: .2rem; }
select { font: inherit; padding: .25rem .4rem; }
table { border-collapse: collapse; width: 100%; margin: .5rem 0; }
th, td { text-align: left; padding: .3rem .4rem; border-bottom: 1px solid var(--line); vertical-align: top; }
td.d { white-space: nowrap; font-variant-numeric: tabular-nums; }
tr.past { color: var(--muted); }
.tag { font-size: .8rem; padding: 0 .3rem; border-radius: 3px; background: #eee; }
.tag.examenes_ordinaria, .tag.examenes_extraordinaria { background: #f6e0e0; }
.tag.vacaciones, .tag.no_lectivo, .tag.festivo { background: #d9f2dd; }
.tag.clases, .tag.semestre { background: #e3e9f7; }
.sub { margin: .3rem 0; }
details { margin: .3rem 0; }
.small { font-size: .85rem; color: var(--muted); }
footer { margin-top: 2rem; color: var(--muted); font-size: .9rem; }
@media (max-width: 640px) { td.d { white-space: normal; } table { font-size: .85rem; } th, td { padding: .25rem; overflow-wrap: anywhere; } }
"""


def build_site(out: Path, unis: list[University] | None = None,
               built: dt.date | None = None) -> list[Path]:
    unis = unis if unis is not None else load_all()
    files = build(unis, out)
    for name, text in (("index.html", render(unis, built or dt.date.today())),
                       ("app.js", APP_JS), ("style.css", STYLE), (".nojekyll", "")):
        p = out / name
        p.write_text(text, encoding="utf-8")
        files.append(p)
    return files
