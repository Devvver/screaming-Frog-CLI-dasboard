from __future__ import annotations

import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import scanner
import analyzer

# Setup Page Configuration
st.set_page_config(
    page_title="SEO Dashboard (Screaming Frog)",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        /* Global Page Background & Colors */
        .stApp {
            background: radial-gradient(circle at 30% 30%, #f1f5f9 0%, #e2e8f0 100%) !important;
            color: #0f172a !important;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        }
        
        /* Headers & Markdown Styling */
        h1, h2, h3, h4, h5, h6, p, span, label, li, .stMarkdown, [data-testid="stMarkdownContainer"] {
            color: #1e293b !important;
        }

        /* Sidebar Styling */
        [data-testid="stSidebar"] {
            background-color: #f8fafc !important;
            border-right: 1px solid #cbd5e1 !important;
        }
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label {
            color: #0f172a !important;
        }

        /* Input Controls */
        div[data-baseweb="input"] {
            background-color: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            border-radius: 12px !important;
            color: #0f172a !important;
        }
        div[data-baseweb="input"]:focus-within {
            border-color: #3b82f6 !important;
            box-shadow: 0 0 0 1px #3b82f6 !important;
        }
        input {
            color: #0f172a !important;
        }

        /* Button Customization */
        div.stButton > button:first-child {
            background: linear-gradient(90deg, #3b82f6 0%, #1d4ed8 100%) !important;
            color: #ffffff !important;
            border: none !important;
            padding: 0.7rem 2.2rem !important;
            border-radius: 14px !important;
            font-weight: 700 !important;
            font-size: 1rem !important;
            box-shadow: 0 4px 15px rgba(59, 130, 246, 0.25) !important;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
            width: 100%;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        div.stButton > button:first-child:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 25px rgba(59, 130, 246, 0.4) !important;
            background: linear-gradient(90deg, #60a5fa 0%, #2563eb 100%) !important;
        }
        div.stButton > button:first-child:active {
            transform: translateY(0px) !important;
        }

        /* Hero banner */
        .seo-hero {
            background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%) !important;
            border: 1px solid #cbd5e1 !important;
            padding: 2.2rem 2.5rem;
            border-radius: 24px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.04);
            margin-bottom: 2rem;
            position: relative;
            overflow: hidden;
        }
        .seo-hero::after {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: radial-gradient(circle, rgba(59, 130, 246, 0.04) 0%, transparent 60%);
            pointer-events: none;
        }
        .seo-hero h1 {
            margin: 0;
            font-size: 2.6rem;
            font-weight: 900;
            background: linear-gradient(90deg, #0284c7 0%, #2563eb 100%) !important;
            -webkit-background-clip: text !important;
            -webkit-text-fill-color: transparent !important;
            letter-spacing: -0.02em;
        }
        .seo-hero p {
            margin: 0.7rem 0 0;
            color: #64748b !important;
            font-size: 1.1rem;
            line-height: 1.6;
        }

        /* Metric Cards */
        .metric-card {
            background: #ffffff !important;
            border: 1px solid #e2e8f0 !important;
            padding: 1.2rem 1.4rem;
            border-radius: 20px;
            box-shadow: 0 4px 20px rgba(15, 23, 42, 0.04);
            margin-bottom: 1.2rem;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        .metric-card:hover {
            transform: translateY(-4px);
            border-color: #38bdf8 !important;
            box-shadow: 0 10px 25px rgba(56, 189, 248, 0.15);
            background: #ffffff !important;
        }
        .metric-label {
            font-size: 0.8rem;
            color: #0284c7 !important;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-weight: 700;
        }
        .metric-value {
            font-size: 2rem;
            font-weight: 800;
            color: #0f172a !important;
            line-height: 1.2;
            margin-top: 0.3rem;
        }
        .metric-sub {
            font-size: 0.85rem;
            color: #64748b !important;
            margin-top: 0.2rem;
        }

        /* Tabs styling */
        button[data-baseweb="tab"] {
            color: #64748b !important;
            background-color: transparent !important;
            font-weight: 700 !important;
            font-size: 1rem !important;
            border-bottom: 2px solid transparent !important;
            padding: 10px 16px !important;
            transition: all 0.2s ease !important;
        }
        button[data-baseweb="tab"]:hover {
            color: #2563eb !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #2563eb !important;
            border-bottom-color: #2563eb !important;
        }
        div[data-testid="stTabContent"] {
            background-color: #ffffff !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 16px;
            padding: 20px !important;
            margin-top: 10px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.02);
        }

        /* Expander Box */
        .streamlit-expanderHeader {
            background-color: #f1f5f9 !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 12px !important;
            color: #0f172a !important;
            font-weight: 600 !important;
        }
        .streamlit-expanderContent {
            background-color: #ffffff !important;
            border: 1px solid #e2e8f0 !important;
            border-top: none !important;
            border-bottom-left-radius: 12px !important;
            border-bottom-right-radius: 12px !important;
            color: #334155 !important;
        }

        /* Info, Error, Warning alert styling */
        div[data-testid="stAlert"] {
            background-color: #f8fafc !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 12px !important;
            color: #1e293b !important;
        }
        div[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {
            color: #1e293b !important;
            font-weight: 500 !important;
        }

        /* Table styling overrides */
        .stDataFrame, div[data-testid="stTable"] {
            background-color: #ffffff !important;
            border: 1px solid #e2e8f0 !important;
            border-radius: 12px;
            overflow: hidden;
        }
        
        /* Progress Bar styling */
        div[data-testid="stProgressBar"] > div {
            background-color: #e2e8f0 !important;
            border-radius: 10px;
            overflow: hidden;
        }
        div[data-testid="stProgressBar"] [role="progressbar"] {
            background: linear-gradient(90deg, #3b82f6 0%, #1d4ed8 100%) !important;
            border-radius: 10px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def card(label: str, value: str, sub: str = "") -> None:
    st.markdown(
        f"""
        <div class="metric-card">
          <div class="metric-label">{label}</div>
          <div class="metric-value">{value}</div>
          <div class="metric-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_metric(value: object, suffix: str = "") -> str:
    if isinstance(value, float):
        return f"{value:,.2f}{suffix}"
    if isinstance(value, int):
        return f"{value:,}{suffix}"
    return f"{value}{suffix}"


def render_kpi_grid(metrics: list[tuple[str, object, str]]) -> None:
    cols = st.columns(min(4, max(1, len(metrics))))
    for index, (label, value, sub) in enumerate(metrics):
        with cols[index % len(cols)]:
            card(label, format_metric(value), sub)


def plot_bar(series: pd.Series, title: str, color: str = "#0ea5e9") -> None:
    if series is None or series.empty:
        st.info(f"No data available for {title.lower()}.")
        return
    fig = px.bar(
        x=series.index.astype(str),
        y=series.values,
        labels={"x": "", "y": "Count"},
        title=title,
        color_discrete_sequence=[color],
    )
    fig.update_layout(
        height=320,
        margin=dict(l=10, r=10, t=50, b=10),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)


def plot_pie(counts: dict[str, int], title: str) -> None:
    if not counts or not any(counts.values()):
        st.info(f"No data available for {title.lower()}.")
        return
    labels = list(counts.keys())
    values = list(counts.values())
    fig = px.pie(values=values, names=labels, title=title, hole=0.4)
    fig.update_layout(
            height=320,
        margin=dict(l=10, r=10, t=50, b=10),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)


def display_dataframe(frame: pd.DataFrame, default_rows: int = 25) -> None:
    if frame is None or frame.empty:
        st.info("No issues detected in this category!")
        return
    
    display_df = frame.head(default_rows).copy()
    
    # Configure any column that contains URLs as a LinkColumn
    column_config = {}
    for col in display_df.columns:
        # Sample first value
        first_val = ""
        non_nulls = display_df[col].dropna()
        if not non_nulls.empty:
            first_val = str(non_nulls.iloc[0]).strip().lower()
            
        # Only format as link if values are actual URLs
        is_url = first_val.startswith("http://") or first_val.startswith("https://") or first_val.startswith("www.")
        
        if is_url:
            # Convert values to string to prevent JS includes function crashes
            display_df[col] = display_df[col].fillna("").astype(str)
            column_config[col] = st.column_config.LinkColumn(
                col,
                help=f"Click to open {col}"
            )
            
    st.dataframe(
        display_df, 
        use_container_width=True, 
        hide_index=True,
        column_config=column_config
    )


def main() -> None:
    inject_styles()
    
    # State initialization
    if "scan_results" not in st.session_state:
        st.session_state.scan_results = None
    if "scanning" not in st.session_state:
        st.session_state.scanning = False
    if "current_site" not in st.session_state:
        st.session_state.current_site = None

    # Guarantee crawls and exports are located next to app.py
    app_dir = os.path.dirname(os.path.abspath(__file__))
    crawls_root = os.path.join(app_dir, "crawls")
    exports_root = os.path.join(app_dir, "exports")
    os.makedirs(crawls_root, exist_ok=True)
    os.makedirs(exports_root, exist_ok=True)

    # Sidebar setup
    with st.sidebar:
        st.header("Settings")
        url_input = st.text_input("Website URL to Audit:", placeholder="https://example.com")
        
        # Check CLI executable status (Auto-detection)
        detected_exe = scanner.find_screaming_frog_executable()
        
        exe_path = None
        exe_exists = False
        
        if detected_exe:
            st.markdown("🟢 **Screaming Frog CLI:** Available")
            st.caption(f"Path: `{detected_exe}`")
            exe_path = detected_exe
            exe_exists = True
        else:
            st.markdown("🔴 **Screaming Frog CLI:** Not Found")
            st.warning("Could not auto-detect Screaming Frog CLI path. Please specify it manually below:")
            exe_path = st.text_input(
                "Screaming Frog CLI Path:",
                value=r"C:\Program Files\Screaming Frog SEO Spider\ScreamingFrogSEOSpiderCli.exe",
                help="Specify the absolute path to ScreamingFrogSEOSpiderCli.exe on your Windows system."
            )
            exe_exists = os.path.exists(exe_path) if exe_path else False
            
        start_scan = st.button("Launch Scan", type="primary", disabled=not exe_exists)
        
        # Dropdown to select scanned sites
        scanned_sites = sorted([d for d in os.listdir(crawls_root) if os.path.isdir(os.path.join(crawls_root, d))])
        if scanned_sites:
            st.subheader("Saved Audits")
            default_index = 0
            if st.session_state.current_site in scanned_sites:
                default_index = scanned_sites.index(st.session_state.current_site) + 1
            
            selected_prev = st.selectbox(
                "Choose scanned site:",
                ["-- Choose Site --"] + scanned_sites,
                index=default_index
            )
            
            if selected_prev != "-- Choose Site --" and selected_prev != st.session_state.current_site:
                st.session_state.current_site = selected_prev
                internal_csv = os.path.join(crawls_root, selected_prev, "internal_all.csv")
                images_csv = os.path.join(crawls_root, selected_prev, "images_all.csv")
                exports_dir = os.path.join(exports_root, selected_prev)
                
                with st.spinner(f"Loading {selected_prev}..."):
                    try:
                        results = analyzer.analyze_crawl(internal_csv, images_csv, exports_dir)
                        st.session_state.scan_results = results
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error loading saved site: {e}")

        st.divider()
        st.subheader("Data Folders")
        st.caption("📂 `crawls/` - raw CLI output CSV files")
        st.caption("📂 `exports/` - generated issue reports")

    # If no results loaded and not scanning, show welcome hero card
    if not st.session_state.scan_results and not st.session_state.scanning:
        st.markdown(
            """
            <div class="seo-hero">
              <h1>Automated SEO Dashboard</h1>
              <p>Crawl any website via Screaming Frog CLI, parse metrics, and export audit reports instantly.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Triggering Scan
    if start_scan and url_input:
        # Normalize URL
        url = url_input.strip()
        if not url.startswith("http://") and not url.startswith("https://"):
            url = "https://" + url

        from urllib.parse import urlparse
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path
        domain = domain.replace("www.", "").strip()
        domain = "".join([c if c.isalnum() or c in (".", "-", "_") else "_" for c in domain])

        st.session_state.scanning = True
        st.session_state.scan_results = None
        st.session_state.current_site = None
        
        st.info(f"Initiating crawl sequence for: {url}")
        
        progress_bar = st.progress(0.0)
        status_text = st.empty()
        
        # Run scan
        crawls_dir = os.path.join(crawls_root, domain)
        generator = scanner.run_crawl(url, crawls_dir, exe_path=exe_path)
        
        for event_type, value in generator:
            if event_type == "progress":
                pct = float(value)
                progress_bar.progress(pct / 100.0)
                status_text.markdown(f"**Crawling Website... {int(pct)}% completed**")
            elif event_type == "info":
                status_text.markdown(f"**Status:** {value}")
            elif event_type == "error":
                st.error(f"Error encountered: {value}")
                st.session_state.scanning = False
                return

        # Run Analysis
        status_text.markdown("🔄 **Crawl completed. Analyzing data and exporting reports...**")
        exports_dir = os.path.join(exports_root, domain)
        internal_csv = os.path.join(crawls_dir, "internal_all.csv")
        images_csv = os.path.join(crawls_dir, "images_all.csv")
        
        try:
            results = analyzer.analyze_crawl(internal_csv, images_csv, exports_dir)
            st.session_state.scan_results = results
            st.session_state.current_site = domain
            st.success("Scan and analysis completed successfully!")
        except Exception as e:
            st.error(f"Analysis failed: {str(e)}")
            
        st.session_state.scanning = False
        st.rerun()

    # If scan results are present, render dashboard
    if st.session_state.scan_results:
        res = st.session_state.scan_results
        df = res["internal_df"]
        total = res["total_urls"]
        issues = res["issues"]
        
        # Dashboard sections using radio buttons in sidebar
        st.sidebar.subheader("Navigation")
        menu_selection = st.sidebar.radio(
            "Audit Sections:",
            [
                "📊 Общая сводка (Overview)",
                "🔑 Коды ответов (Response Codes)",
                "🔍 Индексация (Indexability)",
                "📝 Заголовки и Мета (Titles & Meta)",
                "🏷️ H1-H2 и Вложенность",
                "🔗 Ссылки и Перелинковка (Links)",
                "⚡ Контент и Скорость (Speed)",
                "📈 Трафик и Аналитика (Traffic)",
                "🖼️ Изображения (Images)",
                "🧩 Микроразметка (Schema.org)",
                "📣 Социальные теги (Social Tags)",
                "📥 Экспорт отчетов (Exports)"
            ]
        )

        # Render Header Card and KPI Grid ONLY on Overview
        if menu_selection.startswith("📊"):
            st.markdown(
                """
                <div class="seo-hero">
                  <h1>Automated SEO Dashboard</h1>
                  <p>Crawl any website via Screaming Frog CLI, parse metrics, and export audit reports instantly.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            
            top_kpis = [
                ("Total URLs", total, f"Source: {df['__address_host__'].iloc[0] if len(df) else ''}"),
                ("HTML Pages", res["html_pages"], f"Share: {res['html_pages']/total*100:.1f}%" if total else ""),
                ("Noindex Pages", res["noindex"], f"Canonicalized: {res['canonicalised']}"),
                ("Avg Depth", res["crawl_depth_avg"], f"Max Depth: {res['crawl_depth_max']}"),
                ("Avg Response", res["avg_response_time"], "ms"),
                ("Orphan Pages", res["orphan_pages"], "No internal inlinks"),
                ("Slow Pages (>=2s)", res["slow_pages"], "Needs optimization"),
                ("Thin Content", res["thin_content"], "Word count < 200"),
            ]
            render_kpi_grid(top_kpis)
        
        # Build dataset for 30 metrics checklist
        cwv_data = res["core_web_vitals"]
        lcp_msg = f"Avg: {cwv_data['LCP']['avg']}s (Max: {cwv_data['LCP']['max']}s)" if "LCP" in cwv_data else "Not tracked"
        cls_msg = f"Avg: {cwv_data['CLS']['avg']} (Max: {cwv_data['CLS']['max']})" if "CLS" in cwv_data else "Not tracked"
        
        checklist = [
            ("1. Всего URL (Total URLs)", res["total_urls"], "Все найденные адреса", "Info"),
            ("2. HTML страниц (HTML pages)", res["html_pages"], "Страницы контента", "Info"),
            ("3. Изображений (Images)", res["images"], "Медиафайлы изображений", "Info"),
            ("4. PDF документы (PDFs)", res["pdfs"], "Документы PDF", "Info"),
            ("5. 3xx перенаправления (3xx)", res["status_3xx"], "Перенаправления", "Warning" if res["status_3xx"] > 0 else "Clean"),
            ("6. 4xx ошибки (4xx)", res["status_4xx"], "Неработающие ссылки (Client errors)", "Critical" if res["status_4xx"] > 0 else "Clean"),
            ("7. 5xx ошибки (5xx)", res["status_5xx"], "Ошибки сервера (Server errors)", "Critical" if res["status_5xx"] > 0 else "Clean"),
            ("8. Страницы Noindex (Noindex)", res["noindex"], "Исключены из индекса", "Info"),
            ("9. Канонические страницы (Canonicalized)", res["canonicalised"], "Указывают на другие канонические адреса", "Info"),
            ("10. Цепочки редиректов (Redirect Chains)", res["redirect_chains"], "Цепочки перенаправлений", "Warning" if res["redirect_chains"] > 0 else "Clean"),
            ("11. Сироты (Orphan Pages)", res["orphan_pages"], "Нет входящих внутренних ссылок", "Warning" if res["orphan_pages"] > 0 else "Clean"),
            ("12. Отсутствует Title (Missing Title)", res["missing_title"], "Страницы без заголовка", "Critical" if res["missing_title"] > 0 else "Clean"),
            ("13. Отсутствует Description (Missing Description)", res["missing_desc"], "Страницы без описания", "Warning" if res["missing_desc"] > 0 else "Clean"),
            ("14. Отсутствует H1 (Missing H1)", res["missing_h1"], "Страницы без главного заголовка H1", "Warning" if res["missing_h1"] > 0 else "Clean"),
            ("15. Отсутствует H2 (Missing H2)", res["missing_h2"], "Страницы без подзаголовка H2", "Warning" if res["missing_h2"] > 0 else "Clean"),
            ("16. Дубликаты Title (Duplicate Title)", res["duplicate_title"], "Одинаковые заголовки страниц", "Warning" if res["duplicate_title"] > 0 else "Clean"),
            ("17. Дубликаты H1 (Duplicate H1)", res["duplicate_h1"], "Одинаковые заголовки H1", "Warning" if res["duplicate_h1"] > 0 else "Clean"),
            ("18. Дубликаты Description (Duplicate Description)", res["duplicate_desc"], "Одинаковые описания страниц", "Warning" if res["duplicate_desc"] > 0 else "Clean"),
            ("19. Мало контента (Thin Content)", res["thin_content"], "Менее 200 слов на странице", "Warning" if res["thin_content"] > 0 else "Clean"),
            ("20. Медленные страницы (Slow Pages)", res["slow_pages"], "Загрузка более 2 секунд (>= 2000 ms)", "Warning" if res["slow_pages"] > 0 else "Clean"),
            ("21. Большие изображения (Large Images)", res["large_images"], "Размер изображения более 100 KB", "Warning" if res["large_images"] > 0 else "Clean"),
            ("22. Страницы вне Sitemap (Pages outside Sitemap)", res["outside_sitemap"], "Не указаны в XML карте сайта", "Warning" if res["outside_sitemap"] > 0 else "Clean"),
            ("23. Schema.org разметка (Schema.org)", f"{res['schema_present']} pages", f"Найденные Schema типы: {', '.join(list(res['schema_types'].keys())[:5])}", "Clean" if res["schema_present"] > 0 else "Missing"),
            ("24. Отсутствует OpenGraph (OpenGraph)", res["missing_opengraph"], "Нет OG тегов (title, desc, image)", "Warning" if res["missing_opengraph"] > 0 else "Clean"),
            ("25. Отсутствует Twitter Cards (Twitter Cards)", res["missing_twitter_cards"], "Нет мета-тегов Twitter", "Warning" if res["missing_twitter_cards"] > 0 else "Clean"),
            ("26. Core Web Vitals LCP (Performance)", lcp_msg, "Largest Contentful Paint (Speed)", "Info"),
            ("27. Core Web Vitals CLS (Performance)", cls_msg, "Cumulative Layout Shift (Visual Stability)", "Info"),
            ("28. Глубина вложенности (Crawl Depth)", f"Avg: {res['crawl_depth_avg']} (Max: {res['crawl_depth_max']})", "Уровень кликов до страницы", "Info"),
            ("29. Внутренние ссылки (Inlinks)", f"Avg: {res['inlinks_avg']} (Max: {res['inlinks_max']})", "Входящие ссылки на страницу", "Info"),
            ("30. Исходящие ссылки (Outlinks)", f"Avg: {res['outlinks_avg']} (Max: {res['outlinks_max']})", "Исходящие ссылки со страницы", "Info"),
            ("31. Внешние ссылки (External Links)", f"Avg: {res['external_outlinks_avg']} (Max: {res['external_outlinks_max']})", "Исходящие ссылки на сторонние сайты", "Info")
        ]
        checklist_df = pd.DataFrame(checklist, columns=["Параметр аудита", "Значение", "Описание", "Статус"])

        # Render Selected Section Content
        # 1. Общая сводка (Overview)
        if menu_selection.startswith("📊"):
            left, right = st.columns(2)
            with left:
                st.markdown("### Сводка ресурсов (Resource Summary)")
                st.caption("Распределение URL по типам контента")
                content_counts = df["__content_group__"].value_counts()
                plot_bar(content_counts, "Типы контента", "#3b82f6")
            with right:
                st.markdown("### Статус ответов")
                st.caption("Распределение ответов сервера")
                status_counts = {
                    "2xx Success": int(df["__status_num__"].eq(200).sum()),
                    "3xx Redirects": res["status_3xx"],
                    "4xx Errors": res["status_4xx"],
                    "5xx Errors": res["status_5xx"]
                }
                plot_pie(status_counts, "HTTP Statuses")
                
            st.markdown("#### Все просканированные URL (All Crawled URLs)")
            display_cols = ["address", "contenttype", "statuscode", "indexability"]
            existing_cols = [c for c in display_cols if c in df.columns]
            display_df = df[existing_cols].rename(
                columns={
                    "address": "Address",
                    "contenttype": "Content Type",
                    "statuscode": "Status Code",
                    "indexability": "Indexability"
                }
            )
            display_dataframe(display_df)

            # Always render checklist below the section content
            st.markdown("---")
            st.markdown("### 📋 Полный чек-лист 30 параметров аудита")
            st.caption("Данные пересчитываются автоматически для текущего сайта. Выберите строку в таблице, чтобы посмотреть подробный список страниц по этой метрике.")

            # Check if Streamlit dataframe selection is supported
            import inspect
            supports_select = False
            try:
                sig = inspect.signature(st.dataframe)
                if "on_select" in sig.parameters:
                    supports_select = True
            except Exception:
                pass

            selected_index = None
            if supports_select:
                event = st.dataframe(
                    checklist_df, 
                    use_container_width=True, 
                    hide_index=True,
                    on_select="rerun",
                    selection_mode="single-row"
                )
                if event and "selection" in event and event["selection"]["rows"]:
                    selected_index = event["selection"]["rows"][0]
            else:
                st.dataframe(checklist_df, use_container_width=True, hide_index=True)
                # Fallback selector for older Streamlit versions
                selected_option = st.selectbox(
                    "🔍 Выберите параметр для подробного просмотра данных:",
                    ["-- Выберите параметр --"] + [item[0] for item in checklist]
                )
                if selected_option != "-- Выберите параметр --":
                    for idx, item in enumerate(checklist):
                        if item[0] == selected_option:
                            selected_index = idx
                            break

            # Show detailed dataset when selected
            if selected_index is not None:
                # Dynamically identify Schema.org column
                schema_col = next((c for c in df.columns if any(w in c.lower() for w in ("structureddatatype", "structureddatatypes", "structureddata", "schema"))), None)
                schema_df = df[df[schema_col].notna() & df[schema_col].ne("")][["address", schema_col]] if schema_col else pd.DataFrame()
                
                metric_mapping = {
                    0: ("Всего URL", df[["address", "contenttype", "statuscode", "indexability"]] if "contenttype" in df.columns else df[["address"]]),
                    1: ("HTML страниц", df[df["__content_group__"] == "HTML"][["address", "statuscode", "indexability"]]),
                    2: ("Изображений", df[df["__content_group__"] == "Image"][["address", "statuscode"]]),
                    3: ("PDF документы", df[df["__content_group__"] == "PDF"][["address", "statuscode"]]),
                    4: ("3xx перенаправления", df[df["statuscode"].fillna(0).between(300, 399)][["address", "statuscode"]]),
                    5: ("4xx ошибки", issues.get("client_errors_4xx")),
                    6: ("5xx ошибки", issues.get("server_errors_5xx")),
                    7: ("Страницы Noindex", issues.get("noindex_pages")),
                    8: ("Канонические страницы", issues.get("canonical_issues")),
                    9: ("Цепочки редиректов", issues.get("redirect_chains")),
                    10: ("Сироты", issues.get("orphan_pages")),
                    11: ("Отсутствует Title", issues.get("missing_titles")),
                    12: ("Отсутствует Description", issues.get("missing_descriptions")),
                    13: ("Отсутствует H1", issues.get("missing_h1s")),
                    14: ("Отсутствует H2", issues.get("missing_h2s")),
                    15: ("Дубликаты Title", issues.get("duplicate_titles")),
                    16: ("Дубликаты H1", issues.get("duplicate_h1s")),
                    17: ("Дубликаты Description", issues.get("duplicate_descriptions")),
                    18: ("Мало контента", issues.get("thin_content")),
                    19: ("Медленные страницы", issues.get("slow_pages")),
                    20: ("Большие изображения", issues.get("large_images")),
                    21: ("Страницы вне Sitemap", issues.get("pages_outside_sitemap")),
                    22: ("Schema.org разметка", schema_df),
                    23: ("Отсутствует OpenGraph", issues.get("missing_opengraph")),
                    24: ("Отсутствует Twitter Cards", issues.get("missing_twitter_cards")),
                    25: ("Core Web Vitals LCP", df[df["lcp"].notna()][["address", "lcp"]] if "lcp" in df.columns else pd.DataFrame()),
                    26: ("Core Web Vitals CLS", df[df["cls"].notna()][["address", "cls"]] if "cls" in df.columns else pd.DataFrame()),
                    27: ("Глубина вложенности", df[["address", "crawldepth"]].sort_values(by="crawldepth", ascending=False) if "crawldepth" in df.columns else pd.DataFrame()),
                    28: ("Внутренние ссылки", df[["address", "inlinks"]].sort_values(by="inlinks", ascending=False) if "inlinks" in df.columns else pd.DataFrame()),
                    29: ("Исходящие ссылки", df[["address", "outlinks"]].sort_values(by="outlinks", ascending=False) if "outlinks" in df.columns else pd.DataFrame()),
                    30: ("Внешние ссылки", issues.get("external_outlinks"))
                }
                
                title, detail_df = metric_mapping.get(selected_index, (None, None))
                st.markdown("---")
                if detail_df is not None and not detail_df.empty:
                    st.markdown(f"#### 🔍 Детальный список страниц по метрике: **{title}**")
                    
                    # Format headers for display
                    rename_map = {
                        "address": "Address",
                        "contenttype": "Content Type",
                        "statuscode": "Status Code",
                        "indexability": "Indexability",
                        "crawldepth": "Crawl Depth",
                        "inlinks": "Inlinks",
                        "outlinks": "Outlinks",
                        "externaloutlinks": "External Outlinks",
                        "structureddatatype": "Structured Data Type",
                        "lcp": "LCP (Largest Contentful Paint)",
                        "cls": "CLS (Cumulative Layout Shift)"
                    }
                    display_df = detail_df.rename(columns={k: v for k, v in rename_map.items() if k in detail_df.columns})
                    display_dataframe(display_df)
                else:
                    st.info(f"Нет записей или проблем для параметра: **{title}**")

        # 2. Коды ответов (Response Codes)
        elif menu_selection.startswith("🔑"):
            st.markdown("### HTTP Коды ответов (Status Codes)")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                card("3xx Редиректы", str(res["status_3xx"]))
            with col2:
                card("4xx Ошибки (Client)", str(res["status_4xx"]))
            with col3:
                card("5xx Ошибки (Server)", str(res["status_5xx"]))
            with col4:
                card("Цепочки редиректов", str(res["redirect_chains"]))
                
            left, right = st.columns(2)
            with left:
                status_counts = {
                    "2xx Success": int(df["__status_num__"].eq(200).sum()),
                    "3xx Redirects": res["status_3xx"],
                    "4xx Errors": res["status_4xx"],
                    "5xx Errors": res["status_5xx"]
                }
                plot_pie(status_counts, "HTTP Statuses")
            with right:
                st.markdown("#### Цепочки редиректов (Redirect Chains)")
                display_dataframe(issues.get("redirect_chains"), default_rows=10)
                
            st.markdown("#### Неработающие ссылки (4xx Client Errors)")
            display_dataframe(issues.get("client_errors_4xx"), default_rows=10)
            st.markdown("#### Ошибки сервера (5xx Server Errors)")
            display_dataframe(issues.get("server_errors_5xx"), default_rows=10)

        # 3. Индексация (Indexability)
        elif menu_selection.startswith("🔍"):
            st.markdown("### Индексация и канонизация (Indexation)")
            col1, col2, col3 = st.columns(3)
            with col1:
                card("Страницы Noindex", str(res["noindex"]))
            with col2:
                card("Canonicalised Pages", str(res["canonicalised"]))
            with col3:
                card("Вне Sitemap (XML)", str(res["outside_sitemap"]))
                
            st.markdown("#### Канонические ошибки (Canonical Issues)")
            display_dataframe(issues.get("canonical_issues"), default_rows=10)
            st.markdown("#### Страницы исключенные из индекса (Noindex Pages)")
            display_dataframe(issues.get("noindex_pages"), default_rows=10)
            st.markdown("#### Страницы вне Sitemap (Pages Outside Sitemap)")
            display_dataframe(issues.get("pages_outside_sitemap"), default_rows=10)

        # 4. Заголовки и Мета (Titles & Meta)
        elif menu_selection.startswith("📝"):
            st.markdown("### Заголовки страниц и описания (Titles & Meta Descriptions)")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                card("Пропущенные Title", str(res["missing_title"]))
            with col2:
                card("Дубликаты Title", str(res["duplicate_title"]))
            with col3:
                card("Пропущенные Meta", str(res["missing_desc"]))
            with col4:
                card("Дубликаты Meta", str(res["duplicate_desc"]))
                
            st.markdown("#### Пропущенные Title (Missing Titles)")
            display_dataframe(issues.get("missing_titles"), default_rows=10)
            st.markdown("#### Дубликаты Title (Duplicate Titles)")
            display_dataframe(issues.get("duplicate_titles"), default_rows=10)
            st.markdown("#### Пропущенные Meta Description")
            display_dataframe(issues.get("missing_descriptions"), default_rows=10)
            st.markdown("#### Дубликаты Meta Description")
            display_dataframe(issues.get("duplicate_descriptions"), default_rows=10)

        # 5. Заголовки H1-H2 и Вложенность
        elif menu_selection.startswith("🏷️"):
            st.markdown("### Заголовки H1-H2 и Глубина вложенности")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                card("Пропущенные H1", str(res["missing_h1"]))
            with col2:
                card("Дубликаты H1", str(res["duplicate_h1"]))
            with col3:
                card("Пропущенные H2", str(res["missing_h2"]))
            with col4:
                card("Макс. вложенность", str(res["crawl_depth_max"]))
                
            st.markdown("#### Распределение по глубине вложенности")
            depth_series = pd.Series(res["crawl_depth_dist"])
            plot_bar(depth_series, "Распределение глубины (Crawl Depth)", "#0ea5e9")
            
            st.markdown("#### Пропущенные H1 (Missing H1)")
            display_dataframe(issues.get("missing_h1s"), default_rows=10)
            st.markdown("#### Дубликаты H1 (Duplicate H1)")
            display_dataframe(issues.get("duplicate_h1s"), default_rows=10)
            st.markdown("#### Пропущенные H2 (Missing H2)")
            display_dataframe(issues.get("missing_h2s"), default_rows=10)

        # 6. Ссылки и Перелинковка (Links)
        elif menu_selection.startswith("🔗"):
            st.markdown("### Перелинковка и связи (Links)")
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                card("Сироты (Orphan Pages)", str(res["orphan_pages"]))
            with col2:
                card("Среднее кол-во Inlinks", str(res["inlinks_avg"]))
            with col3:
                card("Среднее кол-во Outlinks", str(res["outlinks_avg"]))
            with col4:
                card("Среднее кол-во Ext. Links", str(res["external_outlinks_avg"]))
                
            st.markdown("#### Страницы без внутренних ссылок (Orphan Pages)")
            display_dataframe(issues.get("orphan_pages"), default_rows=10)
            st.markdown("#### Страницы с внешними исходящими ссылками (External Outlinks)")
            display_dataframe(issues.get("external_outlinks"), default_rows=10)

        # 7. Контент и Скорость (Speed)
        elif menu_selection.startswith("⚡"):
            st.markdown("### Текстовый контент и Скорость загрузки (Speed & Content)")
            col1, col2, col3 = st.columns(3)
            with col1:
                card("Мало контента (<200 слов)", str(res["thin_content"]))
            with col2:
                card("Медленные страницы (>=2с)", str(res["slow_pages"]))
            with col3:
                card("Среднее время ответа", f"{res['avg_response_time']} ms")
                
            st.markdown("#### Показатели Core Web Vitals")
            if res["core_web_vitals"]:
                cwv_table = []
                for k, v in res["core_web_vitals"].items():
                    cwv_table.append([k, v["avg"], v["max"], v["poor"]])
                cwv_df = pd.DataFrame(cwv_table, columns=["Метрика", "Среднее", "Максимум", "Кол-во критических страниц"])
                st.dataframe(cwv_df, use_container_width=True, hide_index=True)
            else:
                st.info("Данные Core Web Vitals из PageSpeed API не были собраны.")
                
            st.markdown("#### Страницы с малым количеством контента (Thin Content)")
            display_dataframe(issues.get("thin_content"), default_rows=10)
            st.markdown("#### Медленные страницы (Slow Pages)")
            display_dataframe(issues.get("slow_pages"), default_rows=10)

        # 8. Изображения (Images)
        elif menu_selection.startswith("🖼️"):
            st.markdown("### Изображения и оптимизация (Images)")
            col1, col2 = st.columns(2)
            with col1:
                card("Всего изображений", str(res["images"]))
            with col2:
                card("Большие изображения (>100KB)", str(res["large_images"]))
                
            st.markdown("#### Большие изображения (Large Images)")
            display_dataframe(issues.get("large_images"), default_rows=10)

        # 9. Микроразметка (Schema.org)
        elif menu_selection.startswith("🧩"):
            st.markdown("### Структурированные данные (Structured Data)")
            card("Страницы с разметкой", f"{res['schema_present']}")
            
            if res["schema_types"]:
                st.markdown("#### Популярные типы разметки Schema.org")
                plot_bar(pd.Series(res["schema_types"]), "Schema Types Detected", "#10b981")

        # 10. Социальные теги (Social Tags)
        elif menu_selection.startswith("📣"):
            st.markdown("### Социальные мета-теги (Social Meta Tags)")
            col1, col2 = st.columns(2)
            with col1:
                card("Без OpenGraph тегов", str(res["missing_opengraph"]))
            with col2:
                card("Без Twitter Cards тегов", str(res["missing_twitter_cards"]))
                
            st.markdown("#### Страницы без OpenGraph тегов")
            display_dataframe(issues.get("missing_opengraph"), default_rows=10)
            st.markdown("#### Страницы без Twitter Cards тегов")
            display_dataframe(issues.get("missing_twitter_cards"), default_rows=10)

        # 11. Экспорт отчетов (Exports)
        elif menu_selection.startswith("📥"):
            st.markdown("### Download Automatically Generated Reports")
            st.caption("Download individual issue sheets as CSV, or package everything at once.")
            
            # Download Zip
            zip_path = res["zip_path"]
            if os.path.exists(zip_path):
                with open(zip_path, "rb") as f:
                    zip_bytes = f.read()
                st.download_button(
                    label="📥 Download All Issue CSVs (ZIP Archive)",
                    data=zip_bytes,
                    file_name="seo_audit_reports.zip",
                    mime="application/zip",
                    use_container_width=True,
                )
                
            st.divider()
            
            # Individual report lists
            st.markdown("#### Download Individual CSV Files")
            cols_col = st.columns(2)
            
            issue_list = list(res["export_paths"].items())
            mid = len(issue_list) // 2
            
            with cols_col[0]:
                for name, path in issue_list[:mid]:
                    if os.path.exists(path):
                        with open(path, "rb") as f:
                            data = f.read()
                        st.download_button(
                            label=f"Download {name.replace('_', ' ').title()}.csv",
                            data=data,
                            file_name=f"{name}.csv",
                            mime="text/csv",
                            key=f"dl_{name}"
                        )
            with cols_col[1]:
                for name, path in issue_list[mid:]:
                    if os.path.exists(path):
                        with open(path, "rb") as f:
                            data = f.read()
                        st.download_button(
                            label=f"Download {name.replace('_', ' ').title()}.csv",
                            data=data,
                            file_name=f"{name}.csv",
                            mime="text/csv",
                            key=f"dl_{name}"
                        )




if __name__ == "__main__":
    main()
