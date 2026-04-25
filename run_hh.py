from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from src.core.browser import build_driver
from src.core.config import load_config
from src.exports.excel_exporter import ExcelExporter
from src.parsers.hh_parser import HHResumeParser


def _parse_ids(ids_arg: str | None, ids_file: str | None) -> list[str]:
    ids: list[str] = []
    if ids_arg:
        ids.extend([x.strip() for x in ids_arg.split(",") if x.strip()])
    if ids_file:
        text = Path(ids_file).read_text(encoding="utf-8")
        ids.extend([x.strip() for x in text.splitlines() if x.strip()])
    return ids


def main() -> None:
    parser = argparse.ArgumentParser(description="HH resumes parser (web UI only)")
    parser.add_argument("--search-url", help="Ready search URL from hh.ru")
    parser.add_argument("--ids", help="Comma separated resume IDs")
    parser.add_argument("--ids-file", help="Path to txt file with resume IDs")
    parser.add_argument("--max-pages", type=int, default=3, help="Max search pages")
    parser.add_argument(
        "--output",
        default=f"output/hh_resumes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
        help="Output xlsx file",
    )
    args = parser.parse_args()

    config = load_config()
    driver = build_driver(config)
    try:
        hh = HHResumeParser(driver=driver, config=config)
        ids = _parse_ids(args.ids, args.ids_file)

        if args.search_url:
            result = hh.parse_by_search_url(search_url=args.search_url, max_pages=args.max_pages)
        elif ids:
            result = hh.parse_by_ids(ids)
        else:
            raise ValueError("Provide --search-url OR --ids/--ids-file")

        ExcelExporter().export(result.records, args.output)

        print(f"Saved {len(result.records)} resumes to {args.output}")
        if result.errors:
            print("Warnings:")
            for err in result.errors:
                print(f" - {err}")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
