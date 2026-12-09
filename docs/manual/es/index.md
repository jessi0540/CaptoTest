# Manual de CaptoTest

*Español | [English](../en/index.md).*

CaptoTest es una herramienta local para documentar pruebas de software con
capturas de pantalla, descripciones por voz y reportes listos para compartir.

## Contenido

- [Inicio rápido e instalación](#primeros-pasos)
- [Capturas, casos, defectos y documentos](#evidencias-y-reportes)
- [Sesiones, archivos de evidencia y reportes](#contrato-de-datos)
- [Configuración y voz](#configuracion)
- [Solución de problemas y preguntas frecuentes](#solucion-de-problemas-y-preguntas-frecuentes)
- [Desarrollo, arquitectura y diagramas](#construccion-desde-el-codigo)
- [Cómo contribuir](https://github.com/jessi0540/CaptoTest/blob/main/CONTRIBUTING.md)

## Primeros pasos

1. Descomprime `CaptoTest-Windows.zip` y abre `CaptoTest.exe` con doble clic.
   No necesitas instalar Python ni Poetry.
2. En el menú **Archivo**, pulsa **Probar mi primera captura**, escribe el número de monitor y abre la
   carpeta indicada. Esta captura es de prueba y no pertenece a una ejecución.
   Se guarda en `Documentos\CaptoTest\Evidencias\Capturas de prueba`, salvo que
   hayas configurado otra carpeta.
3. Pulsa **Iniciar ejecución**, elige caso de prueba, defecto o documento
   general y escribe el nombre. El documento general no requiere un resultado
   de prueba y también admite el pie de página configurable.
4. Usa **Capturar pantalla** o **Marcar hallazgo** tantas veces como necesites.
5. Pulsa **Finalizar y revisar**, edita las notas, elige el resultado y crea los
   reportes.

El botón **Ayuda** abre este manual desde la carpeta instalada y sigue
funcionando si mueves la carpeta descomprimida a otra ubicación.
En el manual, el botón **Tema** alterna entre automático, claro y oscuro.

En el primer inicio puedes elegir español o inglés. En
**Configuración → Perfil → Idioma / Language** puedes cambiarlo para
los comandos de voz, el JSON, la ayuda y los reportes. Guarda y
reinicia la aplicación; los alias personalizados se conservan por idioma.
**Configuración → Perfil → Tema de la aplicación** ofrece
**Automático**, **Claro** y **Oscuro**. Automático sigue la apariencia de
aplicaciones de Windows y la opción se conserva entre sesiones.

**Ayuda → Acerca de CaptoTest** reúne los créditos y
enlaces al repositorio, contribuciones y apoyo al desarrollo.

### Elige qué quieres hacer

- **Ejecución de pruebas**. Registra casos, defectos y evidencias, y exporta reportes.
- **Modo captura**. Usa el monitor configurado, revisa la imagen y guárdala como PNG o descártala.
- **Crear documento**. Elige dónde guardar un Word en blanco, sin iniciar una
  ejecución ni añadir capturas o datos de pruebas. Después puedes abrirlo con
  una aplicación compatible con Word.

La tecla **Impr Pant** captura en la ejecución activa. Si no hay una, permite
iniciar una ejecución y capturar, o hacer una captura independiente. Si la
ejecución está pausada, reanúdala antes de capturar. Cierra los diálogos
abiertos antes de usar el atajo. Si Windows u otra aplicación ocupa la tecla,
CaptoTest lo advierte y puedes seguir usando los botones. El monitor elegido en
la captura de prueba se guarda para futuras capturas; puedes cambiarlo en
**Configuración → Evidencias**.

### Ventana principal

- **Estado actual** y el indicador de color (En espera, Activa o Pausada).
- **Ejecución de pruebas**: iniciar, capturar, marcar hallazgo, finalizar,
  pausar/reanudar y abrir evidencia.
- **Voz**: estado del micrófono, comandos activos y el botón
  **Editar comandos de voz (alias)**.
- Barra de menú: Archivo, Voz, Configuración y Ayuda.
- Si minimizas la ventana aparece el botón flotante **Maximizar CaptoTest**; no
  sale en las capturas. **Bandeja** mantiene la aplicación abierta en la bandeja
  del sistema. Cerrar la ventana termina el programa, pero conserva la ejecución
  activa.

## Evidencias y reportes

Para capturas independientes, abre **Panel de capturas**. Ahí puedes crear una
captura, ver una vista previa y abrir la imagen o su carpeta sin crear un
documento. Por defecto se guardan en `Documentos\CaptoTest\Capturas`; cambia
la carpeta en **Configuración → Evidencias**. El panel muestra los PNG de esa
carpeta; si eliges guardar una imagen en otra ubicación, no aparecerá allí.
Selecciona una o varias imágenes y pulsa **Crear documento** para generar un
caso de prueba, un defecto o un documento general en Word, PDF, HTML o todos
esos formatos. Esta opción es distinta de **Crear documento** en la ventana
principal, que crea un Word en blanco. Al terminar puedes abrir el reporte o
su carpeta. Las capturas originales y cualquier ejecución activa se conservan. **Actualizar** vuelve a
leer la carpeta, muestra el número de imágenes y mantiene la selección existente.
Para comparar dos imágenes de igual tamaño, selecciónalas con Ctrl y pulsa
**Comparar dos capturas**. El resultado resalta en rojo los píxeles distintos
e indica su porcentaje; puedes guardarlo sin modificar los originales.
En la vista previa elige **Editar manual**; en el panel selecciona una imagen y
pulsa **Editar captura**. Guarda la edición con un nombre nuevo: no se sobrescribe
la imagen original. El editor permite círculos, rectángulos, flechas, texto,
recorte, desenfoque y deshacer. La edición por voz se retiró.

Para editar capturas de una ejecución, selecciona `manual` en
**Configuración → Evidencias → Edición de capturas**. `none` no abre el editor.
El valor anterior `voice` abre el editor manual por compatibilidad.
Al guardar se conserva el original en la carpeta de la ejecución y el reporte
usa la versión editada. El desenfoque no garantiza anonimizar datos sensibles:
revisa siempre las imágenes y no compartas los originales con datos sensibles.

En **Configuración → Evidencias** puedes activar el cursor y el resaltado del
último clic. El círculo se dibuja solo si ese clic está en el monitor capturado.
Mientras la opción está activa, CaptoTest conserva únicamente la posición del
último clic fuera de su propia ventana, en memoria; no guarda un historial.
El resaltado de clics requiere la interfaz gráfica.
Al guardar una captura aparece un aviso animado y se reproduce «Captura
guardada» mediante la voz instalada en Windows. Si falla la voz, el aviso
visual sigue disponible y se informa el error en la tarjeta de micrófono.
Durante el aviso y el segundo posterior se ignora el reconocimiento para
evitar que la propia voz del programa se escriba como descripción.

Cada ejecución se guarda en su propia carpeta, por defecto en
`Documentos\CaptoTest\Evidencias`, con el patrón `{name}_{date}_{time}`. Por
ejemplo: `Renovación_2026-12-03_17-35-47`. Los reportes llevan el nombre del
caso: `Renovación.docx`, `Renovación.pdf` y `Renovación.html`. Los caracteres no
permitidos en Windows se sustituyen por `_`, y si dos ejecuciones empiezan en el
mismo segundo se añade un consecutivo a la carpeta.

En la revisión final puedes:

- Editar la descripción de cada captura y elegir el resultado o estado.
- **Crear defecto de hallazgo**: copia las capturas seleccionadas a un defecto
  relacionado; permite escribir resultados amplios y elegir severidad y criticidad,
  por separado de la prioridad.
- **Crear Word, PDF y visor HTML**, **Solo reporte HTML** o **Conservar solo
  capturas y notas**.

Para exportar más tarde usa **Abrir evidencia** y elige su `session.json`.
En el reporte HTML, abre una captura y elige **Horizontal** o **Vertical**
para cambiar la dirección del carrusel; usa las flechas para avanzar o volver.
Guardar o exportar muestra la ubicación, sin abrir el Explorador automáticamente.

### Visor HTML y modo oscuro

El reporte HTML es un único archivo con las capturas incrustadas y funciona sin
conexión. Haz clic en una captura para ampliarla; navega con ← →, acerca con `+`
y cierra con Esc.

Los identificadores internos no se muestran en los reportes. Las capturas sin
nota conservan su número y hora, sin rellenar una descripción genérica.
En HTML, los hallazgos muestran una etiqueta y enlazan la captura anterior
cuando está disponible en el reporte.

El botón **Modo oscuro** de la esquina superior alterna entre claro y oscuro, y
recuerda tu elección. Con `report_theme` en **Configuración → Reportes** eliges el
tema inicial: `auto` (sigue al sistema), `light` o `dark`.

### Encabezado y pie de los reportes

Se editan en **Configuración → Reportes** (o con el botón «Encabezado y pie de
reportes») y se aplican a Word, PDF y HTML. Tokens disponibles: `{title}`,
`{name}`, `{project}`, `{system}`, `{environment}`, `{build}`,
`{executor}`, `{date}` y `{result}`. Word y PDF añaden además el número de página.
También puedes elegir un PNG para mostrarlo junto al texto del pie. La imagen
queda incrustada en cada reporte; conserva el PNG original para crear reportes
nuevos. Si falta o no es un PNG válido, se informa el error al exportar.
El pie predeterminado para instalaciones nuevas es `CaptoTest | {project}`;
los pies configurados anteriormente se conservan y pueden cambiarse aquí.

## Micrófono y voz

Al abrir la aplicación, el micrófono y el reconocimiento local se inician solos.
Con **Activar / detener micrófono** puedes pararlos o reanudarlos. El audio se
procesa localmente y no se guarda. Sin micrófono, los botones y la CLI siguen
disponibles.

Para mejorar el reconocimiento, usa audífonos o una diadema con micrófono,
habla claramente cerca del micrófono y busca un lugar tranquilo. CaptoTest
reduce el ruido de baja frecuencia, pero no elimina voces ni todo el ruido
ambiental. El aviso inicial ofrece **Recordar más tarde** o **No volver a
mostrar**. Puedes volver a activarlo en **Configuración → Voz → Mostrar
recomendaciones de voz al iniciar**. Los botones y atajos siguen disponibles
cuando el reconocimiento no es fiable.

El ZIP incluye los modelos Vosk `vosk-model-small-es-0.42` y
`vosk-model-small-en-us-0.15` (licencia Apache 2.0). Su reconocimiento no se ha
verificado con todos los acentos. Al ejecutar desde el código, el primer uso
prepara el modelo seleccionado automáticamente (requiere internet solo esa
vez); para preparar ambos antes de compilar ejecuta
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
las frases con coma. Incluyen inicio, captura, pausa y descripción.
Los cambios se aplican sin reiniciar el micrófono. Cambiar las
frases no cambia el idioma acústico del modelo: elígelo en el perfil y reinicia
CaptoTest.

## Configuración

En una instalación nueva el perfil está en
`%LOCALAPPDATA%\CaptoTest\config.json`, las evidencias en
`Documentos\CaptoTest\Evidencias` y las capturas en `Documentos\CaptoTest\Capturas`.
Si existen carpetas de la versión anterior, se siguen usando sin mover ni duplicar
archivos; las rutas configuradas por la persona también se conservan. Si existen
ambas carpetas de configuración, la aplicación avisa y se detiene para evitar
escoger o sobrescribir datos sin autorización.
Si las carpetas anteriores ya se han renombrado a `CaptoTest`, la aplicación
reconoce las rutas antiguas de sesiones y de las opciones de carpetas e imagen
del pie, sin modificar las notas ni otras rutas personalizadas.
El archivo `config.example.json` contiene los valores iniciales. La ventana de
configuración tiene las pestañas Perfil, Evidencias, Reportes y Voz, con ayudas
emergentes y un editor JSON que valida antes de guardar.

| Campo | Qué hace |
|---|---|
| `proyecto`, `sistema`, `modulo`, `ambiente`, `compilacion`, `ejecutor`, `rol` | Datos del perfil que aparecen en los reportes |
| `modo` | `guiado` o `reunion` |
| `monitor` | Número del monitor (empieza en 1) |
| `carpeta_evidencias` | Carpeta de evidencia; vacío usa la predeterminada |
| `carpeta_capturas` | Carpeta del panel de capturas; vacío usa la predeterminada |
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

La aplicación valida conflictos de alias y el formato de nombres al guardar.
Conserva una copia válida en `config.last-good.json` y, si el JSON actual es
inválido, guarda el archivo dañado como `config.invalid-*.json`. Cada ejecución
guarda también una copia del perfil utilizado. El UUID sigue siendo el
identificador estable en los manifiestos y el índice local.
Si una versión antigua mezcla claves en español e inglés, CaptoTest reconcilia
las opciones compatibles y conserva el original como `config.mixed-*.json`.
Si las opciones se contradicen, no decide por ti: conserva los archivos e
informa del conflicto. Evita volver a abrir ejecutables antiguos.

## Solución de problemas y preguntas frecuentes

**¿Necesito Python o Word?** No para usar el ZIP ni generar reportes. Necesitas
una aplicación compatible para abrir o editar archivos Word.

**¿No funciona el micrófono?** Comprueba permisos de Windows y dispositivo de
entrada; puedes seguir usando los botones. Los modelos incluidos no requieren
descarga adicional en el ZIP.

**¿No aparece una captura en el panel?** El panel muestra los PNG de la carpeta
configurada en **Evidencias**; revisa dónde guardaste el archivo.

**¿La configuración es inválida?** Conserva las copias `config.invalid-*` y
`config.last-good.json`; no compartas esos archivos sin retirar datos privados.
Puede requerirse reparación manual si ambas copias fallan.

**¿Dónde informo un error?** Usa el [formulario de bug](https://github.com/jessi0540/CaptoTest/issues/new/choose).
Quita datos sensibles de capturas y registros antes de adjuntarlos.

## CLI de PowerShell

En el ZIP usa `.\CaptoTest-CLI.exe --idioma es --ayuda`. Desde el código usa
`poetry run captotest --idioma es --ayuda`. La CLI usa el idioma guardado por
defecto; `--idioma es` o `--language en` antes del comando cambia los mensajes
de esa ejecución. Los reportes usan el idioma guardado. Los nombres de comandos
y opciones en español e inglés funcionan en ambos idiomas:

```powershell
poetry run captotest iniciar --tipo caso --nombre "Renovación de póliza"
poetry run captotest captura --descripcion "Datos de renovación"
poetry run captotest hallazgo --descripcion "Error al confirmar"
poetry run captotest estado
poetry run captotest finalizar --resultado Fallado --reporte all
poetry run captotest reporte --sesion "C:\ruta\a\session.json" --formato html
```

`--report none` conserva solo los originales; `all` crea Word, PDF y HTML y
`both` solo Word y PDF. Si falla la exportación, los originales permanecen y
puedes reintentar con `reporte`. La CLI comparte el estado con la GUI.
Por ejemplo, el primer comando también puede escribirse
`poetry run captotest start --type case --name "Renovación de póliza"`.
Usa `captotest <comando> --ayuda` para consultar sus opciones.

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
poetry run pyinstaller --noconfirm CaptoTest.spec
Compress-Archive -Path dist\CaptoTest-Windows\* -DestinationPath dist\CaptoTest-Windows.zip
```

El renderizado de diagramas requiere Java y el JAR local de PlantUML 1.2024.8.
Quien usa el paquete recibe los SVG ya generados y no necesita Java. En
desarrollo basta `poetry install` y `poetry run captotest`, sin activar un
entorno virtual. `poetry run testtrace` sigue disponible para scripts anteriores.
El ZIP incluye `CaptoTest.exe` y `CaptoTest-CLI.exe`.
El código de la aplicación se empaqueta como bytecode de Python en lugar de
archivos fuente; esto no es cifrado ni impide la ingeniería inversa. El
repositorio sigue siendo público bajo su licencia actual.

## Arquitectura

La interfaz Tkinter y la CLI comparten `captotest/storage.py` para sesiones y
configuración. `captotest/reports.py` genera Word, PDF y HTML; `voice.py` usa
Vosk para reconocimiento local. Los recursos y modelos se empaquetan mediante
`CaptoTest.spec`. Consulta los diagramas y sus fuentes editables abajo.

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

Esta versión no implementa campos personalizados, otros atajos globales aparte
de Impr Pant, selección
visual de capturas ni inicio automático de Windows. La revisión de pantalla, voz
y múltiples monitores en hardware físico sigue siendo necesaria. El modo oscuro
del reporte aplica al HTML; Word y PDF mantienen fondo claro. Los reportes usan
el idioma seleccionado para sus etiquetas y no sustituyen la revisión visual
antes de compartir evidencia.
