from __future__ import annotations

from src.parsers.habr_parser import HabrResumeParser


def main() -> None:
    parser = HabrResumeParser()
    parser.parse()


if __name__ == "__main__":
    main()
