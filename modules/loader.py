from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Dict, Iterable, Optional

import pandas as pd


@dataclass
class LoadedFile:
    name: str
    kind: str
    dataframe: pd.DataFrame


def _clean_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def _sniff_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "cp1251", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _read_csv_bytes(data: bytes) -> pd.DataFrame:
    text = _sniff_text(data)
    sample = text[:4096]
    separators = [",", ";", "\t", "|"]
    separator = max(separators, key=lambda item: sample.count(item))
    return pd.read_csv(io.StringIO(text), sep=separator, engine="python")


def _read_excel_bytes(data: bytes) -> pd.DataFrame:
    return pd.read_excel(io.BytesIO(data))


def detect_kind(filename: str, columns: Iterable[str]) -> str:
    name = filename.lower()
    cols = {_clean_key(column) for column in columns}

    if "redirectchain" in name or "redirect chain" in name:
        return "redirect_chains"
    if "responsecode" in name:
        return "response_codes"
    if "canon" in name:
        return "canonicals"
    if "inlink" in name:
        return "inlinks"
    if "outlink" in name:
        return "outlinks"
    if "image" in name:
        return "images"
    if "schema" in name or "structured" in name:
        return "schema"
    if "sitemap" in name:
        return "sitemap"
    if "internal" in name:
        return "internal_all"

    if {"address", "statuscode"}.issubset(cols):
        return "internal_all"
    if {"address", "alttext"}.issubset(cols):
        return "images"
    if {"address", "contenttype"}.issubset(cols):
        return "response_codes"
    if {"address", "canoncallinkelement1"}.issubset(cols):
        return "canonicals"

    return "generic"


def load_file(name: str, data: bytes) -> LoadedFile:
    suffix = name.lower().rsplit(".", 1)[-1] if "." in name else ""
    if suffix in {"xlsx", "xls"}:
        dataframe = _read_excel_bytes(data)
    else:
        dataframe = _read_csv_bytes(data)
    kind = detect_kind(name, dataframe.columns)
    return LoadedFile(name=name, kind=kind, dataframe=dataframe)


def load_many(files: Iterable) -> Dict[str, LoadedFile]:
    loaded: Dict[str, LoadedFile] = {}
    for file_obj in files:
        loaded[file_obj.name] = load_file(file_obj.name, file_obj.read())
    return loaded

