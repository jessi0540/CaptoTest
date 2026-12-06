# CaptoTest

**Español** | [English](README.en.md) · Por JEB

[![Windows CI](https://github.com/jessi0540/CaptoTest/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/jessi0540/CaptoTest/actions/workflows/windows.yml)

Capturas de pantalla y evidencias de pruebas para equipos de QA. Registra casos,
documenta defectos y genera reportes desde Windows.

[Descargar para Windows](https://github.com/jessi0540/CaptoTest/releases/latest) ·
[Documentación](https://jessi0540.github.io/CaptoTest/) ·
[Reportar un bug](https://github.com/jessi0540/CaptoTest/issues/new/choose)

![Reporte generado por CaptoTest con datos ficticios](docs/manual/assets/report-preview.png)

> La imagen muestra un reporte generado con el código actual. La descarga
> estable v1.0.0 todavía conserva la marca anterior en el ZIP y la interfaz;
> la renovación visual aún no se ha publicado como descarga.

## Tres formas de usarlo

1. **Capturas:** toma, guarda, consulta y compara capturas independientes.
2. **Pruebas:** inicia una ejecución, registra evidencias y hallazgos, y crea
   casos o defectos.
3. **Documentos:** genera Word, PDF y HTML desde una ejecución; también puedes
   crear un documento Word en blanco desde la descarga actual.

[Ver el reporte de ejemplo interactivo](https://jessi0540.github.io/CaptoTest/assets/demo-report.html) ·
[Ejemplo Word](examples/CaptoTest-reports/caso-renovacion.docx) ·
[Ejemplo PDF](examples/CaptoTest-reports/caso-renovacion.pdf)

## Instalar y empezar

La distribución requiere Windows 10/11 de 64 bits y un monitor. El micrófono es
opcional; no necesitas instalar Python, Poetry, Java ni Word para generar los
reportes. Necesitas internet para descargar el ZIP; el paquete incluye la ayuda
y los modelos de voz en español e inglés.

1. Descarga el archivo ZIP desde [Releases](https://github.com/jessi0540/CaptoTest/releases/latest).
2. Descomprime **todo** el ZIP y abre con doble clic el ejecutable principal,
   no el que termina en `-CLI`.
3. Usa **Archivo → Probar mi primera captura**, indica el monitor y revisa la
   ubicación mostrada. También puedes abrir **Panel de capturas**.
4. Para evidencia de pruebas, pulsa **Iniciar ejecución**, captura y elige
   **Finalizar y revisar** para generar reportes.

La aplicación conserva las rutas de datos anteriores para mantener tus capturas,
ejecuciones y configuración. Consulta las rutas concretas en la
[documentación](https://jessi0540.github.io/CaptoTest/es/index.html#configuracion)
y cambia las opciones en **Configuración**.
El procesamiento de voz es local y no se guarda el audio; el micrófono se inicia
al abrir la app y puede detenerse. La traducción completa de la interfaz y la
CLI al inglés, los atajos globales y el cambio de marca dentro de la app aún no
están en la release. La edición por voz de esa release es experimental y no se
garantiza su funcionamiento; usa el editor manual. La validación en escritorio
físico, con micrófono y múltiples monitores, sigue pendiente.

La CLI incluida puede mostrar sus opciones con `--help`. Consulta
[instalación, configuración y solución de problemas](https://jessi0540.github.io/CaptoTest/es/index.html).

## Desarrollo

En Windows instala Git, Python 3.10–3.12 y Poetry 1.8.5. Desde PowerShell:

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

Para generar ayuda y distribución se necesitan Java 17, Graphviz y PlantUML
1.2024.8; sigue los [comandos completos](https://jessi0540.github.io/CaptoTest/es/index.html#construccion-desde-el-codigo).
La rama `main` es la base de integración; las releases indican lo que está
disponible para descarga. Las mejoras no publicadas no forman parte del ZIP
actual. Consulta [cómo contribuir](CONTRIBUTING.md) y el
[canal privado de seguridad](SECURITY.md).

## Licencia

[MIT](LICENSE). Por JEB.
