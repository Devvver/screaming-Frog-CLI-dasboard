from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import pandas as pd


def _clean_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    renamed = {}
    seen = {}
    for column in frame.columns:
        base = _clean_key(column)
        count = seen.get(base, 0)
        seen[base] = count + 1
        renamed[column] = base if count == 0 else f"{base}_{count+1}"
    return frame.rename(columns=renamed)


def find_column(frame: pd.DataFrame, candidates: Sequence[str]) -> Optional[str]:
    normalized = {_clean_key(column): column for column in frame.columns}
    for candidate in candidates:
        key = _clean_key(candidate)
        if key in normalized:
            return normalized[key]
    for column in frame.columns:
        compact = _clean_key(column)
        for candidate in candidates:
            if _clean_key(candidate) in compact:
                return column
    return None


def first_existing(frame: pd.DataFrame, candidates: Sequence[str]) -> Optional[str]:
    return find_column(frame, candidates)


def to_numeric(series: pd.Series) -> pd.Series:
    if series is None:
        return pd.Series(dtype="float64")
    values = series.astype(str).str.replace(r"[^\d\.-]", "", regex=True)
    values = values.replace({"": None, "nan": None, "None": None})
    return pd.to_numeric(values, errors="coerce")


def to_text(series: pd.Series) -> pd.Series:
    if series is None:
        return pd.Series(dtype="object")
    return series.astype(str).fillna("")


def to_lower(series: pd.Series) -> pd.Series:
    return to_text(series).str.strip().str.lower()


def looks_like_url(value: str) -> bool:
    return isinstance(value, str) and bool(re.match(r"^https?://", value.strip(), re.I))


def path_from_url(value: str) -> str:
    if not isinstance(value, str):
        return ""
    return value.split("?", 1)[0].split("#", 1)[0]


def extension_from_url(value: str) -> str:
    path = path_from_url(value).lower()
    match = re.search(r"\.([a-z0-9]{2,6})$", path)
    return match.group(1) if match else ""


def classify_content_type(row: pd.Series, address_col: str, content_type_col: Optional[str]) -> str:
    if content_type_col and str(row.get(content_type_col, "")).strip():
        raw = str(row.get(content_type_col, "")).lower()
        if "html" in raw:
            return "HTML"
        if "image" in raw:
            return "Image"
        if "javascript" in raw or "ecmascript" in raw:
            return "JS"
        if "css" in raw:
            return "CSS"
        if "pdf" in raw:
            return "PDF"
        if "xml" in raw:
            return "XML"
    url = str(row.get(address_col, "")).lower()
    ext = extension_from_url(url)
    if ext in {"jpg", "jpeg", "png", "gif", "webp", "svg", "avif", "bmp", "tif", "tiff"}:
        return "Image"
    if ext == "pdf":
        return "PDF"
    if ext in {"js", "mjs"}:
        return "JS"
    if ext == "css":
        return "CSS"
    if ext in {"xml", "xsl", "rss", "atom"}:
        return "XML"
    return "HTML"


def add_url_features(frame: pd.DataFrame, address_col: str, content_type_col: Optional[str]) -> pd.DataFrame:
    result = frame.copy()
    result["__address__"] = result[address_col].astype(str)
    result["__path__"] = result["__address__"].map(path_from_url)
    result["__lower__"] = result["__path__"].str.lower()
    result["__content_group__"] = result.apply(lambda row: classify_content_type(row, address_col, content_type_col), axis=1)
    result["__ext__"] = result["__address__"].map(extension_from_url)
    result["__is_http__"] = result["__address__"].str.startswith("http://", na=False)
    result["__has_params__"] = result["__address__"].str.contains(r"\?", na=False)
    result["__has_upper__"] = result["__path__"].str.contains(r"[A-Z]", na=False)
    result["__has_underscore__"] = result["__path__"].str.contains("_", na=False)
    result["__multi_slash__"] = result["__path__"].str.contains(r"//+", na=False)
    result["__word_count__"] = pd.Series(dtype="float64")
    return result


def bucket_counts(series: pd.Series, bins: List[Tuple[Optional[float], Optional[float], str]]) -> Dict[str, int]:
    values = pd.to_numeric(series, errors="coerce")
    counts: Dict[str, int] = {}
    for low, high, label in bins:
        mask = pd.Series([True] * len(values), index=values.index)
        if low is not None:
            mask &= values >= low
        if high is not None:
            mask &= values < high
        counts[label] = int(mask.fillna(False).sum())
    return counts


def top_table(frame: pd.DataFrame, columns: Sequence[str], n: int = 20) -> pd.DataFrame:
    existing = [column for column in columns if column in frame.columns]
    if not existing:
        return pd.DataFrame()
    return frame.loc[:, existing].head(n).copy()


def duplicate_mask(series: pd.Series) -> pd.Series:
    values = to_lower(series)
    return values.duplicated(keep=False) & values.ne("")


def issue_frame(frame: pd.DataFrame, mask: pd.Series, columns: Optional[Sequence[str]] = None) -> pd.DataFrame:
    if mask is None or not len(frame):
        return pd.DataFrame(columns=columns or frame.columns)
    subset = frame.loc[mask].copy()
    if columns:
        available = [column for column in columns if column in subset.columns]
        if available:
            subset = subset.loc[:, available]
    return subset


def safe_count(frame: pd.DataFrame) -> int:
    return int(len(frame)) if frame is not None else 0


def percentage(part: int, total: int) -> float:
    return round((part / total * 100.0) if total else 0.0, 2)


def summarize_by_status(frame: pd.DataFrame, status_col: Optional[str]) -> Dict[str, int]:
    if not status_col or status_col not in frame.columns:
        return {}
    values = pd.to_numeric(frame[status_col], errors="coerce")
    summary = {
        "200": int((values == 200).sum()),
        "301": int((values == 301).sum()),
        "302": int((values == 302).sum()),
        "4xx": int(values.between(400, 499).sum()),
        "404": int((values == 404).sum()),
        "410": int((values == 410).sum()),
        "5xx": int(values.between(500, 599).sum()),
    }
    return summary


def parse_bucket_label(value: float) -> str:
    if pd.isna(value):
        return "Unknown"
    if value < 500:
        return "0-500 ms"
    if value < 1000:
        return "500-1000"
    if value < 2000:
        return "1000-2000"
    return "2000+"


def normalize_schema_type(value: str) -> str:
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none"}:
        return ""
    if "/" in text:
        text = text.split("/")[-1]
    return text.replace("schema.org", "").replace("https:", "").replace("http:", "").strip(":#/ ")


def count_nonempty(series: pd.Series) -> int:
    return int(series.fillna("").astype(str).str.strip().ne("").sum())

