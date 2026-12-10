# calendario-universitario-es

El calendario académico 2026-2027 de las universidades españolas en ICS, JSON y CSV: clases de cada cuatrimestre, ventanas de exámenes (ordinaria y extraordinaria), periodos no lectivos y fin de curso.

**Web:** https://jesusborobia3.github.io/calendario-universitario-es/ (una ficha por universidad con suscripción `webcal`, Google Calendar o descarga del `.ics`).

Cada fecha sale del PDF oficial que aprueba la universidad, con su enlace y el sha256 del archivo que se leyó. Las universidades lo publican solo en PDF; aquí está en un formato que puedes suscribir en Google Calendar, Outlook o el móvil.

**Ojo:** es el calendario general. Si la universidad deja las clases a cada centro (como la UCA), solo verás el semestre como periodo hábil (`semestre`), sin clases ni exámenes ordinarios. Muchas facultades fijan sus propias fechas de examen y su fiesta de centro. Si no coinciden, manda el de tu facultad.

## Universidades

| Universidad | Programas | Fuente |
|---|---|---|
| Universitat de València (UV) | grado y máster | [PDF](https://www.uv.es/graus/calendaris/calendari-academic-26-27.pdf) |
| Universidad de Alcalá (UAH) | grado | [PDF](https://www.uah.es/export/shared/es/admision-y-ayudas/.galleries/Descargas-Matricula/Calendario-Academico_2026-2027.pdf) |
| Universidad de Granada (UGR) | grado | [PDF](https://secretariageneral.ugr.es/sites/webugr/secretariageneral/public/ficheros/puntoCGh_calendarioacademico2627.pdf) |
| Universidad de Cádiz (UCA) | grado (semestres y periodos inhábiles; clases y exámenes, según el centro) | [PDF](https://secretariageneral.uca.es/wp-content/uploads/2026/06/Calendario_academico_26-27_version_actualizada_26mayo2026.pdf) |
| Universidad de Sevilla (US) | grado (caso general) | [BOUS 12/2026](https://www.us.es/sites/default/files/secretaria-general/bous/files/2026_12_03Acuerdo10.3CG2026.04.14_firmado_0.pdf) |
| Universitat de Barcelona (UB) | grado (calendario marco: semestres y evaluación única; la reevaluación, según el centro) | [PDF](https://www.ub.edu/acad/noracad/calendarimarc2627.pdf) |
| Universidad Complutense de Madrid (UCM) | grado (calendario de organización docente; festivos, aparte) | [BOUC n.º 5/2026](https://bouc.ucm.es/completos/2026/5.pdf) |
| Universitat Politècnica de València (UPV) | grado (semestres con la evaluación dentro; fechas del Campus de Vera) | [PDF](https://www.upv.es/entidades/SESTU/ciclos/U0991041.pdf) |
| Universidad de Valladolid (UVa) | grado (solo cuatrimestres; exámenes y no lectivos, según el centro) | [Tablón de la sede](https://portal.sede.uva.es/documento-tablon/c286a9ab-fee8-4feb-8f9d-08f8ddfea94f) |

¿Falta la tuya? Copia `data/uv.yaml`, cambia las fechas por las del PDF oficial y abre una PR. El validador exige la URL https del PDF, la fecha de publicación y su sha256 (`sha256sum archivo.pdf`).

## Uso

```sh
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m calu validate   # comprueba los YAML
.venv/bin/python -m calu build      # genera dist/ics/<id>.ics, dist/universidades.json y dist/eventos.csv
.venv/bin/python -m calu site _site   # la web: index.html + ICS + JSON + CSV
.venv/bin/python -m calu links        # descarga cada fuente y compara el sha256 (estado en data/links.json)
.venv/bin/python -m pytest
```

## Automatización

- `ci.yml`: en cada PR valida los YAML, pasa los tests y genera la web.
- `pages.yml`: en cada push a `main` publica la web en GitHub Pages.
- `links.yml`: los viernes descarga cada PDF oficial. Si cambia su hash (una corrección, un anexo nuevo) o una fuente cae dos semanas seguidas, abre una issue `source-check` para releer las fechas.

## Licencia

Código MIT. Los datos son hechos tomados de documentos públicos de cada universidad; el enlace a la fuente va en cada evento.
