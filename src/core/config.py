from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List

from dotenv import load_dotenv


@dataclass
class Account:
    login: str
    password: str


@dataclass
class AppConfig:
    hh_base_url: str
    habr_base_url: str
    hh_accounts: List[Account]
    habr_accounts: List[Account]
    headless: bool
    implicit_wait: int
    page_load_timeout: int
    max_retries: int
    retry_delay_seconds: int


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y"}


def _parse_accounts(raw: str | None) -> List[Account]:
    if not raw:
        return []
    items = []
    for part in raw.split(";"):
        chunk = part.strip()
        if not chunk:
            continue
        if ":" not in chunk:
            raise ValueError(
                "Invalid account format in .env. Use login:password;login2:password2"
            )
        login, password = chunk.split(":", 1)
        items.append(Account(login=login.strip(), password=password.strip()))
    return items


def load_config() -> AppConfig:
    load_dotenv()
    return AppConfig(
        hh_base_url=os.getenv("HH_BASE_URL", "https://hh.ru"),
        habr_base_url=os.getenv("HABR_BASE_URL", "https://career.habr.com"),
        hh_accounts=_parse_accounts(os.getenv("HH_ACCOUNTS")),
        habr_accounts=_parse_accounts(os.getenv("HABR_ACCOUNTS")),
        headless=_parse_bool(os.getenv("HEADLESS"), default=True),
        implicit_wait=int(os.getenv("SELENIUM_IMPLICIT_WAIT", "8")),
        page_load_timeout=int(os.getenv("SELENIUM_PAGE_LOAD_TIMEOUT", "45")),
        max_retries=int(os.getenv("MAX_RETRIES", "2")),
        retry_delay_seconds=int(os.getenv("RETRY_DELAY_SECONDS", "3")),
    )
