# Automated SEO Audit Dashboard & Crawler

A powerful Streamlit-based web interface that integrates with **Screaming Frog SEO Spider CLI** to crawl websites, calculate 31 essential technical SEO parameters, build interactive reports, and package them for instant download.

---

## 🌟 Key Features

* **Headless Screaming Frog CLI Execution**: Run full website audits directly from the dashboard. The application locates the CLI executable on your Windows system and starts crawling in headless mode.
* **Real-time Progress Tracking**: Monitors the crawler stdout stream and renders a dynamic progress bar (`SpiderProgress`) in the user interface.
* **Interactive 31-Point Audit Checklist**:
  * Displays metrics for HTML, images, PDFs, response codes (3xx/4xx/5xx), indexability (noindex/canonical issues), missing metadata (titles, descriptions, H1, H2), content errors (thin content, slow loading pages, large media), and linking structure.
  * **Interactive Row Selection**: Click on any parameter row in the checklist to immediately display a detailed data table of the affected pages and URLs directly below it.
  * **Safe Link Columns**: All URL columns in dataframes are displayed as active, clickable hyperlinks that open in a new tab, with safety checks to prevent relative link localhost formatting.
* **Historical Crawls Switcher**: Access and switch between previously scanned domains directly via a dropdown menu. Data is loaded instantly from local cache files.
* **Automatic Issue Exports**: Compiles and writes individual issue CSV spreadsheets (e.g. `client_errors_4xx.csv`, `duplicate_titles.csv`) alongside a complete `seo_issues_all.zip` archive in the project root directory.

---

## 📂 Project Architecture

All project directories and data cache locations are stored directly in the workspace root:

```text
froganalizer/
├── app.py           # Streamlit UI, section layouts, and interactive dashboard elements
├── scanner.py       # Screaming Frog CLI wrapper (locates executable, streams subprocess stdout)
├── analyzer.py      # Core data parser (loads crawled CSV files, computes metrics, generates reports)
├── crawls/          # Raw CLI output CSV files (e.g. internal_all.csv, images_all.csv) sorted by domain
├── exports/         # Automatically generated technical SEO audit reports and ZIP files
├── modules/         # Extracted metric helpers and clean parsers
└── README.md        # Documentation
```

---

## 🛠️ Requirements & Installation

1. **Python 3.11** (or compatible)
2. **Screaming Frog SEO Spider** (must be installed on the system; the CLI wrapper scans standard installation paths)

### 1. Install Dependencies
Navigate to the directory and install python requirements:
```powershell
pip install -r requirements.txt
```

### 2. Screaming Frog CLI Path
The dashboard automatically detects the default install location of Screaming Frog CLI (or queries the system `PATH` variable). If you have installed Screaming Frog in a custom directory, you can override and specify the custom path directly inside the settings text box in the sidebar before launching a scan.

---

## 🚀 Running the Dashboard

Launch the Streamlit web application:
```powershell
streamlit run app.py
```

### Audit Workflow:
1. Enter the target **Website URL** in the sidebar.
2. Click **Launch Scan**. Watch the crawl progress bar complete.
3. Explore the audit results:
   * **📊 Overview**: Review overall KPIs, content distributions, HTTP statuses, and the **31-Point Audit Checklist**. Click any row to view its details.
   * **🔑 Response Codes**: Inspect redirects, client errors (4xx), server errors (5xx), and redirect chains.
   * **🔍 Indexability**: Monitor indexable status, pages excluded by noindex, canonical mismatches, and pages omitted from the sitemap.
   * **📝 Titles & Meta**: Find missing, short, or duplicate page titles and descriptions.
   * **⚡ Content & Speed**: Find thin content pages (<200 words) and slow pages (load time >=2s).
   * **📥 Exports**: Download individual spreadsheet audits or package everything in a single ZIP.
