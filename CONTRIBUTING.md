# Contribuir / Contributing

[Español](#español) · [English](#english)

## Español

Para proponer una mejora, busca primero si existe una solicitud similar. Para reportar un error, incluye los pasos y la versión de **Ayuda → Acerca de CaptoTest**. Comunica las vulnerabilidades por el [canal privado](SECURITY.md).

1. Crea una rama desde `main`. Evita los envíos forzados a esa rama.
2. En Windows, instala Git, Python 3.10–3.12 y Poetry 1.8.5. Ejecuta `poetry install --with test,docs,build`.
3. Haz el cambio y ejecuta `poetry run pytest`. Si cambia el uso de la aplicación, actualiza ambas guías en `docs/manual` y [regenera la ayuda](docs/manual/es/index.md#compilar). El contenido de `docs/html` se genera desde esas fuentes.
4. Abre un pull request hacia `main`. Explica qué cambió y cómo lo probaste. Usa datos ficticios en los ejemplos y las capturas.

Preferimos **squash merge** cuando pasan las pruebas. La rama `distribucion` conserva el historial de empaquetado. Los cambios del manual en `main` actualizan GitHub Pages. Durante el desarrollo mantenemos la versión **1.0.0**. Al publicar o actualizar la etiqueta correspondiente, GitHub Actions prueba el ZIP y actualiza la descarga. Identifica cada compilación por su commit.

## English

Before proposing a change, check existing issues. For bugs, include reproduction steps and the version from **Help → About CaptoTest**. Report vulnerabilities through the [private channel](SECURITY.md).

1. Branch from `main`. Avoid force pushes to that branch.
2. On Windows, install Git, Python 3.10–3.12, and Poetry 1.8.5. Run `poetry install --with test,docs,build`.
3. Make your change and run `poetry run pytest`. For user-facing changes, update both guides in `docs/manual` and [rebuild the help](docs/manual/en/index.md#building-from-source). These sources generate `docs/html`.
4. Open a pull request against `main`. Explain the change and how you tested it. Use fictional data in examples and screenshots.

We prefer **squash merge** after checks pass. The `distribucion` branch preserves packaging history. Manual changes on `main` update GitHub Pages. During development the version stays at **1.0.0**. Pushing or updating the matching tag triggers GitHub Actions to test the ZIP and update the download. Identify each build by its commit.
