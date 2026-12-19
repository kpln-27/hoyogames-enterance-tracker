"""A short-lived cache for one account in a scheduled collection pass."""

from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Batch:
    started: datetime
    responses: dict[str, tuple[bytes, datetime]] = field(
        default_factory=dict, repr=False
    )


current_batch: ContextVar[Batch | None] = ContextVar("current_batch", default=None)
