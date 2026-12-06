# CaptoTest Manual

*[Español](../es/index.md) | English.* **By JEB**

CaptoTest is a local tool for documenting software tests with screenshots,
voice-dictated notes, and reports that are ready to share. The app interface
and CLI are not yet fully translated into English.
The v1.0.0 release retains its previous name in its interface and files.
Features described as development features are not yet in that download.

## Contents

- [Quick start and installation](#getting-started)
- [Screenshots, cases, defects, and documents](#evidence-and-reports)
- [Sessions, evidence files, and reports](#data-contract)
- [Configuration and voice](#configuration)
- [Troubleshooting and FAQ](#troubleshooting-and-faq)
- [Development, architecture, and diagrams](#building-from-source)
- [Contributing](https://github.com/jessi0540/CaptoTest/blob/main/CONTRIBUTING.md)

## Getting started

1. Unzip `TestTrace-Windows.zip` and double-click `TestTrace.exe`. You do not
   need to install Python or Poetry.
2. From the **Archivo** menu, choose **Probar mi primera captura** ("Try my first capture"), enter a monitor
   number, and open the folder it shows. This is a sample capture that does not
   belong to a run. It is saved under
   `Documents\TestTrace\Evidencias\Capturas de prueba` unless you configured
   another folder.
3. Click **Iniciar ejecución** ("Start run"), choose test case, defect, or
   general document, and type the name. A general document does not require a
   test result and also supports the configurable footer.
4. Use **Capturar pantalla** ("Capture screen") or **Marcar hallazgo** ("Mark
   finding") as many times as needed.
5. Click **Finalizar y revisar** ("Finish and review"), edit the notes, choose the
   result, and create the reports.

The **Ayuda** ("Help") button opens this manual from the installed folder and
keeps working if you move the unzipped folder somewhere else.

Choose Spanish or English under **Configuración → Perfil → Idioma / Language**.
This changes voice commands, JSON keys, help, and reports. Save and restart
the application; customized aliases are preserved separately for each language.
The interface and CLI still contain Spanish text.

### Choose a task

- **Ejecución de pruebas**. Record test cases, defects, and evidence, and export reports.
- **Modo captura**. Preview the configured monitor, then save the image as a PNG or discard it.
- **Crear documento**. Open the panel to select captures and create a report.

**Print Screen** captures into the active run. Without an active run, choose
whether to start one and capture or take a standalone capture. Resume a paused
run before capturing and close open dialogs before using the shortcut. If
Windows or another application uses the key, CaptoTest warns you and the
buttons remain available. The monitor chosen for the sample capture is saved
for future captures; change it under **Configuración → Evidencias**.

### Main window

- **Estado actual** (current status) and the colored indicator: waiting, active,
  or paused.
- **Ejecución de pruebas** (test run): start, capture, mark finding, finish,
  pause/resume, and open evidence.
- **Voz** (voice): microphone status, active commands, and the **Editar comandos
  de voz (alias)** button ("Edit voice commands").
- Menu bar: Archivo (File), Voz (Voice), Configuración (Settings), and Ayuda
  (Help).
- If you minimize the window, a floating **Maximizar CaptoTest** button appears;
  it does not show up in the captures. **Bandeja** (tray) keeps the app running
  in the system tray. Closing the window exits the program but keeps the active
  run.

## Evidence and reports

For standalone captures, open **Panel de capturas** (capture panel). You can
create a capture, preview it, and open the image or its folder without creating
a document. By default, captures are saved in `Documents\TestTrace\Capturas`;
change the folder in **Configuración → Evidencias** (Settings → Evidence).
The panel shows PNG files in that folder; images saved elsewhere will not appear.
Select one or more images and click **Crear documento** to create a test case,
defect, or general document in Word, PDF, HTML, or all formats. The original
captures and any active run remain unchanged. After export, open a report or its
folder using the offered buttons. **Actualizar** (refresh) reloads the folder,
shows the image count, and keeps images selected if they are still there.
To compare two images of the same size, select them with Ctrl and click
**Comparar dos capturas** (compare two captures). The result highlights
different pixels in red and shows their percentage. You can save the result
without changing the original files.
In the development version, choose **Editar manual** in the preview, or select an image in the panel and
click **Editar captura**. Save the edit under a new name to preserve the original.
The editor supports circles, rectangles, arrows, text, cropping, blurring, and
undo. Voice editing has been removed from the development version; the v1.0.0
release still displays it as experimental.

To edit captures in a run, select `manual` under **Configuración →
Evidencias → Edición de capturas** (Settings → Evidence → Capture editing).
`none` does not open the editor; the legacy `voice` value opens the manual editor.
Saving keeps the original in the run folder
and uses the edited version in the report. Blurring does not guarantee
anonymization: review images and do not share originals containing sensitive data.

In **Configuración → Evidencias** (Settings → Evidence), enable the cursor and
last-click highlight if desired. A circle is drawn only when the click is on
the captured monitor. While enabled, CaptoTest keeps only the last click
position outside its own window in memory; no click history is saved. Click
highlighting requires the graphical interface.
When a capture is saved, an animated notice appears and the installed Windows
voice says "Capture saved" in English or "Captura guardada" in Spanish. If speech fails, the visual
notice remains available and an error is shown in the microphone card.
Recognition is ignored during the announcement and for one second afterward
to prevent the app's own voice from being entered as a description.

Each run is saved in its own folder, by default under
`Documents\TestTrace\Evidencias`, using the pattern `{name}_{date}_{time}`, for
example `Renewal_2026-12-03_17-35-47`. Reports are named after the case:
`Renewal.docx`, `Renewal.pdf`, and `Renewal.html`. Characters that Windows does
not allow are replaced with `_`, and a numeric suffix is added to the folder if
two runs start in the same second.

In the final review you can:

- Edit each capture's description and choose the result or status.
- **Crear defecto de hallazgo** ("Create defect from finding"): copies the
  selected captures into a related defect; enter detailed results and select
  severity and criticality separately from priority.
- Create **Word, PDF and HTML viewer**, **HTML report only**, or **keep only
  captures and notes**.

To export later, use **Abrir evidencia** ("Open evidence") and choose its
`session.json`. Saving or exporting shows the location without automatically
opening File Explorer.

### HTML viewer and dark mode

The HTML report is a single file with the screenshots embedded, and it works
offline. Click a capture to enlarge it; move with ← →, zoom with `+`, and close
with Esc. Choose **Horizontal** or **Vertical** for the slide direction; all
arrow keys navigate between captures.

Internal identifiers are not displayed in reports. Captures without a note
retain their number and time without an automatically generated description.

The **Dark mode** button in the top corner switches between light and dark and
remembers your choice. Set `report_theme` in **Configuración → Reportes**
(Settings → Reports) to pick the initial theme: `auto` (follows the system),
`light`, or `dark`.

### Report header and footer

Edit them in **Configuración → Reportes** (or with the "Encabezado y pie de
reportes" button). They apply to Word, PDF, and HTML. Available tokens:
`{title}`, `{name}`, `{project}`, `{system}`, `{environment}`, `{build}`,
`{executor}`, `{date}`, and `{result}`. Word and PDF also add the page number.
You can also select a PNG to display alongside the footer text. The image is
embedded in each report; keep the original PNG to create new reports. Export
reports an error if the file is missing or is not a valid PNG.

## Microphone and voice

When the app opens, the microphone and local recognition start by themselves.
Use **Activar / detener micrófono** to stop or resume them. Audio is processed
locally and never saved. Without a microphone, the buttons and the CLI still
work.

The ZIP bundles the Vosk models `vosk-model-small-es-0.42` and
`vosk-model-small-en-us-0.15` (Apache 2.0). Their recognition has not been
verified with all accents. When running from source, the first use prepares
the selected model automatically (internet is needed only that once); to
prepare both before building, run `poetry run python scripts\download_voice_model.py`.

### Voice flow

With English selected:

1. Say "start run".
2. Choose "test case" or "create defect".
3. Dictate the name and say "save run".
4. Say "capture", "mark finding", "pause", "resume", or "finish" as needed.
   Finishing saves any pending description and opens the review.

### Guided mode and meeting mode

- **Guided mode**: after each capture, a description field opens. Dictate the
  note and say "save description" or "skip description" to close it; the
  buttons remain available.
- **Meeting mode**: no dialog opens and capturing continues uninterrupted. Add
  notes in the final review.

Under **Configuración → Evidencias** (Settings → Evidence), you can disable
description prompts. The description dialog also lets you disable them for
the current run only, or for both the current and future runs. Text already
entered is saved.

### Changing the commands

Click **Editar comandos de voz (alias)** or open **Configuración → Voz** and
separate phrases with commas. The groups are `start`, `case`, `defect`,
`save_name`, `capture`, `finding`, `pause`, `resume`, `finish`,
`save_description`, and `skip_description`. Changes apply
without restarting the microphone. Changing aliases does not change the model
language: select it in the profile and restart CaptoTest.

## Configuration

The real profile is stored in `%LOCALAPPDATA%\TestTrace\config.json`;
`config.example.json` holds the initial values. The settings window has Profile,
Evidence, Reports, and Voice tabs, with tooltips and a JSON editor that validates
before saving.

| Field | What it does |
|---|---|
| `project`, `system`, `module`, `environment`, `build`, `executor`, `role` | Profile data shown in the reports |
| `mode` | `guided` or `meeting` |
| `monitor` | Monitor number (starts at 1) |
| `evidence_dir` | Evidence folder; empty uses the default |
| `screenshots_dir` | Capture panel folder; empty uses the default |
| `folder_pattern` | Folder name; supports `{name}`, `{date}`, `{time}`, and `{number}` |
| `report_header`, `report_footer` | Report header and footer |
| `report_footer_image` | Optional PNG beside the footer text |
| `report_theme` | `auto`, `light`, or `dark` for the HTML report |
| `language` | `es` or `en`; changes the JSON field names and voice model |
| `capture_descriptions` | Prompts for descriptions in guided mode when `true` |
| `capture_edit_mode` | `none` or `manual`; the legacy `voice` value opens the manual editor |
| `include_cursor` | Includes the visible Windows cursor |
| `highlight_clicks` | Marks the last external click in the graphical interface |
| `voice_model` | Optional and advanced; leave empty to use the bundled model |
| `aliases` | Voice command phrases |

The app validates alias conflicts and folder name formats when saving. It keeps a
valid copy in `config.last-good.json` and, if the current JSON is invalid, keeps
the damaged file as `config.invalid-*.json`. Each run also stores a copy of the
profile it used. The UUID remains the stable identifier in the manifests and the
local index.
If an older version mixes Spanish and English keys, CaptoTest reconciles
compatible settings and saves the original as `config.mixed-*.json`.
Conflicting settings are reported rather than silently discarded. Avoid
reopening older executables.

## Troubleshooting and FAQ

**Do I need Python or Word?** Not to use the ZIP or generate reports. Use a
compatible application to open or edit Word files.

**Microphone not working?** See [Windows microphone troubleshooting](#windows-microphone-troubleshooting).

**Capture missing from the panel?** The panel lists PNG files in the folder
configured under **Evidencias**; check where the image was saved.

**Invalid configuration?** Keep the `config.invalid-*` and
`config.last-good.json` backups; remove private information before sharing.
The existing release may require manual recovery if both copies fail. A fix for
compatible duplicate configuration keys is in development and not yet in the
published ZIP.

**Where do I report a bug?** Use the [bug form](https://github.com/jessi0540/CaptoTest/issues/new/choose).
Remove sensitive information from screenshots and logs before attaching them.

### Windows microphone troubleshooting

1. Check microphone permissions for your version of Windows.
    - **Windows 10:** Go to **Start → Settings → Privacy → Microphone**. Use
      **Change** to enable access for this device, allow apps to use the microphone,
      and turn on **Allow desktop apps to access your microphone**.
    - **Windows 11:** Go to **Start → Settings → Privacy & security → Microphone**.
      Turn on **Microphone access**, let apps use the microphone, and turn on
      **Let desktop apps access your microphone**.

    Windows uses a shared switch for desktop apps such as CaptoTest.

2. In **Settings → System → Sound → Input**, check that the intended microphone
   is selected. On Windows 10, use **Choose your input device**. On Windows 11,
   use **Choose a device for speaking or recording**.
3. Close and reopen CaptoTest (**TestTrace** in v1.0.0) so it tries the input again.
   In the **Voz** (Voice) card, click **Probar micrófono** (Test microphone).
   Say a short phrase in the configured voice language and check whether the
   recognized text appears in the card. You can still use the app's buttons if
   voice is unavailable.

See Microsoft Support for [microphone permissions](https://support.microsoft.com/en-us/windows/privacy/turn-on-app-permissions-for-your-microphone-in-windows)
and [input device troubleshooting](https://support.microsoft.com/en-us/windows/hardware/drivers/fix-microphone-problems).

## PowerShell CLI

In release v1.0.0 use `.\TestTrace-CLI.exe --help`. From source use
`poetry run captotest`:

```powershell
poetry run captotest start --type case --name "Policy renewal"
poetry run captotest capture --description "Renewal data"
poetry run captotest finding --description "Error on confirm"
poetry run captotest status
poetry run captotest finish --result Fallado --report all
poetry run captotest report --session "C:\path\to\session.json" --format html
```

`--report none` keeps only the originals; `all` creates Word, PDF, and HTML, and
`both` creates only Word and PDF. If an export fails, the originals remain and
you can retry with `report`. The CLI shares its state with the GUI. Note that
the result values and some messages are in Spanish.

## Data contract

Each run has a UUID and its own folder. `session.json` is UTF-8 and contains
`schema_version` (currently 1), `id`, `type`, `name`, `started_at`,
`finished_at`, `result`, `profile`, `captures`, `findings`, and `exports`. Each
capture has a UUID, time, description, and `file`, a path relative to the
folder. Each finding references its capture and, when present, the previous one.
Copy the whole folder to open it on another computer. Future implementations
must check the version before interpreting the manifest.

## Building from source

Requires Windows, Python 3.10–3.12, and Poetry 1.8.5.

```powershell
poetry install --with test,docs,build
poetry run pytest
$env:PLANTUML_JAR = 'C:\path\plantuml-1.2024.8.jar'
poetry run python scripts\build_docs.py
poetry run python scripts\download_voice_model.py
poetry run pyinstaller --noconfirm CaptoTest.spec
Compress-Archive -Path dist\CaptoTest-Windows\* -DestinationPath dist\CaptoTest-Windows.zip
```

Rendering the diagrams requires Java and the local PlantUML 1.2024.8 JAR. People
using the package receive the pre-rendered SVGs and do not need Java. For
development, `poetry install` and `poetry run captotest` are enough, with no
virtual environment to activate. `poetry run testtrace` remains available for
existing scripts. The development ZIP includes `CaptoTest.exe`,
`CaptoTest-CLI.exe`, and the compatibility alias `TestTrace-CLI.exe`; release
v1.0.0 retains its original names.

## Architecture

The Tkinter interface and CLI share `testtrace/storage.py` for sessions and
settings. `testtrace/reports.py` generates Word, PDF, and HTML; `voice.py` uses
Vosk for local recognition. `CaptoTest.spec` packages resources and models.
See the diagrams and editable sources below.

## Diagrams

<img src="../uml/en/01-use-cases.svg" alt="Use cases"> <a href="../uml/en/01-use-cases.puml">View PlantUML source</a>

<img src="../uml/en/02-components.svg" alt="Components"> <a href="../uml/en/02-components.puml">View PlantUML source</a>

<img src="../uml/en/03-run-states.svg" alt="Run states"> <a href="../uml/en/03-run-states.puml">View PlantUML source</a>

<img src="../uml/en/04-capture-sequence.svg" alt="Capture sequence"> <a href="../uml/en/04-capture-sequence.puml">View PlantUML source</a>

<img src="../uml/en/05-finding-sequence.svg" alt="Finding sequence"> <a href="../uml/en/05-finding-sequence.puml">View PlantUML source</a>

<img src="../uml/en/06-domain-model.svg" alt="Domain model"> <a href="../uml/en/06-domain-model.puml">View PlantUML source</a>

<img src="../uml/en/07-local-deployment.svg" alt="Local deployment"> <a href="../uml/en/07-local-deployment.puml">View PlantUML source</a>

## Known limitations

This version does not implement custom fields, global shortcuts, visual capture
selection, or Windows auto-start. Review of the screen, voice, and multiple
monitors on physical hardware is still needed. The report dark mode applies to
HTML; Word and PDF keep a light background. Reports use the selected language
for their labels and do not replace a visual check before sharing evidence.
