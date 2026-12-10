# Lanzamiento

- Repo: https://github.com/jesusborobia3/calendario-universitario-es
- Web: https://jesusborobia3.github.io/calendario-universitario-es/
- Pages: `build_type: workflow` (`pages.yml` en cada push a `main`).
- Topics: `calendario-academico`, `universidad`, `ics`, `icalendar`, `spain`, `open-data`.

## Good first issues

Cada una se cierra con una PR que añada un `data/<id>.yaml` copiado de `data/uv.yaml`, con las fechas del calendario **general** de la universidad (no el de una facultad) y la fuente oficial: URL https del PDF, fecha de publicación y `sha256sum` del archivo. `python -m calu validate` y `pytest` tienen que pasar.

1. **Universidad Autónoma de Madrid (UAM), grado.** El PDF que sale en los buscadores es el de máster; el enlace de grado daba 404 el 07-12.
2. **Universidad Politécnica de Madrid (UPM).** Sin buscar todavía. Debería estar en la web del Vicerrectorado de Estudiantes o en el BOUPM.
3. **Universidad del País Vasco (UPV/EHU).** Solo encontré calendarios por facultad. Si hay un calendario marco aprobado en Consejo de Gobierno, sirve con `semestre` como en la UCA.
4. **Universidad de Málaga (UMA).** Solo encontré calendarios de centro. Mirar el BOUMA o la Secretaría General.
5. **Universitat Autònoma de Barcelona (UAB).** Igual que la UMA: buscar el calendario marco aprobado en Consejo de Gobierno.
