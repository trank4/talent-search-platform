"""Converter interface, the ConvertedDoc record, and the suffix-keyed registry (PLAN §5).

Adding a new input format = one new FormatConverter subclass that calls ``register``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from .quality import Route


@dataclass
class ConvertedDoc:
    path: Path
    sha256: str  # of the raw file bytes
    markdown: str  # normalized text sent to the model on the "markdown" route
    route: Route  # "pdf" = lossy text, so the original file is sent instead


class FormatConverter(ABC):
    suffixes: tuple[str, ...]

    @abstractmethod
    def convert(self, path: Path) -> ConvertedDoc: ...


CONVERTERS: dict[str, FormatConverter] = {}


def register(converter: FormatConverter) -> FormatConverter:
    """Register a converter instance under each of its suffixes (lowercased)."""

    for suffix in converter.suffixes:
        CONVERTERS[suffix.lower()] = converter
    return converter


def file_sha256(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def convert_file(path: Path) -> ConvertedDoc:
    """Dispatch to the converter registered for the file's suffix."""

    converter = CONVERTERS.get(path.suffix.lower())
    if converter is None:
        raise ValueError(f"No converter registered for suffix {path.suffix!r}")
    return converter.convert(path)
