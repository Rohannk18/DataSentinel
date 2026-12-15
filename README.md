# DataSentinel

[Try the live demo](https://datasentinel-rohan.netlify.app/) · [Quick walkthrough](#five-minute-demo) · [Benchmark results](benchmark-results.json)

DataSentinel helps analysts find incomplete records, review proposed fixes and save a clean workbook. Select a few cells, define a condition or apply a pipeline across the table. Every proposed change can be reviewed before it is applied.

![DataSentinel showing quality checks on a multilingual sample](docs/dashboard.png)

| Edition | Capabilities |
| --- | --- |
| Public demo | Synthetic sample, Excel and worksheet selection, CSV and text import, multilingual cleaning, turnover sorting and Excel export in the browser |
| Local application | Python and Flask server, Excel and Parquet import, SQL connectors, optional translation, SQLite checkpoints and scheduled file monitoring |

**Performance.** A Windows Chrome test loaded 100,000 synthetic rows in 3.96 seconds and applied 99,998 reviewed edits in 4.45 seconds including preview. The test verified full undo. See [the benchmark script](benchmark.py) to reproduce the run.

## Launch

On Windows with Python 3.13, double-click Start.cmd. Keep the console open and use http://127.0.0.1:7843/ in Chrome. Stop with Ctrl+C. If dependencies are missing, run the following in the project directory.

    python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe app.py

## Netlify browser edition

Open [DataSentinel on Netlify](https://datasentinel-rohan.netlify.app/) or open [netlify/index.html](netlify/index.html) locally. Select **Import file** and choose an Excel workbook (.xlsx, .xls or .xlsm), CSV, TSV, TXT or LOG file. For a workbook with multiple sheets, use the sheet selector to switch tables. The first populated row supplies column names. Export any edits before switching sheets.

The bundled SheetJS Community Edition 0.20.3 reader runs in a browser worker. Workbook data stays on your device. Macros are not executed. The reader imports cell values, not a working copy of the original formulas or macros. Limits are 12 MB per file, 200 columns and 200,000 data cells per sheet. The SheetJS Apache 2.0 license is embedded in the HTML.

Netlify publishes only the **netlify** directory. No build command is needed. For manual deployment, upload that directory or its index.html file. The root index.html is the separate local Flask interface. Monitoring, SQLite, Parquet, Ollama and server checkpoints need the Python server.

Offline checkpoints use browser storage, which may be unavailable, cleared or full. Export important results. Browser storage is separate from server storage.

## Five-minute demo

1. Open the branch directory demo. Select Units, turn on digit conversion, choose Kannada and preview. Only ೪೫ should become 45. Check the result and undo it.
2. Clear selection. Select Units and ask Assistant to “normalize digits then fill with median”. Inspect and reorder the proposed steps, then preview. Row 4 should get 15. Save a checkpoint. Reopen the version and try Undo.
3. Select City and open Languages. Choose Hindi and preview glossary matches. Look at Similar values to inspect equivalent city names. Repeated rows are candidates for review.
4. Open Inbox monitor. Copy examples/baseline.csv to inbox first. Wait for the baseline, configure automation, then copy examples/changed.csv. Inspect the drift alerts and open the held batch from Saved versions.

## Sorting and scrolling

Select Turnover Range under Sort by for high-to-low sorting. Click any column heading to sort, click again to reverse, or choose Reset order. Indian currency grouping, decimal digits, lakh, crore, million and billion are normalized to a common scale. Ranges use the lower bound first, then the upper bound, and blank values stay last. No currency exchange rates are applied. Select Export sorted Excel beside Reset order to save all rows from the current sheet in the displayed order. The button reads Export Excel before sorting. Excel export works offline, uses literal text values, freezes the header row and adds filters. It does not copy formatting, formulas or other worksheets from the original. CSV and JSON follow the same order. Row IDs, row filters, forward fill and checkpoints use the original source order. Resetting order does not undo repairs.

Scroll directly through the entire file without page buttons. Over 1,000 rows, the table renders a window around the current position. Use the scrollbar to reach any row. Run python sort_browser.py with Playwright and Chrome to verify sorting, selections, exports and access to the last row.

## Working with data

- Select individual cells by clicking. Row/column ticks replace cell picks and vice versa. With nothing selected, all unlocked cells qualify. The selection count is before conditions. Row ranges are 1-based. Ranges, script filters, conditions and locks further narrow the eligible cells. Clear selection preserves locks and cleaning rules. Review rules when switching files.
- The sidebar applies its checked operations in order, then blank replacement and literal find/replace. The pipeline has its own operations. Both use the grid scope. Numeric filters use ordinary JavaScript numbers. To filter native numerals, convert them first.
- The preview initially checks all proposed edits across pages of 250. Uncheck all for opt-in review. Bulk changes request confirmation. Only approved values are changed. Undo and redo restore complete batches, even if later locks differ.
- History lists current batches. Save checkpoint retains values, locks, undo/redo and quarantine reasons. Open a checkpoint to work on a copy. Export JSON for precise text, or CSV for spreadsheets. Import CSV as text to avoid formula execution and loss of leading zeroes. Export does not reconstruct spreadsheet formulas or styling.
- The engine supports up to 200,000 cells, 200 columns and 12 MB per HTTP request. Large checkpoint histories may exceed the request limit. Use smaller partitions. Processing is in memory. Avoid compressed files with huge expanded contents. Data is interpreted as text, so typed nulls and empty strings can coincide.

## Cleaning and analysis

The assistant uses a small multinomial Naive Bayes model trained from embedded English command examples. It proposes operations from a fixed vocabulary. Try “find duplicates”, “detect outliers”, “lowercase” or “trim spaces then normalize digits”. Separate operations with “then”. Set columns and conditions in the grid. The assistant can misinterpret instructions and never runs arbitrary code.

Pipeline builder supports drag and drop, arrow buttons and a browser-saved sequence. Save and Load replace one local recipe. It does not persist scope. Statistics are recomputed after each step within the selected cells of each column. Mean and median skip mixed columns. Mode counts exact strings. Forward fill follows selected row order. Blank means empty or whitespace. Dates, identifiers, financial amounts and medical fields need human review.

Outliers uses linearly interpolated quartiles with 1.5 × IQR fences and at least four finite numeric observations. Select flagged cells to investigate. Select only measures you intend to analyze. Extreme values are never removed automatically.

Similar values normalizes case and whitespace, maps known aliases and glossary entries, then compares candidates sharing a first character using normalized Levenshtein similarity. It uses a 75% threshold, 80-character limit, up to 100 prior candidates per block, 40,000 comparisons and 200 suggestions. This can miss matches and produce false positives. Compare other identifiers before merging.

## Languages

Unicode NFC, whitespace handling and decimal digit conversion work across scripts. The script filter distinguishes Latin, Devanagari, Kannada, mixed, neutral and other cells. It cannot distinguish every language sharing a script. Mixed cells are processed as a whole.

Languages offers 20 built-in English, Hindi and Kannada terms with complete-cell matching. Edit aliases in the sidebar to standardize additional labels. Map Indic script converts corresponding Devanagari and Kannada characters and leaves unsupported signs intact. It is a character mapping, not phonetic translation.

For online free-text translation, choose a few cells, open Languages, select a target and choose Review online translation. A second screen lists exactly what will be sent. Only the explicit send button contacts Google Translate. This optional endpoint is unofficial and may be rate limited or unavailable. It receives the text in URL parameters. Do not send confidential data. Check the output before applying it. Up to ten distinct strings per request and 500 characters per string are supported. The live Chrome test used the synthetic sentence “Your order is ready” for Hindi and Kannada.

For local free-text translation, run Ollama with a suitable multilingual model on the same machine as the Python server. Enter its installed model name under Languages. The adapter calls the fixed loopback endpoint on port 11434 and sends up to 30 distinct selected strings of 500 characters each. Verify every result. No model weights are bundled. The Docker container's localhost is separate from the host. Use the native app for host Ollama. The model adapter has been tested with simulated responses only.

## Connectors and privacy

- Import CSV/TSV with UTF-8, UTF-16 or Windows-1252. Use unique nonblank headers. Import a JSON object, JSON array, JSONL, text lines, Parquet or an Excel sheet. Use flat records. Nested data may become text.
- SQLite import reads a database snapshot into memory, lists ordinary tables and loads the selected table with writes disabled. Use an exported copy of an idle database. Binary fields, views and live database writes are unsupported.
- Connect data requests a public HTTPS URL directly from the browser without credentials. The response must permit CORS and return a JSON array of objects. No server proxy or API key storage is included. Use trusted small endpoints only. Browser tests use a mock response.
- No account or encryption layer is provided. Keep access on loopback. Checkpoints and automated results persist unencrypted in workspace.sqlite. Events and policy are in events.json. Saved rules and pipelines use local browser storage. A OneDrive Desktop can sync files to cloud storage. For sensitive data, move the project and inbox to a nonsynced folder first.

## Configured SQL databases

The optional DS_DATABASE_URL environment variable is read only by the backend. Set it for the server process and use a dedicated read-only account. Supported URL prefixes are sqlite:///, postgresql+psycopg:// and mysql+pymysql://. Use proper TLS settings for remote connections. Never put real credentials in the project or a screenshot. Install requirements.txt first. In Connect data choose List tables, select one and import it. Only tables in the default schema are listed. There is no arbitrary SQL input and no write-back. The source connection is closed after import. The browser test creates a real temporary SQLite database. PostgreSQL and MySQL need separately provisioned databases.

## Profile and repair suggestions

The top bar shows nonblank cells divided by all cells, nonblank cells without spacing or NFC issues divided by nonblank cells, and distinct complete rows divided by all rows. These measurements describe the full dataset. Review suggestions inspects just the active selection and proposes an editable pipeline. A high percentage cannot prove that values are factually correct.

## Inbox automation

The server looks for new or changed files every 15 seconds. Use a single consistent feed and place finished files in inbox. The first readable file becomes the fixed baseline. Refreshing the monitor also triggers a scan. Use UTF-8 and the first worksheet/table. Checks compare headers, row count changes over 25%, blank-share increases over 10 percentage points and numeric-share changes over 25 percentage points. Numeric share recognizes simple signed decimal strings. The monitor retains up to 100 events.

Configure automation before adding subsequent files. It is off by default. Choose required fields, columns for end trimming and NFC, and optional repeated-row quarantine. Any drift alert holds the full batch. Otherwise invalid rows are retained in original form, and clean rows go to Ready. Import errors produce alerts only. Open a saved result and use Why held? for original row numbers. The system does not overwrite source files or automatically publish results. To reset the baseline, stop the server, archive inbox inputs and rename events.json. Keep workspace.sqlite if you want the saved versions.

## Docker deployment

Install Docker with Compose and use Linux containers. Stop any native instance using port 7843. From this folder run

    docker compose up --build -d
    docker compose ps
    docker compose logs studio

Open http://127.0.0.1:7843/ and check the monitor. Waitress runs under UID 10001. The host inbox is mounted read-only. State lives in the named volume, separate from native checkpoints. Keep the inbox readable by the container user. Use docker compose down to stop while preserving the volume. The Compose syntax and Waitress endpoints were checked locally. A Docker engine was unavailable for an image build or container smoke test.

## Verification

Run the commands below from the project root. The browser scripts require Google Chrome and Python Playwright. Node tests use built-in modules.

    python -m unittest -v
    node test_rules.cjs
    node test_offline.cjs
    node test_analysis.cjs
    python -m pip install playwright
    python browser_test.py
    python sort_browser.py
    python benchmark.py

The browser test uses a temporary workspace and a random loopback port. It reports whether it used live TCP or the fallback Flask test transport. The benchmark generates 100,000 rows, measures median Python import/profile time over three runs and tests bulk editing in offline Chrome. It excludes edits on two different pages and checks full undo. See benchmark-results.json for the measured run. These timings describe one machine, not a service guarantee.

## Source map

app.py handles imports, monitoring, validation and SQLite history. extensions.py provides SQLite file reading and model integration. index.html contains the standalone interface and browser-side repair engine. production.py is the container entrypoint. The test and benchmark files use synthetic data.

For the optional live online translation test run browser_test.py with DS_LIVE_TEST set to 1. This sends only a fixed synthetic sample. The default test uses no translation service.

