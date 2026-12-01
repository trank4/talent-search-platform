"""Conversion layer. Importing the package registers all converters by suffix."""

from __future__ import annotations

from . import docx_converter as docx_converter  # noqa: F401  (register side effects)
from . import pdf_converter as pdf_converter  # noqa: F401  (register side effects)
from .base import CONVERTERS, ConvertedDoc, FormatConverter, convert_file, file_sha256
from .normalize import normalize

__all__ = [
    "CONVERTERS",
    "ConvertedDoc",
    "FormatConverter",
    "convert_file",
    "file_sha256",
    "normalize",
]
