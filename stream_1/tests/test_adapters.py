"""Choosing between the stubs and the real functions."""

import sys
from collections.abc import Callable, Iterator
from types import ModuleType

import pytest

from stream_1 import adapters
from stream_1.common.settings import get_settings
from stream_1.stubs import stream2_stub, stream3_stub

STREAMS = [
    (2, adapters.stream2, adapters.STREAM2_FUNCTIONS, stream2_stub),
    (3, adapters.stream3, adapters.STREAM3_FUNCTIONS, stream3_stub),
]
Load = Callable[[], ModuleType]


@pytest.fixture(autouse=True)
def fresh_settings() -> Iterator[None]:
    """Settings are cached per process, so read them again before and after each test."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.parametrize(("stream", "load", "functions", "stub"), STREAMS)
def test_stub_is_the_default_and_is_complete(
    monkeypatch: pytest.MonkeyPatch,
    stream: int,
    load: Load,
    functions: tuple[str, ...],
    stub: ModuleType,
) -> None:
    monkeypatch.delenv(f"STREAM{stream}_IMPL", raising=False)
    assert load() is stub
    assert all(callable(getattr(stub, function)) for function in functions)


@pytest.mark.parametrize("missing", ["folder", "file"])
@pytest.mark.parametrize(("stream", "load", "functions", "stub"), STREAMS)
def test_real_without_the_other_stream_is_a_clear_error(
    monkeypatch: pytest.MonkeyPatch,
    stream: int,
    load: Load,
    functions: tuple[str, ...],
    stub: ModuleType,
    missing: str,
) -> None:
    monkeypatch.setenv(f"STREAM{stream}_IMPL", "real")
    package = f"stream_{stream}"
    # None in sys.modules makes Python act as if the module does not exist
    monkeypatch.delitem(sys.modules, f"{package}.contract_api", raising=False)
    gone = package if missing == "folder" else f"{package}.contract_api"
    monkeypatch.setitem(sys.modules, gone, None)
    message = f"STREAM{stream}_IMPL is real, but stream_{stream}/contract_api.py does not exist"
    with pytest.raises(adapters.AdapterError, match=message):
        load()


@pytest.mark.parametrize(("stream", "load", "functions", "stub"), STREAMS)
def test_real_needs_every_function(
    monkeypatch: pytest.MonkeyPatch,
    stream: int,
    load: Load,
    functions: tuple[str, ...],
    stub: ModuleType,
) -> None:
    monkeypatch.setenv(f"STREAM{stream}_IMPL", "real")
    real = ModuleType(f"stream_{stream}.contract_api")
    monkeypatch.setitem(sys.modules, f"stream_{stream}", ModuleType(f"stream_{stream}"))
    monkeypatch.setitem(sys.modules, f"stream_{stream}.contract_api", real)
    for function in functions[:-1]:
        setattr(real, function, lambda: None)
    with pytest.raises(adapters.AdapterError, match=f"lacks: {functions[-1]}$"):
        load()
    setattr(real, functions[-1], lambda: None)
    assert load() is real
