# Manual de CaptoTest

Español · [English](../en/index.md)

Una **ejecución** reúne las capturas, notas y el resultado de una prueba. Si solo necesitas imágenes, puedes guardarlas por separado y armar un reporte después.

| Quiero… | Dónde empezar |
| --- | --- |
| Documentar una prueba | [Mi primera ejecución](#primeros-pasos) |
| Usar imágenes que ya tengo | [Panel de capturas](#evidencias-y-reportes) |
| Volver a una prueba o recuperar un reporte | [Abrir o repetir una prueba](#abrir-o-repetir-una-prueba) |
| Capturar sin interrupciones | [Modo y edición](#ajustes) |
| Dictar notas | [Micrófono y voz](#voz) |
| Resolver un error | [Problemas frecuentes](#problemas) |
| Automatizar o compilar | [PowerShell](#cli-de-powershell) · [Desarrollo](#compilar) |

## Primeros pasos

En Windows 10 u 11 de 64 bits, descarga **CaptoTest-Windows.zip** desde [GitHub](https://github.com/jessi0540/CaptoTest/releases/latest). Extrae todo el ZIP y abre **CaptoTest.exe**. Mantén la carpeta `_internal` junto al ejecutable.

Si los botones de tu descarga difieren, abre **Ayuda → Ayuda** para consultar el manual incluido. La guía en línea también puede describir funciones en desarrollo.

### Ejemplo de prueba de acceso

1. Pulsa **Iniciar ejecución → Caso de prueba**. Escribe *Acceso al portal*, revisa el sistema y el ambiente y confirma el inicio.
2. Abre la pantalla de acceso. Pulsa **Impr Pant** o usa **Capturar evidencia**. Cuando aparezca **Captura guardada**, pulsa **Abrir captura** para comprobarla.
3. Si aparece un error, pulsa **Marcar hallazgo**. CaptoTest toma otra captura y la relaciona con la anterior. Anota qué esperabas y qué ocurrió.
4. Pulsa **Finalizar y revisar**. Corrige las notas y elige el resultado. Si necesitas registrar un defecto, usa **Crear defecto de hallazgo**, selecciona las imágenes y completa los datos.
5. Elige la salida. Puedes generar **Word, PDF y HTML**, crear solo el HTML o conservar las capturas y notas para exportarlas después.

[Ver un reporte HTML de ejemplo](https://jessi0540.github.io/CaptoTest/assets/demo-report.html)

**Si necesitas interrumpir la prueba**, pulsa **Pausar** y luego **Reanudar**. Puedes minimizar la ventana o enviarla a la bandeja. Si cierras la aplicación con una ejecución activa, podrás continuar al abrirla.

## Evidencias y reportes

### Guardar una captura suelta

En **Configuración → Configuración general → Evidencias**, elige cómo guardar las **Capturas independientes** y pulsa **Guardar**. CaptoTest recuerda tu elección al reiniciar.

| Opción | Qué ocurre al capturar |
| --- | --- |
| **Guardado rápido** | Guarda el PNG en la carpeta de capturas, confirma el guardado y permite tomar otra imagen. El nombre incluye fecha y hora. Si coinciden, añade un número. |
| **Revisar antes de guardar** (inicial) | Muestra la imagen y un nombre editable. Puedes editar la imagen o descartarla. Pulsa **Guardar PNG** o **Entrar** en el nombre para guardar en la carpeta configurada. **Guardar como…** abre el diálogo de Windows para elegir otra ubicación. |

Usa **Tomar captura** en el inicio o **Nueva captura** en el panel. También puedes pulsar **Impr Pant** y elegir una captura independiente. Durante una ejecución, ese atajo añade evidencia al caso.

### Crear un reporte con imágenes existentes

1. Abre **Panel de capturas**. Si las imágenes están en otra carpeta, copia los PNG a la carpeta del panel y pulsa **Actualizar**.
2. Para renombrar una imagen, selecciónala y pulsa **Cambiar nombre** o **F2**. Escribe un nombre libre. La extensión PNG se conserva.
3. Selecciona las imágenes con **Ctrl** o **Mayús** y pulsa **Generar documento con capturas**.
4. Escribe un nombre. Elige caso, defecto o documento general y selecciona Word, PDF, HTML o todos los formatos.
5. Genera el documento y abre el archivo o su carpeta. Puedes hacerlo mientras otra ejecución sigue activa.

**Editar.** Selecciona una imagen y pulsa **Editar captura** para recortar, dibujar, añadir texto o desenfocar. Guarda la copia con otro nombre. En una ejecución, el reporte usa la edición y la carpeta conserva el original. Revisa los datos visibles antes de compartir archivos. El desenfoque puede dejar información legible.

**Comparar.** Selecciona dos imágenes del mismo tamaño y pulsa **Comparar dos capturas**. Verás las diferencias en rojo y el porcentaje de píxeles que cambiaron.

### Abrir o repetir una prueba

| Tarea | Pasos |
| --- | --- |
| Consultar la evidencia | Sin una ejecución activa, busca una de las cinco últimas en el inicio y pulsa **Abrir carpeta**. |
| Validar una corrección | En un caso reciente, pulsa **Repetir prueba**. Revisa nombre, sistema y ambiente. Al iniciar se crea otra carpeta con sus propias capturas y resultado. |
| Generar reportes de nuevo | Pulsa **Abrir evidencia**, selecciona el archivo `session.json` de la prueba y confirma la exportación. |
| Trasladar una ejecución | Copia toda su carpeta, incluidas las imágenes y `session.json`. Para compartir solo el reporte interactivo basta el HTML. |

En una instalación nueva encontrarás las pruebas en `Documentos\CaptoTest\Evidencias` y los PNG sueltos en `Documentos\CaptoTest\Capturas`. Si cambiaste las rutas o usabas TestTrace, consulta las carpetas en **Configuración → Configuración general → Evidencias**.

### Leer y personalizar reportes

El HTML funciona sin conexión. Abre una imagen, usa ← y → para recorrer las capturas, **+** para ampliar y **Esc** para cerrar. Puedes cambiar la orientación del carrusel y el tema. Word y PDF usan fondo claro.

En **Configuración → Encabezado y pie de reportes** puedes incluir un PNG y campos que se rellenan al exportar. Por ejemplo, `{project} · {name} · {result}`. También puedes usar `{title}`, `{system}`, `{environment}`, `{build}`, `{executor}` y `{date}`. Conserva el PNG para futuras exportaciones.

<a id="ajustes" name="ajustes"></a>

## Configuración

Abre **Configuración → Configuración general** antes de iniciar la prueba. Cada ejecución guarda su propio perfil.

| Si quieres… | Ajuste |
| --- | --- |
| Añadir una nota tras cada captura | En **Evidencias**, elige **Guiado** y activa la solicitud de descripciones. |
| Capturar sin ventanas durante una reunión | Elige **Reunión** y **Sin edición**. Añade las notas al finalizar. |
| Anotar la imagen al capturar | En **Edición de capturas**, elige **Manual**. El editor se abre incluso en modo Reunión. |
| Cambiar de pantalla | Ajusta **Monitor** o usa **Archivo → Probar mi primera captura**. |
| Mostrar el puntero o el último clic | Activa las opciones en **Evidencias**. El resaltado requiere la interfaz gráfica y un clic en el monitor capturado. |
| Cambiar idioma, tema o datos del proyecto | Abre **Perfil**. Reinicia la aplicación tras cambiar el idioma. |

<a id="voz" name="voz"></a>

## Micrófono y voz

El micrófono se inicia al abrir CaptoTest. Puedes detenerlo en la cabecera y trabajar con los botones. El reconocimiento se procesa en tu equipo y el audio no se guarda. El ZIP incluye los modelos Vosk en español e inglés.

1. Abre **Voz → Probar micrófono** y comprueba qué frase aparece junto al micrófono.
2. Di «iniciar ejecución», «caso de prueba», el nombre y «guardar ejecución».
3. Di «captura» o «marcar hallazgo». Si se abre la descripción, dicta la nota y di «guardar descripción» u «omitir descripción».
4. Di «finalizar» y revisa el resultado en pantalla.

Personaliza las frases en **Voz → Editar comandos de voz (alias)**. Separa las alternativas con comas y usa frases distintas para las acciones disponibles al mismo tiempo.

<a id="problemas" name="problemas"></a>

## Solución de problemas y preguntas frecuentes

| Problema | Qué hacer |
| --- | --- |
| La captura muestra otra pantalla | Prueba el monitor desde **Archivo → Probar mi primera captura**. La numeración empieza en 1. |
| Impr Pant no responde | Cierra los diálogos, reanuda la prueba si está pausada y comprueba si Windows u otra aplicación usa la tecla. También puedes usar los botones. |
| Falta una imagen en el panel | Comprueba la carpeta y la extensión PNG. Las capturas de una ejecución están en la carpeta de esa prueba. |
| Se interrumpió el cierre | Vuelve a abrir CaptoTest. Si ya se guardaron fecha y resultado, la ejecución queda en el historial. Si sigue activa, revisa y finaliza. |
| Falló la exportación | Cierra los reportes abiertos, revisa la carpeta y el PNG del pie. Vuelve a exportar con **Abrir evidencia**. |
| El micrófono no reconoce comandos | Revisa los permisos y la entrada de Windows, el idioma y las frases configuradas. Espera a que termine el aviso de captura antes de dictar. |

Para [reportar un error](https://github.com/jessi0540/CaptoTest/issues/new/choose), incluye los pasos, lo que esperabas y lo que ocurrió. Copia la versión y el commit de **Ayuda → Acerca de CaptoTest** si aparecen. Retira los datos privados de los adjuntos.

## CLI de PowerShell

Abre PowerShell en la carpeta extraída. La consola comparte la ejecución con la ventana. Prueba estos comandos uno por uno y muestra la pantalla que quieres guardar antes de capturar.

```powershell
.\CaptoTest-CLI.exe --version
.\CaptoTest-CLI.exe --idioma es --ayuda
.\CaptoTest-CLI.exe iniciar --tipo caso --nombre "Acceso al portal"
.\CaptoTest-CLI.exe captura --descripcion "Formulario de acceso"
.\CaptoTest-CLI.exe hallazgo --descripcion "Error al confirmar"
.\CaptoTest-CLI.exe estado
.\CaptoTest-CLI.exe finalizar --resultado Fallado --reporte all
```

Con `--reporte` elige `docx`, `pdf`, `html`, `both` (Word y PDF), `all` o `none` (solo evidencia, opción predeterminada). Para exportar después, sustituye la ruta por la de tu prueba.

```powershell
.\CaptoTest-CLI.exe reporte --sesion "C:\ruta\session.json" --formato html
```

Desde el código, sustituye `.\CaptoTest-CLI.exe` por `poetry run captotest`. Puedes usar comandos en ambos idiomas. `--idioma` cambia los mensajes de consola para esa llamada.

## Referencia de configuración

El archivo `%LOCALAPPDATA%\CaptoTest\config.json` guarda las preferencias. Las instalaciones anteriores pueden usar `TestTrace`. Si existen ambas carpetas, conserva las dos y revisa sus datos antes de elegir cuál usar. El editor JSON está en la pestaña **Voz**.

| Campo | Qué hace |
|---|---|
| `proyecto`, `sistema`, `modulo`, `ambiente`, `compilacion`, `ejecutor`, `rol` | Datos del perfil que aparecen en los reportes |
| `modo` | `guiado` o `reunion` |
| `monitor` | Número del monitor (empieza en 1) |
| `carpeta_evidencias` | Carpeta de evidencia; vacío usa la predeterminada |
| `carpeta_capturas` | Carpeta del panel de capturas; vacío usa la predeterminada |
| `guardado_capturas` | `revisar` (inicial) o `rapido` para capturas independientes |
| `patron_carpeta` | Nombre de carpeta; admite `{name}`, `{date}`, `{time}` y `{number}` |
| `encabezado_reporte`, `pie_reporte` | Encabezado y pie de los reportes |
| `imagen_pie_reporte` | PNG opcional junto al texto del pie |
| `tema_reporte` | `automatico`, `claro` u `oscuro` para el reporte HTML |
| `tema_interfaz` | `automatico`, `claro` u `oscuro` para las ventanas de escritorio |
| `idioma` | `es` o `en`; cambia las claves JSON y el modelo de voz |
| `descripciones_captura` | Solicita descripciones en modo guiado si es `true` |
| `modo_edicion_captura` | `ninguno` o `manual`; el valor antiguo `voz` abre el editor manual |
| `incluir_cursor` | Incluye el cursor visible de Windows |
| `resaltar_clics` | Marca el último clic externo en la interfaz gráfica |
| `modelo_voz` | Opcional y avanzado; déjalo vacío para usar el modelo incluido |
| `consejos_voz` | Muestra las recomendaciones de voz al iniciar si es `true` |
| `comandos` | Frases de los comandos de voz |

Si falla la configuración, conserva la última copia válida (`config.last-good.json`) y el archivo dañado (`config.invalid-*.json`). Al combinar claves compatibles de ambos idiomas se guarda el original en `config.mixed-*.json`. Si hay conflictos, revisa las opciones antes de volver a guardar.

## Contrato de datos

Cada ejecución tiene un UUID y su propia carpeta. `session.json` es UTF-8 y
contiene `schema_version` (actualmente 1), `id`, `type`, `name`, `started_at`,
`finished_at`, `result`, `profile`, `captures`, `findings` y `exports`. Cada
captura tiene UUID, hora, descripción y `file`, una ruta relativa a la carpeta.
Cada hallazgo referencia su captura y, cuando existe, la anterior. Copia toda la
carpeta para abrirla en otra computadora. Las futuras implementaciones deben
comprobar la versión antes de interpretar el manifiesto.

<a id="compilar" name="compilar"></a>

## Construcción desde el código

Para ejecutar desde el código en Windows, instala Git, Python 3.10–3.12 y Poetry 1.8.5. El primer uso de voz descarga el modelo si hace falta.

```powershell
git clone https://github.com/jessi0540/CaptoTest.git
cd CaptoTest
poetry install --with test,docs,build
poetry run pytest
poetry run captotest
```

Para generar el ZIP, cierra la aplicación, instala Java 17 y Graphviz y ajusta la ruta al JAR de PlantUML 1.2024.8. Usa una carpeta de salida libre.

```powershell
$env:PLANTUML_JAR = 'C:\tools\plantuml-1.2024.8.jar'
poetry run python scripts\build_docs.py
poetry run python scripts\download_voice_model.py
poetry run pyinstaller CaptoTest.spec
Compress-Archive -Path dist\CaptoTest-Windows\* -DestinationPath dist\CaptoTest-Windows.zip
```

La compilación toma el commit de Git. Los cambios locales pendientes pueden compartir ese identificador. Para publicar, el flujo de Windows prueba el ZIP de la etiqueta que coincide con la versión, también al actualizarla y publica ese mismo archivo. Consulta [cómo contribuir](https://github.com/jessi0540/CaptoTest/blob/main/CONTRIBUTING.md).

## Arquitectura

La interfaz Tkinter y la CLI comparten `captotest/storage.py` para sesiones y
configuración. `captotest/reports.py` genera Word, PDF y HTML; `voice.py` usa
Vosk para reconocimiento local. Los recursos y modelos se empaquetan mediante
`CaptoTest.spec`. Consulta los diagramas y sus fuentes editables abajo.

## Diagramas

<img src="../../html/uml/01-casos-de-uso.svg" alt="Casos de uso"> <a href="../../html/uml/01-casos-de-uso.puml">Ver fuente PlantUML</a>

<img src="../../html/uml/02-componentes.svg" alt="Componentes"> <a href="../../html/uml/02-componentes.puml">Ver fuente PlantUML</a>

<img src="../../html/uml/03-estados-ejecucion.svg" alt="Estados"> <a href="../../html/uml/03-estados-ejecucion.puml">Ver fuente PlantUML</a>

<img src="../../html/uml/04-secuencia-captura.svg" alt="Captura"> <a href="../../html/uml/04-secuencia-captura.puml">Ver fuente PlantUML</a>

<img src="../../html/uml/05-secuencia-hallazgo.svg" alt="Hallazgo"> <a href="../../html/uml/05-secuencia-hallazgo.puml">Ver fuente PlantUML</a>

<img src="../../html/uml/06-modelo-dominio.svg" alt="Dominio"> <a href="../../html/uml/06-modelo-dominio.puml">Ver fuente PlantUML</a>

<img src="../../html/uml/07-despliegue-local.svg" alt="Despliegue"> <a href="../../html/uml/07-despliegue-local.puml">Ver fuente PlantUML</a>

## Limitaciones conocidas

Impr Pant es el único atajo global. La aplicación no se inicia automáticamente con Windows. Queda pendiente ampliar las pruebas con micrófonos y varios monitores en equipos físicos.
