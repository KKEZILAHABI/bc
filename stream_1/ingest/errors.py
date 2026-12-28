"""The error raised when source data cannot be used."""


class IngestError(RuntimeError):
    """The source is missing, changed, unreachable or not in the agreed form."""
