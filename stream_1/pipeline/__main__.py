"""Command line: python -m stream_1.pipeline <command>."""

import argparse
import logging

from stream_1.db.migrations.runner import migrate


def main(argv: list[str] | None = None) -> None:
    """Run one command. Errors are not caught, so a failure gives a non-zero exit code."""
    parser = argparse.ArgumentParser(prog="python -m stream_1.pipeline")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="apply new database migrations")
    commands.add_parser("export-openapi", help="write contracts/openapi.json from the API")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.command == "migrate":
        migrate()
    elif args.command == "export-openapi":
        # Imported here so that the other commands do not load the API
        from stream_1.api.export import export_openapi

        export_openapi()


if __name__ == "__main__":
    main()
