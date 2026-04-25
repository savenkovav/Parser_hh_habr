# Parser HH/Habr (MVP)

Web-interface resume parser without API, based on Selenium.

## MVP status

- `hh.ru`: implemented (run by search URL and by resume IDs)
- `career.habr.com`: scaffold prepared, implementation is next stage

## Setup

1. Create virtual environment:
   - Windows PowerShell:
     - `python -m venv .venv`
     - `.venv\Scripts\Activate.ps1`
2. Install deps:
   - `pip install -r requirements.txt`
3. Copy env template:
   - copy `.env.example` to `.env`
   - fill `HH_ACCOUNTS` and other values

## Run HH parser

- By ready search URL:
  - `python run_hh.py --search-url "https://hh.ru/search/resume?..."`
- By resume IDs list:
  - `python run_hh.py --ids "123abc,456def"`
- By file with IDs:
  - `python run_hh.py --ids-file "ids.txt"`

Optional:
- `--max-pages 5`
- `--output "output/hh_custom.xlsx"`

## Output

- XLSX file in `output/`
- one row = one resume
- dedupe key: `platform + resume_id`
- columns:
  - base fields (id/url/title/name/location/age/salary/experience/updated)
  - dynamic field `raw_visible_snippets` from visible interface chunks

## Notes

- The parser only uses data available in the visible web UI.
- No API calls are used.
- If page markup changes, selectors may require updates.
