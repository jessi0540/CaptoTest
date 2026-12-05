# Manual de TestTrace

*Manual en español. [English version](../en/index.md).* **by JEB**

TestTrace es una herramienta local para documentar pruebas de software con
capturas de pantalla, descripciones por voz y reportes listos para compartir.

## Primeros pasos

1. Descomprime `TestTrace-Windows.zip` y abre `TestTrace.exe` con doble clic.
   No necesitas instalar Python ni Poetry.
2. En el menú **Archivo**, pulsa **Probar mi primera captura**, escribe el número de monitor y abre la
   carpeta indicada. Esta captura es de prueba y no pertenece a una ejecución.
   Se guarda en `Documentos\TestTrace\Evidencias\Capturas de prueba`, salvo que
   hayas configurado otra carpeta.
3. Pulsa **Iniciar ejecución**, elige caso de prueba, defecto o documento
   general y escribe el nombre. El documento general no requiere un resultado
   de prueba y también admite el pie de página configurable.
4. Usa **Capturar pantalla** o **Marcar hallazgo** tantas veces como necesites.
5. Pulsa **Finalizar y revisar**, edita las notas, elige el resultado y crea los
   reportes.

El botón **Ayuda** abre este manual desde la carpeta instalada y sigue
funcionando si mueves la carpeta descomprimida a otra ubicación.

### Elige qué quieres hacer

- **Ejecución de pruebas**. Registra casos, defectos y evidencias, y exporta reportes.
- **Modo captura**. Elige un monitor, revisa la imagen y guárdala como PNG donde prefieras o descártala.
- **Crear documento**. Guarda un Word (.docx) en blanco y ábrelo para editarlo.

### Ventana principal

- **Estado actual** y el indicador de color (En espera, Activa o Pausada).
- **Ejecución de pruebas**: iniciar, capturar, marcar hallazgo, finalizar,
  pausar/reanudar y abrir evidencia.
- **Voz**: estado del micrófono, comandos activos y el botón
  **Editar comandos de voz (alias)**.
- Barra de menú: Archivo, Voz, Configuración y Ayuda.
- Si minimizas la ventana aparece el botón flotante **Maximizar TestTrace**; no
  sale en las capturas. **Bandeja** mantiene la aplicación abierta en la bandeja
  del sistema. Cerrar la ventana termina el programa, pero conserva la ejecución
  activa.

## Evidencias y reportes

Para capturas independientes, abre **Panel de capturas**. Ahí puedes crear una
captura, ver una vista previa y abrir la imagen o su carpeta sin crear un
documento. Por defecto se guardan en `Documentos\TestTrace\Capturas`; cambia
la carpeta en **Configuración → Evidencias**. El panel muestra los PNG de esa
carpeta; si eliges guardar una imagen en otra ubicación, no aparecerá allí.
Al guardar una captura aparece un aviso animado y se reproduce «Captura
guardada» mediante la voz instalada en Windows. Si falla la voz, el aviso
visual sigue disponible y se informa el error en la tarjeta de micrófono.
Durante el aviso y el segundo posterior se ignora el reconocimiento para
evitar que la propia voz del programa se escriba como descripción.

Cada ejecución se guarda en su propia carpeta, por defecto en
`Documentos\TestTrace\Evidencias`, con el patrón `{name}_{date}_{time}`. Por
ejemplo: `Renovación_2026-12-03_17-35-47`. Los reportes llevan el nombre del
caso: `Renovación.docx`, `Renovación.pdf` y `Renovación.html`. Los caracteres no
permitidos en Windows se sustituyen por `_`, y si dos ejecuciones empiezan en el
mismo segundo se añade un consecutivo a la carpeta.

En la revisión final puedes:

- Editar la descripción de cada captura y elegir el resultado o estado.
- **Crear defecto de hallazgo**: copia las capturas seleccionadas a un defecto
  relacionado.
- **Crear Word, PDF y visor HTML**, **Solo reporte HTML** o **Conservar solo
  capturas y notas**.

Para exportar más tarde usa **Abrir evidencia** y elige su `session.json`.

### Visor HTML y modo oscuro

El reporte HTML es un único archivo con las capturas incrustadas y funciona sin
conexión. Haz clic en una captura para ampliarla; navega con ← →, acerca con `+`
y cierra con Esc.

Los identificadores internos no se muestran en los reportes. Las capturas sin
nota conservan su número y hora, sin rellenar una descripción genérica.

El botón **Modo oscuro** de la esquina superior alterna entre claro y oscuro, y
recuerda tu elección. Con `report_theme` en **Configuración → Reportes** eliges el
tema inicial: `auto` (sigue al sistema), `light` o `dark`.

### Encabezado y pie de los reportes

Se editan en **Configuración → Reportes** (o con el botón «Encabezado y pie de
reportes») y se aplican a Word, PDF y HTML. Tokens disponibles: `{title}`,
`{name}`, `{project}`, `{system}`, `{environment}`, `{build}`,
`{executor}`, `{date}` y `{result}`. Word y PDF añaden además el número de página.

## Micrófono y voz

Al abrir la aplicación, el micrófono y el reconocimiento local se inician solos.
Con **Activar / detener micrófono** puedes pararlos o reanudarlos. El audio se
procesa localmente y no se guarda. Sin micrófono, los botones y la CLI siguen
disponibles.

El modelo Vosk `vosk-model-small-es-0.42` (unos 39 MB, licencia Apache 2.0) viene
incluido en el ZIP. Es español general y no se ha verificado con acento de
México. Al ejecutar desde el código, el primer uso lo prepara automáticamente
(requiere internet solo esa vez); para prepararlo antes de compilar ejecuta
`poetry run python scripts\download_voice_model.py`.

### Flujo por voz

1. Di «iniciar ejecución».
2. Elige el tipo: «caso de prueba» o «crear defecto».
3. Dicta el nombre y di «guardar ejecución».
4. Después puedes decir «captura», «marcar hallazgo», «pausar», «reanudar» o
   «finalizar». Finalizar guarda la descripción pendiente y abre la revisión.

### Modo guiado y modo reunión

- **Modo guiado**: tras cada captura se abre el campo de descripción. Dicta la
  nota y di «guardar descripción» u «omitir descripción» para cerrarlo; los
  botones siguen disponibles.
- **Modo reunión**: no se abre ningún cuadro y la captura continúa sin
  interrupciones. Las notas se agregan en la revisión final.

En **Configuración → Evidencias** puedes desactivar las solicitudes de
descripción. En el cuadro de descripción también puedes dejar de solicitarlas
solo durante la ejecución actual o para la actual y las futuras. El texto ya
escrito se conserva.

### Cambiar los comandos

Pulsa **Editar comandos de voz (alias)** o abre **Configuración → Voz** y separa
las frases con coma. Los grupos son `start`, `case`, `defect`, `save_name`,
`capture`, `finding`, `pause`, `resume`, `finish`, `save_description` y
`skip_description`. Los cambios se aplican sin reiniciar el micrófono. Cambiar
las frases no cambia el idioma acústico del modelo (español).

## Configuración

El perfil real está en `%LOCALAPPDATA%\TestTrace\config.json`; el archivo
`config.example.json` contiene los valores iniciales. La ventana de
configuración tiene las pestañas Perfil, Evidencias, Reportes y Voz, con ayudas
emergentes y un editor JSON que valida antes de guardar.

| Campo | Qué hace |
|---|---|
| `project`, `system`, `module`, `environment`, `build`, `executor`, `role` | Datos del perfil que aparecen en los reportes |
| `mode` | `guided` o `meeting` |
| `monitor` | Número del monitor (empieza en 1) |
| `evidence_dir` | Carpeta de evidencia; vacío usa la predeterminada |
| `screenshots_dir` | Carpeta del panel de capturas; vacío usa la predeterminada |
| `folder_pattern` | Nombre de carpeta; admite `{name}`, `{date}`, `{time}` y `{number}` |
| `report_header`, `report_footer` | Encabezado y pie de los reportes |
| `report_theme` | `auto`, `light` o `dark` para el reporte HTML |
| `capture_descriptions` | Solicita descripciones en modo guiado si es `true` |
| `voice_model` | Opcional y avanzado; déjalo vacío para usar el modelo incluido |
| `aliases` | Frases de los comandos de voz |

La aplicación valida conflictos de alias y el formato de nombres al guardar.
Conserva una copia válida en `config.last-good.json` y, si el JSON actual es
inválido, guarda el archivo dañado como `config.invalid-*.json`. Cada ejecución
guarda también una copia del perfil utilizado. El UUID sigue siendo el
identificador estable en los manifiestos y el índice local.

## CLI de PowerShell

En la carpeta descomprimida usa `.\TestTrace-CLI.exe --help`. Desde el código usa
`poetry run testtrace`:

```powershell
poetry run testtrace start --type case --name "Renovación de póliza"
poetry run testtrace capture --description "Datos de renovación"
poetry run testtrace finding --description "Error al confirmar"
poetry run testtrace status
poetry run testtrace finish --result Fallado --report all
poetry run testtrace report --session "C:\ruta\a\session.json" --format html
```

`--report none` conserva solo los originales; `all` crea Word, PDF y HTML y
`both` solo Word y PDF. Si falla la exportación, los originales permanecen y
puedes reintentar con `report`. La CLI comparte el estado con la GUI.

## Contrato de datos

Cada ejecución tiene un UUID y su propia carpeta. `session.json` es UTF-8 y
contiene `schema_version` (actualmente 1), `id`, `type`, `name`, `started_at`,
`finished_at`, `result`, `profile`, `captures`, `findings` y `exports`. Cada
captura tiene UUID, hora, descripción y `file`, una ruta relativa a la carpeta.
Cada hallazgo referencia su captura y, cuando existe, la anterior. Copia toda la
carpeta para abrirla en otra computadora. Las futuras implementaciones deben
comprobar la versión antes de interpretar el manifiesto.

## Construcción desde el código

Requiere Windows, Python 3.10–3.12 y Poetry 1.8.5.

```powershell
poetry install --with test,docs,build
poetry run pytest
$env:PLANTUML_JAR = 'C:\ruta\plantuml-1.2024.8.jar'
poetry run python scripts\build_docs.py
poetry run python scripts\download_voice_model.py
poetry run pyinstaller --noconfirm TestTrace.spec
Compress-Archive -Path dist\TestTrace-Windows\* -DestinationPath dist\TestTrace-Windows.zip
```

El renderizado de diagramas requiere Java y el JAR local de PlantUML 1.2024.8.
Quien usa el paquete recibe los SVG ya generados y no necesita Java. En
desarrollo basta `poetry install` y `poetry run testtrace`, sin activar un
entorno virtual.

## Diagramas

El manual incluye los diagramas en español; la versión en inglés usa sus propias
versiones traducidas.

<img src="../uml/01-casos-de-uso.svg" alt="Casos de uso"> <a href="../uml/01-casos-de-uso.puml">Ver fuente PlantUML</a>

<img src="../uml/02-componentes.svg" alt="Componentes"> <a href="../uml/02-componentes.puml">Ver fuente PlantUML</a>

<img src="../uml/03-estados-ejecucion.svg" alt="Estados"> <a href="../uml/03-estados-ejecucion.puml">Ver fuente PlantUML</a>

<img src="../uml/04-secuencia-captura.svg" alt="Captura"> <a href="../uml/04-secuencia-captura.puml">Ver fuente PlantUML</a>

<img src="../uml/05-secuencia-hallazgo.svg" alt="Hallazgo"> <a href="../uml/05-secuencia-hallazgo.puml">Ver fuente PlantUML</a>

<img src="../uml/06-modelo-dominio.svg" alt="Dominio"> <a href="../uml/06-modelo-dominio.puml">Ver fuente PlantUML</a>

<img src="../uml/07-despliegue-local.svg" alt="Despliegue"> <a href="../uml/07-despliegue-local.puml">Ver fuente PlantUML</a>

## Limitaciones conocidas

Esta versión no implementa campos personalizados, atajos globales, selección
visual de capturas ni inicio automático de Windows. La revisión de pantalla, voz
y múltiples monitores en hardware físico sigue siendo necesaria. El modo oscuro
del reporte aplica al HTML; Word y PDF mantienen fondo claro. Los reportes están
en español y no sustituyen la revisión visual antes de compartir evidencia.
