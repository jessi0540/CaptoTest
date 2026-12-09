"""Punto de entrada gráfico y CLI bilingüe."""
import argparse
import sys
from pathlib import Path

from . import __version__, build_commit
from .i18n import LocalizedValueError


class CommandParser(argparse.ArgumentParser):
    def __init__(self, *args, language="es", **kwargs):
        self.language = language
        super().__init__(*args, **kwargs)
        if language == "es":
            self._positionals.title = "comandos"
            self._optionals.title = "opciones"

    def format_help(self):
        result = super().format_help()
        return result.replace("usage:", "uso:", 1) if self.language == "es" else result

    def format_usage(self):
        result = super().format_usage()
        return result.replace("usage:", "uso:", 1) if self.language == "es" else result

    def error(self, message):
        if self.language == "es":
            message = message.replace("the following arguments are required:", "faltan argumentos obligatorios:")
            message = message.replace("unrecognized arguments:", "argumentos no reconocidos:")
            message = message.replace("invalid choice:", "opción no válida:")
            message = message.replace("(choose from", "(elige entre")
            message = message.replace("expected one argument", "se esperaba un argumento")
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: {message}\n")


def parser(language="es"):
    english = language == "en"
    choose = lambda es, en: en if english else es
    root = CommandParser(
        prog="captotest", language=language, add_help=False,
        description=choose("CaptoTest: evidencias locales de QA", "CaptoTest: local QA evidence"),
    )
    root.add_argument("-h", "--help", "--ayuda", action="help",
                      help=choose("mostrar esta ayuda y salir", "show this help and exit"))
    root.add_argument("--language", "--idioma", choices=("es", "en"), default=language,
                      help=choose("idioma de la CLI", "CLI language"))
    root.add_argument("--version", action="version", version=f"{__version__} (commit {build_commit()})",
                      help=choose("mostrar la versión y salir", "show program version and exit"))
    commands = root.add_subparsers(dest="command", parser_class=CommandParser)

    def command(name, alias, help_text):
        sub = commands.add_parser(name, aliases=[alias], help=help_text, description=help_text,
                                  language=language, add_help=False)
        sub.add_argument("-h", "--help", "--ayuda", action="help",
                         help=choose("mostrar esta ayuda y salir", "show this help and exit"))
        sub.set_defaults(command=name)
        return sub

    command("tray", "bandeja", choose("Iniciar en la bandeja", "Start in the system tray"))
    start = command("start", "iniciar", choose("Iniciar una ejecución", "Start a run"))
    start.add_argument("--type", "--tipo", choices=("case", "caso", "defect", "defecto", "document", "documento"),
                       required=True, help=choose("tipo de ejecución", "run type"))
    start.add_argument("--name", "--nombre", required=True, help=choose("nombre", "name"))
    for name, alias in (("capture", "captura"), ("finding", "hallazgo")):
        sub = command(name, alias, choose("Capturar el monitor", "Capture the monitor"))
        sub.add_argument("--description", "--descripcion", default="", help=choose("descripción", "description"))
    command("status", "estado", choose("Mostrar la ejecución activa", "Show the active run"))
    finish = command("finish", "finalizar", choose("Finalizar la ejecución activa", "Finish the active run"))
    finish.add_argument("--result", "--resultado", required=True, help=choose("resultado", "result"))
    finish.add_argument("--report", "--reporte", choices=("none", "docx", "pdf", "html", "both", "all"),
                        default="none", help=choose("formatos del reporte", "report formats"))
    report = command("report", "reporte", choose("Exportar una ejecución guardada", "Export a saved run"))
    report.add_argument("--session", "--sesion", required=True,
                        help=choose("ruta a session.json o identificador interno", "session.json path or internal ID"))
    report.add_argument("--format", "--formato", choices=("docx", "pdf", "html", "both", "all"), default="all",
                        help=choose("formato del reporte", "report format"))
    return root


def _requested_language(argv):
    for index, value in enumerate(argv):
        if value in ("--language", "--idioma") and index + 1 < len(argv):
            return argv[index + 1]
        if value.startswith(("--language=", "--idioma=")):
            return value.split("=", 1)[1]
    return None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    from .storage import Store, config, read_json, resolve_legacy_path

    requested = _requested_language(argv)
    try:
        language = requested if requested in ("es", "en") else config().get("language", "es")
    except (ValueError, OSError, RuntimeError) as exc:
        detail = exc.localized(requested) if isinstance(exc, LocalizedValueError) else str(exc)
        print(f"Error: {detail}", file=sys.stderr)
        return 1
    args = parser(language).parse_args(argv)
    english = language == "en"
    if args.command in (None, "tray"):
        from .gui import launch
        launch(tray=args.command == "tray")
        return 0

    try:
        store = Store()
        if args.command == "start":
            kind = {"caso": "case", "defecto": "defect", "documento": "document"}.get(args.type, args.type)
            session = store.start(kind, args.name, config())
            print(f"{'Run started' if english else 'Ejecución iniciada'}: {session['name']}")
        elif args.command in ("capture", "finding"):
            store.capture(args.description, finding=args.command == "finding")
            print("Screenshot saved." if english else "Captura guardada.")
        elif args.command == "status":
            session = store.active()
            if session:
                print(f"{'Active run' if english else 'Ejecución activa'}: {session['name']}")
            else:
                print("There is no active run." if english else "No hay una ejecución activa.")
        elif args.command == "finish":
            folder, session = store.finish(args.result)
            print(f"{'Evidence saved' if english else 'Evidencia guardada'}: {folder}")
            if args.report != "none":
                from .reports import export
                for path in export(folder, session, args.report):
                    print(path)
        elif args.command == "report":
            from .reports import export
            manifest = resolve_legacy_path(Path(args.session).expanduser())
            if manifest.is_file():
                folder, session = manifest.parent, read_json(manifest)
            else:
                folder, session = store.get(args.session)
            for path in export(folder, session, args.format):
                print(path)
    except (ValueError, OSError, RuntimeError) as exc:
        detail = exc.localized(language) if isinstance(exc, LocalizedValueError) else str(exc)
        print(f"Error: {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
