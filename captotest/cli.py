"""Punto de entrada gráfico y CLI."""
import argparse
import sys
from pathlib import Path

from . import __version__


def parser():
    root = argparse.ArgumentParser(prog="captotest", description="CaptoTest: evidencias locales de QA")
    root.add_argument("--version", action="version", version=__version__)
    commands = root.add_subparsers(dest="command")
    commands.add_parser("tray", help="Iniciar en la bandeja")
    start = commands.add_parser("start", help="Iniciar una ejecución")
    start.add_argument("--type", choices=("case", "defect", "document"), required=True)
    start.add_argument("--name", required=True)
    for name in ("capture", "finding"):
        command = commands.add_parser(name, help="Capturar el monitor")
        command.add_argument("--description", default="")
    commands.add_parser("status", help="Mostrar la ejecución activa")
    finish = commands.add_parser("finish", help="Finalizar la ejecución activa")
    finish.add_argument("--result", required=True)
    finish.add_argument("--report", choices=("none", "docx", "pdf", "html", "both", "all"), default="none")
    report = commands.add_parser("report", help="Exportar una ejecución guardada")
    report.add_argument("--session", required=True, help="Ruta a session.json o identificador interno")
    report.add_argument("--format", choices=("docx", "pdf", "html", "both", "all"), default="all")
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    if args.command in (None, "tray"):
        from .gui import launch
        launch(tray=args.command == "tray")
        return 0

    from .storage import Store, config, read_json, resolve_legacy_path
    try:
        store = Store()
        if args.command == "start":
            session = store.start(args.type, args.name, config())
            print(f"Ejecución iniciada: {session['name']}")
        elif args.command in ("capture", "finding"):
            store.capture(args.description, finding=args.command == "finding")
            print("Captura guardada.")
        elif args.command == "status":
            session = store.active()
            print(f"Ejecución activa: {session['name']}" if session else "No hay una ejecución activa.")
        elif args.command == "finish":
            folder, session = store.finish(args.result)
            print(f"Evidencia guardada: {folder}")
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
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
