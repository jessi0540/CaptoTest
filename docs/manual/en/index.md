# CaptoTest manual

[Español](../es/index.md) · English

A **run** keeps the screenshots, notes, and result of one test together. You can also save individual screenshots and build a report later.

| I want to… | Start here |
| --- | --- |
| Document a test | [My first run](#getting-started) |
| Use existing images | [Screenshot panel](#evidence-and-reports) |
| Revisit a test or recover a report | [Open or repeat a test](#open-or-repeat-a-test) |
| Capture without interruptions | [Mode and editing](#configuration) |
| Dictate notes | [Microphone and voice](#microphone-and-voice) |
| Fix a problem | [Troubleshooting](#troubleshooting-and-faq) |
| Automate or build | [PowerShell](#powershell-cli) · [Development](#building-from-source) |

## Getting started

On 64-bit Windows 10 or 11, download **CaptoTest-Windows.zip** from [GitHub](https://github.com/jessi0540/CaptoTest/releases/latest). Extract the entire ZIP and open **CaptoTest.exe**. Keep the `_internal` folder beside the executable.

If your buttons look different, open **Help → Help** for the instructions included with your download. The online guide may cover features under development.

### Example test for portal sign-in

1. Select **Start run → Test case**. Enter *Portal sign-in*, check the system and environment, and start the run.
2. Display the sign-in screen. Press **Print Screen** or use **Capture evidence**. When **Screenshot saved** appears, select **Open screenshot** to check the image.
3. If you spot a problem, select **Mark finding**. CaptoTest takes another screenshot and links it to the previous one. Record what you expected and what happened.
4. Select **Finish and review**. Check the notes and choose a result. To log a defect, select **Create defect from finding**, choose the images, and fill in the details.
5. Generate **Word, PDF and HTML**, create just the HTML report, or keep the screenshots and notes for later export.

[Open a sample HTML report](https://jessi0540.github.io/CaptoTest/assets/demo-report.en.html)

**Taking a break?** Select **Pause**, then **Resume** when ready. You can minimize the window or send it to the system tray. If you close the app during a run, reopen it to continue.

## Evidence and reports

### Save a standalone screenshot

Under **Settings → General settings → Evidence**, choose how to save **Standalone screenshots** and select **Save**. CaptoTest remembers your choice after restart.

| Option | What happens |
| --- | --- |
| **Quick save** | Saves the PNG in the screenshot folder and briefly confirms it. Take another immediately. Names include the date and time, with a number added for duplicates. |
| **Review before saving** (default) | Shows a preview and editable name. Edit or discard the image, or choose **Save PNG** to use the configured folder. Pressing **Enter** in the name field also saves. **Save as…** opens the Windows dialog for another location. |

Use **Take screenshot** on the home screen or **New screenshot** in the panel. You can also press **Print Screen** and choose a standalone screenshot. During a run, the shortcut adds evidence to that run.

### Build a report from existing images

1. Open the **Screenshot panel**. If your PNG files are elsewhere, copy them into the panel folder and select **Refresh**.
2. To rename an image, select it and choose **Rename** or press **F2**. Enter an unused name. The PNG extension is preserved.
3. Select images with **Ctrl** or **Shift** and choose **Create document from screenshots**.
4. Enter a name. Choose a test case, defect, or general document and select Word, PDF, HTML, or all formats.
5. Generate the document and open the file or folder. You can do this during another run.

**Edit.** Select an image and choose **Edit screenshot** to crop, draw, add text, or blur. Save the copy under a new name. During a run, reports use the edited image and the folder keeps the original. Check files before sharing. Blurred information may still be readable.

**Compare.** Select two images of the same size and choose **Compare two screenshots**. The comparison highlights changes in red and shows the percentage of pixels that differ.

### Open or repeat a test

| Task | Steps |
| --- | --- |
| Inspect evidence | With no active run, find one of the five most recent runs and select **Open folder**. |
| Verify a fix | Select **Repeat test** on a recent case. Check the name, system, and environment. Starting creates a separate run with its own screenshots and result. |
| Export again | Select **Open evidence**, pick the run’s `session.json`, and confirm the export. |
| Move a run | Copy the whole folder, including images and `session.json`. To share just the interactive report, send the HTML file. |

New installations use `Documents\CaptoTest\Evidencias` for runs and `Documents\CaptoTest\Capturas` for standalone images. For custom or older TestTrace paths, check **Settings → General settings → Evidence**.

### Read and customize reports

HTML works offline. Open an image, use ← and → to browse, **+** to zoom in, and **Esc** to close. You can change the carousel direction and theme. Word and PDF use a light background.

Under **Settings → Report header and footer**, add a PNG and fields that fill in on export, such as `{project} · {name} · {result}`. Other fields include `{title}`, `{system}`, `{environment}`, `{build}`, `{executor}`, and `{date}`. Keep the PNG for future exports.

## Configuration

Open **Settings → General settings** before starting a test. Each run saves its own profile.

| Goal | Setting |
| --- | --- |
| Add a note after each screenshot | Under **Evidence**, choose **Guided** and enable description prompts. |
| Capture without interruptions | Choose **Meeting** and **No editing**. Add notes during final review. |
| Annotate each screenshot | Choose **Manual** under **Screenshot editing**. This opens the editor even in Meeting mode. |
| Switch screens | Change **Monitor** or use **File → Try my first screenshot**. |
| Show the pointer or last click | Enable these options under **Evidence**. Click highlighting requires the desktop app and a click on the captured monitor. |
| Change language, theme, or project details | Open **Profile**. Restart after changing language. |

## Microphone and voice

The microphone starts when you open CaptoTest. Stop it in the header to work with buttons. Recognition runs locally and the app does not save audio. The ZIP includes Spanish and English Vosk models.

1. Open **Voice → Test microphone** and check the phrase beside the microphone button.
2. Say “start run”, “test case”, the name, and “save run”.
3. Say “capture” or “mark finding”. If prompted, dictate a note and say “save description” or “skip description”.
4. Say “finish” and review the result on screen.

Customize phrases under **Voice → Edit voice commands (aliases)**. Separate alternatives with commas and use distinct phrases for actions available at the same time.

## Troubleshooting and FAQ

| Problem | What to do |
| --- | --- |
| Wrong screen | Use **File → Try my first screenshot**. Monitor numbering starts at 1. |
| Print Screen does nothing | Close dialogs, resume a paused run, and check whether Windows or another app uses the key. You can also use the buttons. |
| Missing image in the panel | Check the folder and PNG extension. Run screenshots live in the individual run folder. |
| Saving stopped during finish | Reopen CaptoTest. If the end time and result were saved, look in recent runs. If still active, review and finish the run. |
| Export failed | Close open reports, check the folder and footer PNG, then retry with **Open evidence**. |
| Voice commands fail | Check Windows microphone permissions, input device, language, and configured phrases. Wait for the capture announcement to finish before dictating. |

When [reporting a bug](https://github.com/jessi0540/CaptoTest/issues/new/choose), include steps, expected behavior, and actual behavior. Copy the version and commit from **Help → About CaptoTest** when available. Remove private information from attachments.

## PowerShell CLI

Open PowerShell in the extracted folder. The CLI shares the desktop app’s active run. Run each command separately and display the desired screen before capturing.

```powershell
.\CaptoTest-CLI.exe --version
.\CaptoTest-CLI.exe --language en --help
.\CaptoTest-CLI.exe start --type case --name "Portal sign-in"
.\CaptoTest-CLI.exe capture --description "Sign-in form"
.\CaptoTest-CLI.exe finding --description "Error on submit"
.\CaptoTest-CLI.exe status
.\CaptoTest-CLI.exe finish --result Failed --report all
```

Use `--report` with `docx`, `pdf`, `html`, `both` (Word and PDF), `all`, or `none` (evidence only, the default). To export later, substitute the path to your run.

```powershell
.\CaptoTest-CLI.exe report --session "C:\path\session.json" --format html
```

From source, replace `.\CaptoTest-CLI.exe` with `poetry run captotest`. Commands work in either language. The `--language` option changes console messages for that invocation.

## Settings reference

Preferences live in `%LOCALAPPDATA%\CaptoTest\config.json`. Older installations may use `TestTrace`. If both folders exist, keep both and check their contents before choosing which to use. The JSON editor is on the **Voice** tab.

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
| `ui_theme` | `auto`, `light`, or `dark` for desktop windows |
| `language` | `es` or `en`; changes the JSON field names and voice model |
| `capture_descriptions` | Prompts for descriptions in guided mode when `true` |
| `capture_edit_mode` | `none` or `manual`; the legacy `voice` value opens the manual editor |
| `screenshot_save_mode` | `review` (default) or `quick` for standalone screenshots |
| `include_cursor` | Includes the visible Windows cursor |
| `highlight_clicks` | Marks the last external click in the graphical interface |
| `voice_model` | Optional and advanced; leave empty to use the bundled model |
| `voice_tips` | Show voice tips at startup when `true` |
| `aliases` | Voice command phrases |

If settings fail to load, keep the last valid copy (`config.last-good.json`) and the damaged file (`config.invalid-*.json`). When merging compatible keys in both languages, the app saves the original as `config.mixed-*.json`. Resolve conflicting settings before saving again.

## Data contract

Each run has a UUID and its own folder. `session.json` is UTF-8 and contains
`schema_version` (currently 1), `id`, `type`, `name`, `started_at`,
`finished_at`, `result`, `profile`, `captures`, `findings`, and `exports`. Each
capture has a UUID, time, description, and `file`, a path relative to the
folder. Each finding references its capture and, when present, the previous one.
Copy the whole folder to open it on another computer. Future implementations
must check the version before interpreting the manifest.

## Building from source

To run from source on Windows, install Git, Python 3.10–3.12, and Poetry 1.8.5. First use of voice downloads the model if needed.

```powershell
git clone https://github.com/jessi0540/CaptoTest.git
cd CaptoTest
poetry install --with test,docs,build
poetry run pytest
poetry run captotest
```

To build the ZIP, close the app, install Java 17 and Graphviz, and adjust the path to the PlantUML 1.2024.8 JAR. Use a fresh output folder.

```powershell
$env:PLANTUML_JAR = 'C:\tools\plantuml-1.2024.8.jar'
poetry run python scripts\build_docs.py
poetry run python scripts\download_voice_model.py
poetry run pyinstaller CaptoTest.spec
Compress-Archive -Path dist\CaptoTest-Windows\* -DestinationPath dist\CaptoTest-Windows.zip
```

The build reads the Git commit. Local edits can share the same identifier. When the matching version tag is created or updated, the Windows workflow tests the ZIP and publishes that same file. See [how to contribute](https://github.com/jessi0540/CaptoTest/blob/main/CONTRIBUTING.md).

## Architecture

The Tkinter interface and CLI share `captotest/storage.py` for sessions and
settings. `captotest/reports.py` generates Word, PDF, and HTML; `voice.py` uses
Vosk for local recognition. `CaptoTest.spec` packages resources and models.
See the diagrams and editable sources below.

## Diagrams

<img src="../../html/uml/en/01-use-cases.svg" alt="Use cases"> <a href="../../html/uml/en/01-use-cases.puml">View PlantUML source</a>

<img src="../../html/uml/en/02-components.svg" alt="Components"> <a href="../../html/uml/en/02-components.puml">View PlantUML source</a>

<img src="../../html/uml/en/03-run-states.svg" alt="Run states"> <a href="../../html/uml/en/03-run-states.puml">View PlantUML source</a>

<img src="../../html/uml/en/04-capture-sequence.svg" alt="Capture sequence"> <a href="../../html/uml/en/04-capture-sequence.puml">View PlantUML source</a>

<img src="../../html/uml/en/05-finding-sequence.svg" alt="Finding sequence"> <a href="../../html/uml/en/05-finding-sequence.puml">View PlantUML source</a>

<img src="../../html/uml/en/06-domain-model.svg" alt="Domain model"> <a href="../../html/uml/en/06-domain-model.puml">View PlantUML source</a>

<img src="../../html/uml/en/07-local-deployment.svg" alt="Local deployment"> <a href="../../html/uml/en/07-local-deployment.puml">View PlantUML source</a>

## Known limitations

Print Screen is the only global shortcut. The app does not start automatically with Windows. Further testing with microphones and multiple monitors on physical hardware is pending.
