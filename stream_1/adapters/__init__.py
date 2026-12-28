"""Picks the stub or the real functions of Streams 2 and 3, from STREAM2_IMPL and STREAM3_IMPL.

There is no automatic fallback: with `real`, anything missing is an error.
"""

import importlib
from types import ModuleType

from stream_1.common.settings import get_settings

STREAM2_FUNCTIONS = ("build_features", "label_market_months", "rule_predict", "evaluate")
STREAM3_FUNCTIONS = ("apply_gate", "model_predict", "top_k_alerts", "train_model")


class AdapterError(RuntimeError):
    """The real functions were asked for but are not there."""


def stream2() -> ModuleType:
    """The module that holds the Stream 2 functions of contract 3."""
    return _load(2, get_settings().stream2_impl, STREAM2_FUNCTIONS)


def stream3() -> ModuleType:
    """The module that holds the Stream 3 functions of contract 3."""
    return _load(3, get_settings().stream3_impl, STREAM3_FUNCTIONS)


def _load(stream: int, implementation: str, functions: tuple[str, ...]) -> ModuleType:
    if implementation == "stub":
        return importlib.import_module(f"stream_1.stubs.stream{stream}_stub")
    package = f"stream_{stream}"
    name = f"{package}.contract_api"
    file = f"{package}/contract_api.py"
    try:
        module = importlib.import_module(name)
    except ModuleNotFoundError as error:
        # A package that contract_api.py itself needs is a different problem: show it as it is
        if error.name not in (package, name):
            raise
        raise AdapterError(f"STREAM{stream}_IMPL is real, but {file} does not exist") from error
    missing = [function for function in functions if not callable(getattr(module, function, None))]
    if missing:
        raise AdapterError(f"STREAM{stream}_IMPL is real, but {file} lacks: {', '.join(missing)}")
    return module
