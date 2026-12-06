# CaptoTest

[Español](README.md) | **English** · By JEB

[![Windows CI](https://github.com/jessi0540/CaptoTest/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/jessi0540/CaptoTest/actions/workflows/windows.yml)

Screenshots and test evidence for QA teams. Record test cases, document bugs,
and generate reports on Windows.

[Download for Windows](https://github.com/jessi0540/CaptoTest/releases/latest) ·
[Documentation](https://jessi0540.github.io/CaptoTest/) ·
[Report a bug](https://github.com/jessi0540/CaptoTest/issues/new/choose)

![Real version 1.0.0 window, still labelled TestTrace](docs/manual/assets/release-app.png)

> **Rename in progress.** CaptoTest is the new public name. The current v1.0.0
> download still uses **TestTrace** in its interface, ZIP, user files, and
> commands. You do not need to rename them.

## Three ways to use it

1. **Screenshots:** take, save, browse, and compare standalone captures.
2. **Testing:** start a run, record evidence and findings, and create cases or
   defects.
3. **Documents:** generate Word, PDF, and HTML from a run; the current download
   can also create a blank Word document.

![Preview of a generated HTML report with fictional data](docs/manual/assets/report-preview.png)

[View the interactive sample report](https://jessi0540.github.io/CaptoTest/assets/demo-report.html) ·
[Sample Word](examples/TestTrace-reports/caso-renovacion.docx) ·
[Sample PDF](examples/TestTrace-reports/caso-renovacion.pdf)

## Install and get started

The distribution requires 64-bit Windows 10/11 and a monitor. A microphone is
optional; Python, Poetry, Java, and Word are not required to generate reports.
Internet is needed to download the ZIP; help and the Spanish and English voice
models are bundled.

1. Download `TestTrace-Windows.zip` from [Releases](https://github.com/jessi0540/CaptoTest/releases/latest).
2. Extract the **entire** ZIP and double-click `TestTrace.exe`.
3. Choose **Archivo → Probar mi primera captura** (try my first capture), enter
   a monitor number, and check the location shown. You can also open
   **Panel de capturas** (capture panel).
4. For test evidence, click **Iniciar ejecución** (start run), capture, and
   choose **Finalizar y revisar** (finish and review) to generate reports.

By default, captures are stored in `Documents\TestTrace\Capturas`, runs in
`Documents\TestTrace\Evidencias`, and settings in `%LOCALAPPDATA%\TestTrace`.
Change paths and options in **Configuración**. Voice processing is local and
audio is not saved; the microphone starts with the app and can be stopped.
Full English UI and CLI translation, global shortcuts, and in-app rebranding
are not in the release yet. Voice image editing in that release is experimental
and not guaranteed to work; use the manual editor. Physical desktop,
microphone, and multi-monitor testing remains pending.

The bundled CLI is available in PowerShell as `.\TestTrace-CLI.exe --help`.
See [installation, settings, and troubleshooting](https://jessi0540.github.io/CaptoTest/en/index.html).

## Development

On Windows install Git, Python 3.10–3.12, and Poetry 1.8.5. In PowerShell:

```powershell
git clone https://github.com/jessi0540/CaptoTest.git
cd CaptoTest
py -3.10 -m pip install --user poetry==1.8.5
poetry install
poetry run captotest
poetry run captotest --help
poetry install --with test,docs,build
poetry run pytest
```

Building the help and distribution also needs Java 17, Graphviz, and PlantUML
1.2024.8; see the [complete commands](https://jessi0540.github.io/CaptoTest/en/index.html#building-from-source).
`poetry run testtrace` remains available for existing scripts. `main` is the
integration base; releases describe what is available to
download. Unreleased improvements are not in the current ZIP. See
[contributing](CONTRIBUTING.md) and the [private security channel](SECURITY.md).

## License

[MIT](LICENSE). By JEB.
