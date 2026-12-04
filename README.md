# TestTrace

*Español. [English version](README.en.md).*

Herramienta local para documentar pruebas de software. **by JEB**

## Qué necesitas tener instalado

| Si quieres… | Necesitas | No necesitas |
|---|---|---|
| **Usar TestTrace** (ZIP de la release) | Windows 10/11 de 64 bits, un monitor y, para dictar, un micrófono | Python, Poetry, Java ni internet. La voz en español ya viene incluida |
| **Ejecutarlo desde el código** | Windows 10/11, [Git](https://git-scm.com/download/win), Python 3.10–3.12 y Poetry 1.8.5 | Activar un entorno virtual |
| **Regenerar la documentación** | Lo anterior más Java y el JAR de PlantUML 1.2024.8 | — |

## Quiero usar TestTrace

Cuando haya una release publicada, descarga `TestTrace-Windows.zip`,
descomprímelo y abre `TestTrace.exe`. Usa «Probar mi primera captura»,
elige un monitor y abre la carpeta indicada. No se requiere Python para la
distribución. También se puede generar el ZIP desde el código.

Para registrar evidencia, pulsa «Iniciar ejecución», escribe el nombre y usa
«Capturar». Termina con «Finalizar y revisar» para guardar las notas o crear
Word, PDF y un reporte HTML con visor de capturas. El encabezado y el pie se
configuran en «Configuración → Reportes». Si no eliges otra ubicación, las
ejecuciones quedan en `Documentos\TestTrace\Evidencias`; cada carpeta se llama
`Nombre del caso_2026-12-03_17-35-47` (nombre, fecha y hora con segundos).
Los reportes se llaman `Nombre del caso.docx`, `.pdf` o `.html`. Si hay dos
ejecuciones en el mismo segundo se añade un consecutivo a la carpeta, sin
cambiar el UUID interno. La voz en
español viene incluida en el ZIP y no requiere configurar ni descargar un
modelo aparte.

| Qué digo | Qué hace |
|---|---|
| Iniciar ejecución | Abre el formulario; luego di «caso de prueba» o «crear defecto», el nombre y «guardar ejecución» |
| Captura | Toma una imagen; en modo guiado abre el campo de descripción |
| Guardar descripción / Omitir descripción | Guarda la nota o cierra el campo sin guardarla |
| Pausar / Reanudar | Detiene o continúa la ejecución |
| Finalizar | Cierra la descripción pendiente y abre la revisión |

El micrófono se activa al abrir TestTrace. Para cambiar las frases, pulsa
**Editar comandos de voz (alias)** en la pantalla principal; también están
en **Configuración → Voz**. El modelo incluido reconoce español.

## Quiero ejecutarlo o modificarlo desde el código

Requiere Windows, Python 3.10–3.12 y Poetry 1.8.5. Desde la raíz:

```powershell
py -3.10 -m pip install --user poetry==1.8.5
poetry --version
poetry install
poetry run testtrace
poetry run testtrace --help
poetry run testtrace tray
```

Por ejemplo, `poetry run testtrace status` muestra la sesión activa. En el
paquete descomprimido usa `.\testtrace.exe --help` para la CLI.

Grupos opcionales y construcción en Windows:

```powershell
poetry install --with test,docs,build
poetry run pytest
$env:PLANTUML_JAR = 'C:\ruta\plantuml-1.2024.8.jar'
poetry run python scripts\build_docs.py
poetry run python scripts\download_voice_model.py
poetry run pyinstaller --noconfirm TestTrace.spec
Compress-Archive -Path dist\TestTrace-Windows\* -DestinationPath dist\TestTrace-Windows.zip
```

La documentación requiere Java y el JAR PlantUML local. El build descarga el
modelo Vosk y lo incluye en el ZIP junto con la ayuda y sus diagramas.
Consulta [el manual](docs/html/es/index.html)
para los comandos, el contrato de datos y las limitaciones. La documentación
tiene modo oscuro (botón en la esquina inferior derecha) y el reporte HTML
también (`report_theme`).

Esta versión inicial no implementa todavía los campos personalizados ni los
atajos globales.

Ejemplos ficticios: [caso Word](examples/TestTrace-reports/caso-renovacion.docx),
[caso PDF](examples/TestTrace-reports/caso-renovacion.pdf),
[defecto Word](examples/TestTrace-reports/defecto-renovacion.docx) y
[defecto PDF](examples/TestTrace-reports/defecto-renovacion.pdf).
