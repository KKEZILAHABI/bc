"""The validate-handoff command: check one file against contract 4."""

from pathlib import Path

from stream_1.common.handoff import validate_handoff


def run_validate_handoff(kind: str, path: Path) -> None:
    """Print the result. A bad file ends the program with exit code 1."""
    problems = validate_handoff(kind, path)
    if problems:
        print(f"{path}: not a valid {kind} file")
        for problem in problems:
            print(f"  {problem}")
        raise SystemExit(1)
    print(f"{path}: valid {kind} file")
