"""Regenera los diagramas y el manual estático."""
import os
import shutil
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent.parent
uml = root / "docs" / "uml"
jar_value = os.environ.get("PLANTUML_JAR")
if not jar_value:
    raise SystemExit("Define PLANTUML_JAR con la ruta del archivo plantuml.jar.")
jar = Path(jar_value).resolve()
if not jar.is_file():
    raise SystemExit(f"No existe PlantUML: {jar}")
sets = [(uml, "uml"), (uml / "en", "uml/en")]
for folder, _ in sets:
    out = folder / "rendered"
    out.mkdir(parents=True, exist_ok=True)
    for source in sorted(folder.glob("*.puml")):
        subprocess.run(["java", "-jar", str(jar), "-charset", "UTF-8", "-tsvg",
                        "-o", str(out), str(source)], check=True)
subprocess.run(["mkdocs", "build", "--strict"], cwd=root, check=True)
for folder, target in sets:
    destination = root / "docs" / "html" / target
    destination.mkdir(parents=True, exist_ok=True)
    for source in sorted(folder.glob("*.puml")):
        shutil.copy2(source, destination / source.name)
        shutil.copy2(folder / "rendered" / (source.stem + ".svg"),
                     destination / (source.stem + ".svg"))
