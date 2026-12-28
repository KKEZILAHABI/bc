"""Command line: python -m stream_1.pipeline <command>."""

import argparse
import logging
from pathlib import Path

from stream_1.common.months import parse_month
from stream_1.common.settings import get_settings
from stream_1.db.migrations.runner import migrate

# The keys of COLUMNS in common/handoff.py, repeated so that migrate does not load pandas
HANDOFF_KINDS = ("prices", "markets", "features", "predictions", "evaluation_results")


def month_argument(text: str) -> str:
    """Check a --month value; argparse shows the message."""
    try:
        return parse_month(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def _add_pipeline_commands(commands: argparse._SubParsersAction) -> None:
    """The monthly steps, the commands that chain them, and the model commands."""
    for name, text in {
        "outcomes": "judge the market-months whose three months have passed",
        "score": "store the baseline set and the live set of a month",
        "evaluate": "compute the metrics of the matured windows",
        "train": "train on months up to M-3 and register a candidate",
    }.items():
        step = commands.add_parser(name, help=text)
        step.add_argument("--month", type=month_argument, required=True, metavar="YYYY-MM")
    run_parser = commands.add_parser("run", help="ingest, outcomes, score and evaluate")
    which = run_parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--month", type=month_argument, metavar="YYYY-MM")
    which.add_argument("--scheduled", action="store_true", help="every month not processed yet")
    replay = commands.add_parser("backfill", help="replay outcomes, score and evaluate")
    replay.add_argument(
        "--from", dest="first", type=month_argument, required=True, metavar="YYYY-MM"
    )
    replay.add_argument("--to", dest="last", type=month_argument, required=True, metavar="YYYY-MM")
    commands.add_parser("bootstrap", help="fill an empty database from the pinned file")
    promote_parser = commands.add_parser("promote", help="promote or roll back a model version")
    promote_parser.add_argument("--model-version-id", required=True, metavar="ID")
    model = commands.add_parser("import-model", help="register a model trained offline")
    model.add_argument("--path", type=Path, required=True, metavar="FILE")
    model.add_argument("--training-window", required=True, metavar="YYYY-MM..YYYY-MM")
    model.add_argument("--params-path", type=Path, required=True, metavar="FILE")
    results = commands.add_parser("import-evaluation", help="load metrics computed offline")
    results.add_argument("--path", type=Path, required=True, metavar="FILE")
    results.add_argument("--xgb-version", metavar="ID", help="the version of the xgboost rows")


def _run_pipeline_command(args: argparse.Namespace) -> None:
    """Modules are imported here so that migrate does not load pandas."""
    if args.command == "outcomes":
        from stream_1.pipeline.outcomes import outcomes

        outcomes(args.month)
    elif args.command == "score":
        from stream_1.pipeline.score import score

        score(args.month)
    elif args.command == "evaluate":
        from stream_1.pipeline.evaluate import evaluate

        evaluate(args.month)
    elif args.command == "train":
        from stream_1.pipeline.train import train

        train(args.month)
    elif args.command == "promote":
        from stream_1.pipeline.promote import promote

        promote(args.model_version_id)
    elif args.command == "import-model":
        from stream_1.pipeline.import_model import import_model

        import_model(args.path, args.training_window, args.params_path)
    elif args.command == "import-evaluation":
        from stream_1.pipeline.import_evaluation import import_evaluation

        import_evaluation(args.path, args.xgb_version)
    else:
        _run_chain(args)


def _run_chain(args: argparse.Namespace) -> None:
    """The commands that hold the pipeline lock."""
    from stream_1.pipeline import run

    try:
        if args.command == "backfill":
            run.backfill(args.first, args.last)
        elif args.command == "bootstrap":
            run.bootstrap()
        elif args.scheduled:
            run.run_scheduled()
        else:
            run.run_month(args.month)
    except run.PipelineBusyError as error:
        raise SystemExit(f"{args.command}: {error}") from error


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
    commands.add_parser("export-samples", help="write contracts/samples/ from the pinned CSV")
    handoff_parser = commands.add_parser("validate-handoff", help="check a handoff file")
    handoff_parser.add_argument("--kind", choices=HANDOFF_KINDS, required=True)
    handoff_parser.add_argument("--path", type=Path, required=True, metavar="FILE")
    _add_pipeline_commands(commands)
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
    elif args.command == "export-samples":
        from stream_1.pipeline.export_samples import export_samples

        export_samples()
    elif args.command == "validate-handoff":
        from stream_1.pipeline.validate_handoff import run_validate_handoff

        run_validate_handoff(args.kind, args.path)
    else:
        _run_pipeline_command(args)


if __name__ == "__main__":
    main()
