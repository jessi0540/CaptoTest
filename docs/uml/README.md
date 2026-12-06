# Diagramas

*Español. [English version](README.en.md).*

Los siete diagramas describen el comportamiento actualmente implementado en
CaptoTest por JEB:
casos de uso, componentes, estados, captura, hallazgo, dominio y despliegue.
Para regenerar los SVG y el HTML se requiere Java y PlantUML 1.2024.8:

```powershell
poetry install --with docs
$env:PLANTUML_JAR = 'C:\ruta\plantuml-1.2024.8.jar'
poetry run python scripts\build_docs.py
```
