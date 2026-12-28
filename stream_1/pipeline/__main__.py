"""Command line: python -m stream_1.pipeline <command>."""

import argparse
import logging

from stream_1.common.months import parse_month
from stream_1.common.settings import get_settings
from stream_1.db.migrations.runner import migrate


def month_argument(text: str) -> str:
    """Check a --month value; argparse shows the message."""
    try:
        return parse_month(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def main(argv: list[str] | None = None) -> None:
    """Run one command. Errors are not caught, so a failure gives a non-zero exit code."""
    parser = argparse.ArgumentParser(prog="python -m stream_1.pipeline")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="apply new database migrations")
    commands.add_parser("export-openapi", help="write contracts/openapi.json from the API")
    ingest_parser = commands.add_parser("ingest", help="load new maize prices")
    ingest_parser.add_argument("--month", type=month_argument, required=True, metavar="YYYY-MM")
    ingest_parser.add_argument(
        "--source", choices=["pinned", "hdx"], help="default: DATA_SOURCE in the environment"
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.command == "migrate":
        migrate()
    elif args.command == "export-openapi":
        # Imported here so that the other commands do not load the API
        from stream_1.api.export import export_openapi

        export_openapi()
    elif args.command == "ingest":
        # Imported here so that migrate does not load pandas
        from stream_1.pipeline.ingest import ingest

        ingest(args.month, args.source or get_settings().data_source)


if __name__ == "__main__":
    main()
