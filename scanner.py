from __future__ import annotations

import os
import re
import subprocess
from typing import Generator, Optional, Tuple

import shutil

POSSIBLE_PATHS = [
    r"C:\Program Files\Screaming Frog SEO Spider\ScreamingFrogSEOSpiderCli.exe",
    r"C:\Program Files (x86)\Screaming Frog SEO Spider\ScreamingFrogSEOSpiderCli.exe",
    r"C:\Program2\Screaming Frog SEO Spider\ScreamingFrogSEOSpiderCli.exe",
]


def find_screaming_frog_executable() -> Optional[str]:
    """Locate the Screaming Frog CLI executable in system PATH or standard directories."""
    # 1. Try system PATH
    in_path = shutil.which("ScreamingFrogSEOSpiderCli.exe")
    if in_path:
        return in_path
        
    # 2. Try default install locations
    for path in POSSIBLE_PATHS:
        if os.path.exists(path):
            return path
    return None


def run_crawl(
    url: str,
    output_folder: str,
    exe_path: Optional[str] = None,
    use_pagespeed: bool = False,
    use_gsc: bool = False,
    use_ga4: bool = False,
    structured_data: bool = False,
    lighthouse: bool = False
) -> Generator[Tuple[str, float | str], None, None]:
    """
    Executes a crawl of the given URL using Screaming Frog CLI.
    Yields tuple of (type, value) where type can be 'progress' (float), 'info' (str), or 'error' (str).
    """
    active_exe = exe_path or find_screaming_frog_executable()
    if not active_exe or not os.path.exists(active_exe):
        yield "error", f"Screaming Frog CLI executable not found at: '{active_exe}'. Please verify path or installation."
        return

    # Ensure output folder exists
    os.makedirs(output_folder, exist_ok=True)

    # Build command line
    cmd = [
        active_exe,
        "--crawl", url,
        "--headless",
        "--export-tabs", "Internal:All,Images:All",
        "--output-folder", output_folder,
        "--overwrite"
    ]
    
    if use_pagespeed:
        cmd.append("--use-pagespeed")
    if use_gsc:
        cmd.append("--use-google-search-console")
    if use_ga4:
        cmd.append("--use-google-analytics-4")
    if structured_data:
        cmd.append("--structured-data")
    if lighthouse:
        cmd.append("--lighthouse")

    yield "info", f"Starting Screaming Frog CLI crawl of: {url}..."
    yield "info", f"Command executed: {' '.join(cmd)}"
    yield "info", f"Exporting to: {output_folder}"

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace"
        )
    except Exception as e:
        yield "error", f"Failed to start crawl process: {str(e)}"
        return

    progress_pattern = re.compile(r"SpiderProgress \[.*?mCompleted=(\d+)%\]")

    # Read stdout line by line
    while True:
        line = process.stdout.readline()
        if not line and process.poll() is not None:
            break
        if not line:
            continue

        line_str = line.strip()

        # Parse progress status
        progress_match = progress_pattern.search(line_str)
        if progress_match:
            pct = float(progress_match.group(1))
            yield "progress", pct

        # Extract cleaner INFO/FATAL logs
        if "INFO  - " in line_str:
            msg = line_str.split("INFO  - ", 1)[-1].strip()
            # Suppress very noisy status messages that would clutter the logs
            if "SpiderProgress" not in msg and "Writing" not in msg:
                yield "info", msg
        elif "FATAL - " in line_str:
            msg = line_str.split("FATAL - ", 1)[-1].strip()
            yield "error", f"Screaming Frog Fatal Error: {msg}"
        elif "Unable to find resource" in line_str or "Licence Status" in line_str:
            # Also catch some general startup warnings
            yield "info", line_str

    rc = process.poll()
    if rc == 0:
        yield "info", "Screaming Frog CLI crawl completed successfully!"
    else:
        yield "error", f"Screaming Frog CLI process exited with non-zero code: {rc}"
