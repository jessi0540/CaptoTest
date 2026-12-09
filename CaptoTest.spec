# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_dynamic_libs, collect_data_files, collect_submodules
from pathlib import Path
import subprocess

commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=SPECPATH, text=True).strip()
commit_file = Path(workpath) / "commit.txt"
commit_file.write_text(commit, encoding="ascii")

data = [("config.example.json", "."), ("docs/html", "docs/html"), ("assets/captotest.ico", "assets"),
        ("LICENSE", "."), ("THIRD_PARTY_NOTICES.md", "."), ("licenses/Apache-2.0.txt", "licenses")]
data.append((str(commit_file), "."))
for name in ("vosk-model-small-es-0.42", "vosk-model-small-en-us-0.15"):
    model_dir = Path(".tools/voice-model") / name
    if not (model_dir / "am" / "final.mdl").is_file():
        raise SystemExit(f"Falta el modelo {name}. Ejecuta poetry run python scripts\\download_voice_model.py")
    data.append((str(model_dir), f"models/{name}"))
binaries = collect_dynamic_libs("vosk") + collect_dynamic_libs("_sounddevice_data")
data += collect_data_files("vosk") + collect_data_files("_sounddevice_data")
hiddenimports = ["pystray._win32", "_sounddevice_data"] + collect_submodules("vosk") + collect_submodules("sounddevice")
gui = Analysis(["scripts/gui_entry.py"], datas=data, binaries=binaries, hiddenimports=hiddenimports)
cli = Analysis(["scripts/cli_entry.py"], datas=data, binaries=binaries, hiddenimports=hiddenimports)
gui_pyz = PYZ(gui.pure)
cli_pyz = PYZ(cli.pure)
gui_exe = EXE(gui_pyz, gui.scripts, [], exclude_binaries=True, name="CaptoTest", console=False,
              icon="assets/captotest.ico")
cli_exe = EXE(cli_pyz, cli.scripts, [], exclude_binaries=True, name="CaptoTest-CLI", console=True)
coll = COLLECT(gui_exe, cli_exe, gui.binaries, gui.datas, cli.binaries, cli.datas,
               strip=False, upx=False, name="CaptoTest-Windows")
