# CaptoTest

**Español** | [English](README.en.md)

[![Windows CI](https://github.com/jessi0540/CaptoTest/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/jessi0540/CaptoTest/actions/workflows/windows.yml)

CaptoTest guarda las capturas y notas de cada prueba en tu equipo. Al terminar, puedes compartir un reporte en Word, PDF o HTML.

**Creado por testers para testers.**

[Descargar para Windows](https://github.com/jessi0540/CaptoTest/releases/latest) · [Manual en línea](https://jessi0540.github.io/CaptoTest/es/index.html) · [Reportar un error](https://github.com/jessi0540/CaptoTest/issues/new/choose)

## Tu primer reporte

Necesitas Windows 10 u 11 de 64 bits. El ZIP incluye la aplicación, la ayuda y los modelos de voz. El micrófono es opcional. Puedes generar los reportes sin instalar Python ni Word.

1. Descarga **CaptoTest-Windows.zip** en la sección **Assets** de la publicación.
2. Extrae todo el ZIP, abre **CaptoTest.exe** y elige el idioma.
3. Pulsa **Iniciar ejecución**, elige **Caso de prueba** y escribe un nombre, por ejemplo *Acceso al portal*.
4. Muestra la pantalla que quieres documentar y pulsa **Impr Pant**. Si detectas un problema, usa **Marcar hallazgo**.
5. Pulsa **Finalizar y revisar**, comprueba las notas, elige el resultado y genera el reporte. La aplicación indica dónde lo guardó.

## Varias capturas en un documento

1. En **Configuración → Configuración general → Evidencias**, elige **Guardado rápido** y guarda la preferencia.
2. Abre **Panel de capturas** y pulsa **Nueva captura** tantas veces como necesites. Cada PNG recibe un nombre único con fecha y hora.
3. Para renombrar una imagen, selecciónala y pulsa **F2**. Selecciona varias con **Ctrl** o **Mayús** y pulsa **Generar documento con capturas**.
4. Elige Word, PDF, HTML o todos los formatos.

Si prefieres editar antes de guardar, elige **Revisar antes de guardar**. **Guardar PNG** usa la carpeta configurada. **Guardar como…** permite elegir otra ubicación.

El manual incluido en **Ayuda** corresponde a tu descarga. La [guía del repositorio](docs/manual/es/index.md) describe el código en desarrollo y puede mostrar opciones que aún no aparecen en el ZIP.

## Ejemplo con datos ficticios

[Ver el reporte de ejemplo interactivo](https://jessi0540.github.io/CaptoTest/assets/demo-report.html) ·
[Ejemplo Word](examples/CaptoTest-reports/caso-renovacion.docx) ·
[Ejemplo PDF](examples/CaptoTest-reports/caso-renovacion.pdf)

![Reporte generado por CaptoTest con datos ficticios](docs/manual/assets/report-preview.png)

## Desarrollo

Consulta la [guía de compilación](docs/manual/es/index.md#compilar), las [instrucciones para contribuir](CONTRIBUTING.md) y el [canal privado de seguridad](SECURITY.md).

## Acerca de

Diseñado y desarrollado por Jessica Esquivel Betancourt. CaptoTest puede
adaptarse a los procesos y necesidades de cada organización. Puedes
[colaborar](CONTRIBUTING.md) o [apoyar el desarrollo](https://paypal.me/jessi0540).

## Licencia

[MIT](LICENSE).
