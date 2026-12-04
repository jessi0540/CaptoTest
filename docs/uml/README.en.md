# Diagrams

*English. [Versión en español](README.md).*

The seven diagrams describe the behavior currently implemented in TestTrace by
JEB: use cases, components, states, capture, finding, domain, and deployment.
The Spanish sources are in this folder and the English ones in [en/](en).
Regenerating the SVGs and the HTML requires Java and PlantUML 1.2024.8:

```powershell
poetry install --with docs
$env:PLANTUML_JAR = 'C:\path\plantuml-1.2024.8.jar'
poetry run python scripts\build_docs.py
```
