from __future__ import annotations

import io
import json
import os
import re
import zipfile
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse
import pandas as pd

from modules.metrics import (
    add_url_features,
    duplicate_mask,
    find_column,
    normalize_columns,
    normalize_schema_type,
    to_numeric,
    to_text,
)


def safe_len(value: Any) -> int:
    if value is None or pd.isna(value):
        return 0
    text = str(value).strip()
    if text.lower() in {"nan", "none", ""}:
        return 0
    return len(text)


def split_multi_value(value: Any) -> List[str]:
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none"}:
        return []
    parts = re.split(r"[|,;]\s*", text)
    return [part.strip() for part in parts if part.strip()]


def parse_url_host_path(value: str) -> Tuple[str, str]:
    try:
        parsed = urlparse(str(value))
        return parsed.netloc.lower(), parsed.path.lower()
    except Exception:
        return "", ""


def build_core_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize columns and enrich url features."""
    norm_df = normalize_columns(df.copy())
    addr_col = find_column(norm_df, ["address", "url"])
    ct_col = find_column(norm_df, ["contenttype", "content type"])
    
    if not addr_col:
        raise ValueError("Could not find Address/URL column in the CSV.")
        
    enriched = add_url_features(norm_df, addr_col, ct_col)
    return enriched


def analyze_crawl(internal_csv: str, images_csv: Optional[str], exports_dir: str) -> Dict[str, Any]:
    """
    Main analysis function.
    Reads internal CSV (and optionally images CSV), calculates 30+ metrics,
    exports issue sheets to exports_dir, and builds ZIP archive.
    """
    os.makedirs(exports_dir, exist_ok=True)

    # 1. Load data
    if not os.path.exists(internal_csv):
        raise FileNotFoundError(f"Internal crawl file not found: {internal_csv}")
        
    raw_internal = pd.read_csv(internal_csv, sep=None, engine="python", on_bad_lines="skip")
    df = build_core_dataframe(raw_internal)
    
    # Optional images dataset
    images_df = None
    if images_csv and os.path.exists(images_csv):
        raw_images = pd.read_csv(images_csv, sep=None, engine="python", on_bad_lines="skip")
        images_df = normalize_columns(raw_images.copy())

    # 2. Extract column mappings
    cols = {
        "address": find_column(df, ["address", "url"]),
        "status": find_column(df, ["statuscode", "status code", "status"]),
        "indexability": find_column(df, ["indexability"]),
        "indexability_status": find_column(df, ["indexabilitystatus", "indexability status"]),
        "crawl_depth": find_column(df, ["crawldepth", "crawl depth"]),
        "title": find_column(df, ["title1", "title"]),
        "meta": find_column(df, ["metadescription1", "meta description 1", "metadescription", "meta description"]),
        "h1": find_column(df, ["h11", "h1-1", "h1 1", "h1"]),
        "h2": find_column(df, ["h21", "h2-1", "h2 1", "h2"]),
        "canonical": find_column(df, ["canonicallinkelement1", "canonical link element 1", "canonical"]),
        "word_count": find_column(df, ["wordcount", "word count"]),
        "inlinks": find_column(df, ["inlinks", "in links"]),
        "outlinks": find_column(df, ["outlinks", "out links"]),
        "external_outlinks": find_column(df, ["externaloutlinks", "external outlinks", "external out links", "external"]),
        "response_time": find_column(df, ["responsetime", "response time"]),
        "content_type": find_column(df, ["contenttype", "content type"]),
        "size": find_column(df, ["sizebytes", "size (bytes)", "size"]),
        "in_sitemap": find_column(df, ["inxmlsitemap", "in xml sitemap", "sitemap"]),
        "schema": find_column(df, ["structureddatatype", "schema type", "structured data type", "schematype"]),
        "jsonld": find_column(df, ["jsonld", "json-ld", "json ld"]),
        "redirect_chain": find_column(df, ["redirectchain", "redirect chain"]),
        "redirect_count": find_column(df, ["redirectcount", "redirect count"]),
        # OpenGraph columns
        "og_title": find_column(df, ["ogtitle", "og:title"]),
        "og_desc": find_column(df, ["ogdescription", "og:description"]),
        "og_image": find_column(df, ["ogimage", "og:image"]),
        # Twitter card columns
        "twitter_card": find_column(df, ["twittercard", "twitter:card"]),
        "twitter_title": find_column(df, ["twittertitle", "twitter:title"]),
        "twitter_desc": find_column(df, ["twitterdescription", "twitter:description"]),
        "twitter_image": find_column(df, ["twitterimage", "twitter:image"]),
        # PageSpeed / Core Web Vitals columns
        "lcp": find_column(df, ["largestcontentfulpaint", "lcp"]),
        "cls": find_column(df, ["cumulativelayoutshift", "cls"]),
        "fid": find_column(df, ["firstinputdelay", "fid"]),
        "inp": find_column(df, ["interactiontonextpaint", "inp"]),
        # Google Search Console columns
        "gsc_clicks": find_column(df, ["googlesearchconsoleclicks", "search console clicks", "clicks"]),
        "gsc_impressions": find_column(df, ["googlesearchconsoleimpressions", "search console impressions", "impressions"]),
        "gsc_ctr": find_column(df, ["googlesearchconsolectr", "search console ctr", "ctr"]),
        "gsc_position": find_column(df, ["googlesearchconsoleaverageposition", "search console average position", "average position", "position"]),
        # Google Analytics 4 columns
        "ga4_sessions": find_column(df, ["googleanalytics4sessions", "analytics sessions", "sessions"]),
        "ga4_users": find_column(df, ["googleanalytics4users", "analytics users", "users"]),
    }

    # 3. Clean and prepare values
    addr = cols["address"]
    status = cols["status"]
    
    df["__address__"] = df[addr].astype(str) if addr else ""
    df["__address_host__"] = df["__address__"].map(lambda val: parse_url_host_path(val)[0])
    df["__address_path__"] = df["__address__"].map(lambda val: parse_url_host_path(val)[1])
    df["__status_num__"] = to_numeric(df[status]) if status else pd.Series(dtype="float64")
    df["__crawl_depth__"] = to_numeric(df[cols["crawl_depth"]]) if cols["crawl_depth"] else pd.Series(dtype="float64")
    df["__word_count__"] = to_numeric(df[cols["word_count"]]) if cols["word_count"] else pd.Series(dtype="float64")
    df["__inlinks__"] = to_numeric(df[cols["inlinks"]]) if cols["inlinks"] else pd.Series(dtype="float64")
    df["__outlinks__"] = to_numeric(df[cols["outlinks"]]) if cols["outlinks"] else pd.Series(dtype="float64")
    df["__external_outlinks__"] = to_numeric(df[cols["external_outlinks"]]) if cols["external_outlinks"] else pd.Series(dtype="float64")
    df["__gsc_clicks__"] = to_numeric(df[cols["gsc_clicks"]]) if cols["gsc_clicks"] else pd.Series(dtype="float64")
    df["__gsc_impressions__"] = to_numeric(df[cols["gsc_impressions"]]) if cols["gsc_impressions"] else pd.Series(dtype="float64")
    df["__gsc_ctr__"] = to_numeric(df[cols["gsc_ctr"]]) if cols["gsc_ctr"] else pd.Series(dtype="float64")
    df["__gsc_position__"] = to_numeric(df[cols["gsc_position"]]) if cols["gsc_position"] else pd.Series(dtype="float64")
    df["__ga4_sessions__"] = to_numeric(df[cols["ga4_sessions"]]) if cols["ga4_sessions"] else pd.Series(dtype="float64")
    df["__ga4_users__"] = to_numeric(df[cols["ga4_users"]]) if cols["ga4_users"] else pd.Series(dtype="float64")
    df["__response_time__"] = to_numeric(df[cols["response_time"]]) if cols["response_time"] else pd.Series(dtype="float64")
    df["__size__"] = to_numeric(df[cols["size"]]) if cols["size"] else pd.Series(dtype="float64")
    df["__title__"] = df[cols["title"]].fillna("").astype(str) if cols["title"] else ""
    df["__meta__"] = df[cols["meta"]].fillna("").astype(str) if cols["meta"] else ""
    df["__h1__"] = df[cols["h1"]].fillna("").astype(str) if cols["h1"] else ""
    df["__h2__"] = df[cols["h2"]].fillna("").astype(str) if cols["h2"] else ""
    
    # 4. Filter lists
    html_mask = df["__content_group__"] == "HTML"
    image_mask = df["__content_group__"] == "Image"
    pdf_mask = df["__content_group__"] == "PDF"

    # 5. Calculate Metrics
    metrics: Dict[str, Any] = {}
    
    metrics["total_urls"] = len(df)
    metrics["html_pages"] = int(html_mask.sum())
    metrics["images"] = int(image_mask.sum())
    metrics["pdfs"] = int(pdf_mask.sum())
    
    # Status codes
    st_codes = df["__status_num__"]
    metrics["status_3xx"] = int(st_codes.between(300, 399).sum())
    metrics["status_4xx"] = int(st_codes.between(400, 499).sum())
    metrics["status_5xx"] = int(st_codes.between(500, 599).sum())
    
    # Indexation
    idx_col = cols["indexability"] or cols["indexability_status"]
    if idx_col:
        idx_vals = df[idx_col].fillna("").astype(str).str.lower()
        metrics["noindex"] = int(idx_vals.str.contains("noindex").sum())
        metrics["canonicalised"] = int(idx_vals.str.contains("canonical").sum())
    else:
        metrics["noindex"] = 0
        metrics["canonicalised"] = 0
        
    # Redirect chains
    red_count_col = cols["redirect_count"]
    red_chain_col = cols["redirect_chain"]
    if red_count_col:
        metrics["redirect_chains"] = int((to_numeric(df[red_count_col]) > 0).sum())
    elif red_chain_col:
        metrics["redirect_chains"] = int(df[red_chain_col].fillna("").astype(str).str.strip().ne("").sum())
    else:
        metrics["redirect_chains"] = int(st_codes.isin([301, 302, 307, 308]).sum())
        
    # Orphan pages
    inlinks = df["__inlinks__"]
    metrics["orphan_pages"] = int((inlinks.fillna(0) == 0).sum())
    
    # Missing Elements (computed on HTML pages)
    html_df = df[html_mask]
    metrics["missing_title"] = int(html_df["__title__"].str.strip().eq("").sum())
    metrics["missing_desc"] = int(html_df["__meta__"].str.strip().eq("").sum())
    metrics["missing_h1"] = int(html_df["__h1__"].str.strip().eq("").sum())
    metrics["missing_h2"] = int(html_df["__h2__"].str.strip().eq("").sum())
    
    # Duplicates (computed on HTML pages)
    metrics["duplicate_title"] = int(duplicate_mask(html_df["__title__"]).sum())
    metrics["duplicate_h1"] = int(duplicate_mask(html_df["__h1__"]).sum())
    metrics["duplicate_desc"] = int(duplicate_mask(html_df["__meta__"]).sum())
    
    # Thin content (Word count < 200 on HTML)
    metrics["thin_content"] = int((html_df["__word_count__"].fillna(0) < 200).sum())
    
    # Slow pages (Response time >= 2000 ms)
    metrics["slow_pages"] = int((df["__response_time__"].fillna(0) >= 2000).sum())
    
    # Large images (> 100 KB)
    # Check images_df if provided, else use main image content group
    if images_df is not None:
        img_size_col = find_column(images_df, ["sizebytes", "size"])
        if img_size_col:
            metrics["large_images"] = int((to_numeric(images_df[img_size_col]).fillna(0) > 100 * 1024).sum())
        else:
            metrics["large_images"] = 0
    else:
        metrics["large_images"] = int((df[image_mask]["__size__"].fillna(0) > 100 * 1024).sum())
        
    # Pages outside Sitemap
    sitemap_col = cols["in_sitemap"]
    if sitemap_col:
        sitemap_vals = df[sitemap_col].fillna("").astype(str).str.lower()
        metrics["outside_sitemap"] = int(sitemap_vals.str.contains("no|false|0").sum() + sitemap_vals.eq("").sum())
    else:
        metrics["outside_sitemap"] = 0
        
    # Schema.org presence
    schema_col = cols["schema"]
    if schema_col:
        has_schema = df[schema_col].fillna("").astype(str).str.strip().ne("")
        metrics["schema_present"] = int(has_schema.sum())
        
        # Count types
        all_types = []
        for val in df[schema_col].fillna("").astype(str):
            types = [normalize_schema_type(t) for t in split_multi_value(val)]
            all_types.extend([t for t in types if t])
        metrics["schema_types"] = dict(Counter(all_types).most_common(15))
    else:
        metrics["schema_present"] = 0
        metrics["schema_types"] = {}
        
    # OpenGraph (OG) Elements missing on HTML
    og_title = cols["og_title"]
    og_desc = cols["og_desc"]
    og_image = cols["og_image"]
    
    og_missing_mask = pd.Series([False] * len(html_df), index=html_df.index)
    if og_title:
        og_missing_mask |= html_df[og_title].fillna("").astype(str).str.strip().eq("")
    else:
        og_missing_mask |= True
    if og_desc:
        og_missing_mask |= html_df[og_desc].fillna("").astype(str).str.strip().eq("")
    else:
        og_missing_mask |= True
    if og_image:
        og_missing_mask |= html_df[og_image].fillna("").astype(str).str.strip().eq("")
    else:
        og_missing_mask |= True
        
    metrics["missing_opengraph"] = int(og_missing_mask.sum())
    
    # Twitter Cards Elements missing on HTML
    tw_card = cols["twitter_card"]
    tw_title = cols["twitter_title"]
    tw_desc = cols["twitter_desc"]
    tw_image = cols["twitter_image"]
    
    tw_missing_mask = pd.Series([False] * len(html_df), index=html_df.index)
    if tw_card:
        tw_missing_mask |= html_df[tw_card].fillna("").astype(str).str.strip().eq("")
    else:
        tw_missing_mask |= True
    if tw_title:
        tw_missing_mask |= html_df[tw_title].fillna("").astype(str).str.strip().eq("")
    else:
        tw_missing_mask |= True
    if tw_desc:
        tw_missing_mask |= html_df[tw_desc].fillna("").astype(str).str.strip().eq("")
    else:
        tw_missing_mask |= True
    if tw_image:
        tw_missing_mask |= html_df[tw_image].fillna("").astype(str).str.strip().eq("")
    else:
        tw_missing_mask |= True
        
    metrics["missing_twitter_cards"] = int(tw_missing_mask.sum())
    
    # Core Web Vitals
    metrics["avg_response_time"] = round(float(df["__response_time__"].dropna().mean() or 0.0), 2)
    
    cwv_stats = {}
    for label, col_key in [("lcp", "lcp"), ("cls", "cls"), ("fid", "fid"), ("inp", "inp")]:
        actual_col = cols[label]
        if actual_col:
            nums = to_numeric(df[actual_col]).dropna()
            if len(nums):
                cwv_stats[label.upper()] = {
                    "avg": round(float(nums.mean()), 3),
                    "max": round(float(nums.max()), 3),
                    "poor": int((nums >= (4.0 if label == "lcp" else 0.25 if label == "cls" else 300 if label == "fid" else 500)).sum())
                }
    metrics["core_web_vitals"] = cwv_stats
    
    # Depth, Inlinks, Outlinks stats
    depths = df["__crawl_depth__"].dropna()
    metrics["crawl_depth_avg"] = round(float(depths.mean() or 0.0), 2)
    metrics["crawl_depth_max"] = int(depths.max() if len(depths) else 0)
    metrics["crawl_depth_dist"] = dict(depths.value_counts().sort_index())
    
    inlinks_clean = df["__inlinks__"].dropna()
    metrics["inlinks_avg"] = round(float(inlinks_clean.mean() or 0.0), 2)
    metrics["inlinks_max"] = int(inlinks_clean.max() if len(inlinks_clean) else 0)
    
    outlinks_clean = df["__outlinks__"].dropna()
    metrics["outlinks_avg"] = round(float(outlinks_clean.mean() or 0.0), 2)
    metrics["outlinks_max"] = int(outlinks_clean.max() if len(outlinks_clean) else 0)
    
    ext_outlinks_clean = df["__external_outlinks__"].dropna()
    metrics["external_outlinks_avg"] = round(float(ext_outlinks_clean.mean() or 0.0), 2)
    metrics["external_outlinks_max"] = int(ext_outlinks_clean.max() if len(ext_outlinks_clean) else 0)
    
    # GSC metrics
    metrics["gsc_clicks_sum"] = int(df["__gsc_clicks__"].dropna().sum() if cols["gsc_clicks"] else 0)
    metrics["gsc_impressions_sum"] = int(df["__gsc_impressions__"].dropna().sum() if cols["gsc_impressions"] else 0)
    metrics["gsc_ctr_avg"] = round(float(df["__gsc_ctr__"].dropna().mean() or 0.0), 2)
    metrics["gsc_position_avg"] = round(float(df["__gsc_position__"].dropna().mean() or 0.0), 2)
    
    # GA4 metrics
    metrics["ga4_sessions_sum"] = int(df["__ga4_sessions__"].dropna().sum() if cols["ga4_sessions"] else 0)
    metrics["ga4_users_sum"] = int(df["__ga4_users__"].dropna().sum() if cols["ga4_users"] else 0)

    # 6. Extract Issue Dataframes
    issues: Dict[str, pd.DataFrame] = {}
    
    common_cols = [c for c in [cols["address"], cols["status"], cols["content_type"]] if c]
    
    # Missing Title
    issues["missing_titles"] = html_df.loc[html_df["__title__"].str.strip().eq(""), common_cols + ([cols["title"]] if cols["title"] else [])]
    # Duplicate Title
    issues["duplicate_titles"] = html_df.loc[duplicate_mask(html_df["__title__"]), common_cols + ([cols["title"]] if cols["title"] else [])]
    # Missing Description
    issues["missing_descriptions"] = html_df.loc[html_df["__meta__"].str.strip().eq(""), common_cols + ([cols["meta"]] if cols["meta"] else [])]
    # Duplicate Description
    issues["duplicate_descriptions"] = html_df.loc[duplicate_mask(html_df["__meta__"]), common_cols + ([cols["meta"]] if cols["meta"] else [])]
    # Missing H1
    issues["missing_h1s"] = html_df.loc[html_df["__h1__"].str.strip().eq(""), common_cols + ([cols["h1"]] if cols["h1"] else [])]
    # Duplicate H1
    issues["duplicate_h1s"] = html_df.loc[duplicate_mask(html_df["__h1__"]), common_cols + ([cols["h1"]] if cols["h1"] else [])]
    # Missing H2
    issues["missing_h2s"] = html_df.loc[html_df["__h2__"].str.strip().eq(""), common_cols + ([cols["h2"]] if cols["h2"] else [])]
    # Thin Content
    issues["thin_content"] = html_df.loc[html_df["__word_count__"].fillna(0) < 200, common_cols + ([cols["word_count"]] if cols["word_count"] else [])]
    # Slow Pages
    issues["slow_pages"] = df.loc[df["__response_time__"].fillna(0) >= 2000, common_cols + ([cols["response_time"]] if cols["response_time"] else [])]
    # Orphan Pages
    issues["orphan_pages"] = df.loc[df["__inlinks__"].fillna(0) == 0, common_cols + ([cols["inlinks"]] if cols["inlinks"] else [])]
    
    # External Outlinks
    if cols["external_outlinks"]:
        issues["external_outlinks"] = df.loc[df["__external_outlinks__"].fillna(0) > 0, common_cols + [cols["external_outlinks"]]]
    else:
        issues["external_outlinks"] = pd.DataFrame()
        
    # Search Console & GA4 traffic data export
    if cols["gsc_clicks"] or cols["ga4_sessions"]:
        traffic_cols = [c for c in [cols["gsc_clicks"], cols["gsc_impressions"], cols["gsc_ctr"], cols["gsc_position"], cols["ga4_sessions"], cols["ga4_users"]] if c]
        issues["search_and_traffic"] = df.loc[
            df["__gsc_clicks__"].fillna(0).gt(0) | df["__ga4_sessions__"].fillna(0).gt(0),
            common_cols + traffic_cols
        ]
    else:
        issues["search_and_traffic"] = pd.DataFrame()
    
    # Canonical Issues (missing canonical or canonical not matching address)
    if cols["canonical"]:
        canon_vals = df[cols["canonical"]].fillna("").astype(str).str.strip()
        addr_vals = df["__address__"].str.strip()
        non_self = canon_vals.ne("") & canon_vals.str.lower().ne(addr_vals.str.lower())
        issues["canonical_issues"] = df.loc[canon_vals.eq("") | non_self, common_cols + [cols["canonical"]]]
    else:
        issues["canonical_issues"] = pd.DataFrame()
        
    # Redirect Chains
    if red_chain_col:
        issues["redirect_chains"] = df.loc[df[red_chain_col].fillna("").astype(str).str.strip().ne(""), common_cols + [red_chain_col]]
    else:
        issues["redirect_chains"] = df.loc[st_codes.isin([301, 302, 307, 308]), common_cols]
        
    # Large Images
    if images_df is not None:
        img_size_col = find_column(images_df, ["sizebytes", "size"])
        img_addr_col = find_column(images_df, ["address", "url"])
        if img_size_col and img_addr_col:
            issues["large_images"] = images_df.loc[to_numeric(images_df[img_size_col]).fillna(0) > 100 * 1024, [img_addr_col, img_size_col]]
        else:
            issues["large_images"] = pd.DataFrame()
    else:
        issues["large_images"] = df.loc[image_mask & (df["__size__"].fillna(0) > 100 * 1024), common_cols + ([cols["size"]] if cols["size"] else [])]
        
    # Pages outside sitemap
    if sitemap_col:
        svals = df[sitemap_col].fillna("").astype(str).str.lower()
        issues["pages_outside_sitemap"] = df.loc[svals.str.contains("no|false|0") | svals.eq(""), common_cols + [sitemap_col]]
    else:
        issues["pages_outside_sitemap"] = pd.DataFrame()
        
    # Noindex Pages
    if idx_col:
        issues["noindex_pages"] = df.loc[df[idx_col].fillna("").astype(str).str.lower().str.contains("noindex"), common_cols + [idx_col]]
    else:
        issues["noindex_pages"] = pd.DataFrame()
        
    # Client Errors 4xx
    issues["client_errors_4xx"] = df.loc[st_codes.between(400, 499), common_cols]
    # Server Errors 5xx
    issues["server_errors_5xx"] = df.loc[st_codes.between(500, 599), common_cols]
    
    # Missing OpenGraph
    issues["missing_opengraph"] = html_df.loc[og_missing_mask, common_cols + ([og_title, og_desc, og_image] if og_title and og_desc and og_image else [])]
    # Missing Twitter Cards
    issues["missing_twitter_cards"] = html_df.loc[tw_missing_mask, common_cols + ([tw_card, tw_title, tw_desc, tw_image] if tw_card and tw_title and tw_desc and tw_image else [])]

    # 7. Automatically export to files
    export_paths = {}
    for issue_name, issue_df in issues.items():
        csv_filename = f"{issue_name}.csv"
        csv_path = os.path.join(exports_dir, csv_filename)
        issue_df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        export_paths[issue_name] = csv_path

    # Build ZIP archive
    zip_path = os.path.join(exports_dir, "seo_issues_all.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for issue_name, csv_path in export_paths.items():
            zip_file.write(csv_path, arcname=f"{issue_name}.csv")

    metrics["export_paths"] = export_paths
    metrics["zip_path"] = zip_path
    
    # Save issues df in metrics for display
    metrics["issues"] = issues
    metrics["internal_df"] = df
    metrics["images_df"] = images_df
    
    return metrics
