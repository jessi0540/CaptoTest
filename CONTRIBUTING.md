# Contribuir / Contributing

[Español](#español) | [English](#english)

## Español

Gracias por ayudar. Busca un issue existente o abre una propuesta antes de
cambios grandes. Para vulnerabilidades usa el [canal privado](SECURITY.md),
no un issue público.

1. Crea una rama corta desde `main`; no hagas force push a `main`.
2. En Windows instala Python 3.10–3.12 y Poetry 1.8.5. Ejecuta
   `poetry install --with test,docs,build` y `poetry run pytest`.
3. Para documentación y diagramas instala Java 17, Graphviz y PlantUML
   1.2024.8; define `PLANTUML_JAR` y ejecuta
   `poetry run python scripts\build_docs.py`.
4. Abre un pull request hacia `main`, explica el cambio y las pruebas. No
   incluyas perfiles reales, credenciales, grabaciones ni evidencias privadas.

La integración preferida es **squash merge** tras pasar los checks. La
mantenedora puede integrar sus propios cambios sin exigir una revisión externa
imposible; las revisiones adicionales son bienvenidas. `distribucion` conserva
el historial de preparación de paquetes y no sustituye a `main`. Las releases
solo se actualizan de forma explícita.

## English

Thank you for helping. Look for an existing issue or open a proposal before a
large change. Report vulnerabilities through the [private channel](SECURITY.md),
not a public issue.

1. Create a short-lived branch from `main`; do not force-push to `main`.
2. On Windows install Python 3.10–3.12 and Poetry 1.8.5. Run
   `poetry install --with test,docs,build` and `poetry run pytest`.
3. For docs and diagrams install Java 17, Graphviz, and PlantUML 1.2024.8;
   set `PLANTUML_JAR` and run `poetry run python scripts\build_docs.py`.
4. Open a pull request against `main` describing the change and tests. Do not
   include real profiles, credentials, recordings, or private evidence.

The preferred integration method is **squash merge** after checks pass. The
maintainer can merge her own changes without requiring an unavailable external
review; additional reviews are welcome. `distribucion` preserves the history
of package preparation and does not replace `main`. Releases are updated only
explicitly.
