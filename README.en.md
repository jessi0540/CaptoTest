# JEB TestTrace

*English. [Versión en español](README.md).*

A local tool for documenting software tests. **by JEB**

The app interface, voice commands, and reports are in Spanish; the documentation
is available in both languages.

[Download for Windows](https://github.com/jessi0540/TestTrace/releases/latest) · [HTML manual](https://jessi0540.github.io/TestTrace/) · [GitHub guide](docs/manual/en/index.md) · [MIT license](LICENSE)

To support the project: [contribute via PayPal](https://www.paypal.com/donate/?business=jessi0540%40gmail.com).

## What you need installed

| If you want to… | You need | You do not need |
|---|---|---|
| **Use TestTrace** (release ZIP) | 64-bit Windows 10/11, a monitor and, for dictation, a microphone | Python, Poetry, Java, or internet. The Spanish voice model is included |
| **Run it from source** | Windows 10/11, [Git](https://git-scm.com/download/win), Python 3.10–3.12, and Poetry 1.8.5 | Activating a virtual environment |
| **Rebuild the documentation** | The above plus Java and the PlantUML 1.2024.8 JAR | — |

## I want to use TestTrace

The project is still in development. The included interface and voice model
work in Spanish; complete English support, the screenshot editor, and cursor
and click highlighting are still planned.

### Choose a task

- **Ejecución de pruebas**. Record test cases, defects, and evidence, and export reports.
- **Modo captura**. Choose a monitor, preview the image, then save it as a PNG or discard it.
- **Crear documento**. Save a blank Word document (.docx) and open it for editing.

When a release is published, download `TestTrace-Windows.zip`, unzip it, and
double-click `TestTrace.exe`. From the **Archivo** menu, choose **Probar mi primera captura** ("Try my first
capture"), pick a monitor, and open the folder it shows. Python is not needed
for the distribution. You can also build the ZIP from source.

To record evidence, click **Iniciar ejecución** ("Start run"), type the name, and
use **Capturar pantalla** ("Capture screen"). Finish with **Finalizar y
revisar** ("Finish and review") to save notes or create Word, PDF, and an HTML
report with a capture viewer. Header and footer are set in **Configuración →
Reportes**, and the HTML report has a dark mode (`report_theme`). Unless you
choose another location, runs are saved in `Documents\TestTrace\Evidencias`;
each folder is named `Case name_2026-12-03_17-35-47` (name, date, and time with
seconds). Reports are named `Case name.docx`, `.pdf`, or `.html`. If two runs
start in the same second, a suffix is added to the folder without changing the
internal UUID. The Spanish voice model is bundled in the ZIP; nothing needs to
be configured or downloaded separately.

| What I say | What it does |
|---|---|
| "iniciar ejecución" | Opens the form; then say "caso de prueba" or "crear defecto", the name, and "guardar ejecución" |
| "captura" | Takes a screenshot; in guided mode opens the description field |
| "guardar descripción" / "omitir descripción" | Saves the note or closes the field without saving |
| "pausar" / "reanudar" | Pauses or continues the run |
| "finalizar" | Closes any pending description and opens the review |

The microphone starts when TestTrace opens. To change the phrases, click
**Editar comandos de voz (alias)** on the main screen; they are also under
**Configuración → Voz**. The bundled model recognizes Spanish.

## I want to run or modify it from source

`main` contains development work and `distribucion` keeps a snapshot for
preparing distributions. The Windows GitHub Actions build produces a
downloadable artifact but does not publish releases automatically.

Requires Windows, Python 3.10–3.12, and Poetry 1.8.5. From the repository root:

```powershell
py -3.10 -m pip install --user poetry==1.8.5
poetry --version
poetry install
poetry run testtrace
poetry run testtrace --help
poetry run testtrace tray
```

For example, `poetry run testtrace status` shows the active run. In the unzipped
package use `.\TestTrace-CLI.exe --help` for the CLI.

Optional groups and building on Windows:

```powershell
poetry install --with test,docs,build
poetry run pytest
$env:PLANTUML_JAR = 'C:\path\plantuml-1.2024.8.jar'
poetry run python scripts\build_docs.py
poetry run python scripts\download_voice_model.py
poetry run pyinstaller --noconfirm TestTrace.spec
Compress-Archive -Path dist\TestTrace-Windows\* -DestinationPath dist\TestTrace-Windows.zip
```

Building the docs requires Java and the local PlantUML JAR. The build downloads
the Vosk model and includes it in the ZIP together with the help and its
diagrams. Manual and diagram changes on `main` are built and published
automatically to [GitHub Pages](https://jessi0540.github.io/TestTrace/).
See [the manual](docs/html/en/index.html) for commands, the data
contract, and limitations. The docs have a dark mode (button at the bottom
right).

This version does not yet implement custom fields or global shortcuts.

Sample (fictional) reports: [case Word](examples/TestTrace-reports/caso-renovacion.docx),
[case PDF](examples/TestTrace-reports/caso-renovacion.pdf),
[defect Word](examples/TestTrace-reports/defecto-renovacion.docx), and
[defect PDF](examples/TestTrace-reports/defecto-renovacion.pdf).
