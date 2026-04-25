from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Iterable, List
from urllib.parse import parse_qs, urlparse

from selenium.common.exceptions import TimeoutException
from selenium.webdriver import Chrome
from selenium.webdriver.common.by import By

from src.core.accounts import AccountRotator
from src.core.config import AppConfig
from src.models.resume import ResumeRecord
from src.utils.retry import with_retry


@dataclass
class HHParseResult:
    records: List[ResumeRecord]
    errors: List[str]


class HHResumeParser:
    def __init__(self, driver: Chrome, config: AppConfig) -> None:
        self.driver = driver
        self.config = config
        self.accounts = AccountRotator(config.hh_accounts)

    def login_if_needed(self) -> None:
        if not self.accounts.has_accounts():
            return
        account = self.accounts.current()
        self.driver.get(f"{self.config.hh_base_url}/account/login")
        time.sleep(1.0)
        try:
            login_input = self.driver.find_element(By.NAME, "login")
            password_input = self.driver.find_element(By.NAME, "password")
            login_input.clear()
            login_input.send_keys(account.login)
            password_input.clear()
            password_input.send_keys(account.password)
            submit = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            submit.click()
            time.sleep(2.0)
        except Exception:
            # On HH login form can vary by AB-tests; parser continues in current session.
            return

    def parse_by_search_url(self, search_url: str, max_pages: int = 3) -> HHParseResult:
        errors: List[str] = []
        collected: List[ResumeRecord] = []

        self.login_if_needed()
        page = 0
        current_url = search_url
        while current_url and page < max_pages:
            page += 1
            try:
                page_records, next_url = with_retry(
                    lambda: self._parse_search_page(current_url),
                    retries=self.config.max_retries,
                    delay_seconds=self.config.retry_delay_seconds,
                    on_retry=lambda n, e: errors.append(
                        f"Retry page {page}, attempt {n}: {e}"
                    ),
                )
                collected.extend(page_records)
                current_url = next_url
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Search page failed {current_url}: {exc}")
                if self.accounts.has_accounts():
                    self.accounts.next()
                break
        return HHParseResult(records=self._dedupe(collected), errors=errors)

    def parse_by_ids(self, resume_ids: Iterable[str]) -> HHParseResult:
        errors: List[str] = []
        collected: List[ResumeRecord] = []
        self.login_if_needed()
        for resume_id in resume_ids:
            clean_id = resume_id.strip()
            if not clean_id:
                continue
            url = f"{self.config.hh_base_url}/resume/{clean_id}"
            try:
                record = with_retry(
                    lambda: self._parse_resume_card(url),
                    retries=self.config.max_retries,
                    delay_seconds=self.config.retry_delay_seconds,
                    on_retry=lambda n, e: errors.append(
                        f"Retry resume {clean_id}, attempt {n}: {e}"
                    ),
                )
                if record:
                    collected.append(record)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Resume failed {clean_id}: {exc}")
                if self.accounts.has_accounts():
                    self.accounts.next()
        return HHParseResult(records=self._dedupe(collected), errors=errors)

    def _parse_search_page(self, url: str) -> tuple[List[ResumeRecord], str | None]:
        self.driver.get(url)
        time.sleep(1.2)
        cards = self.driver.find_elements(
            By.CSS_SELECTOR, "a[data-qa='serp-item__title'], a[href*='/resume/']"
        )

        results: List[ResumeRecord] = []
        seen = set()
        for card in cards:
            href = card.get_attribute("href")
            if not href or "/resume/" not in href:
                continue
            resume_id = self._extract_resume_id(href)
            if not resume_id or resume_id in seen:
                continue
            seen.add(resume_id)
            title = (card.text or "").strip()
            results.append(
                ResumeRecord(platform="hh", resume_id=resume_id, url=href, title=title)
            )

        for record in results:
            try:
                full = self._parse_resume_card(record.url, fallback=record)
                if full:
                    record.candidate_name = full.candidate_name
                    record.location = full.location
                    record.age = full.age
                    record.salary = full.salary
                    record.experience = full.experience
                    record.updated_at = full.updated_at
                    record.dynamic_fields = full.dynamic_fields
            except Exception:
                continue

        next_url = None
        next_btn = self.driver.find_elements(
            By.CSS_SELECTOR, "a[data-qa='pager-next'], a[data-qa='bloko-button'][rel='next']"
        )
        if next_btn:
            next_url = next_btn[0].get_attribute("href")
        return results, next_url

    def _parse_resume_card(
        self, resume_url: str, fallback: ResumeRecord | None = None
    ) -> ResumeRecord | None:
        self.driver.get(resume_url)
        time.sleep(1.2)
        if "captcha" in self.driver.current_url.lower():
            raise TimeoutException("Captcha detected.")

        current_url = self.driver.current_url
        resume_id = self._extract_resume_id(current_url) or (
            fallback.resume_id if fallback else ""
        )
        if not resume_id:
            return None

        title = self._text_or_default("h1", fallback.title if fallback else "")
        candidate_name = self._text_or_default(
            "[data-qa='resume-personal-name']", ""
        ) or self._first_non_empty(["h2", "[data-qa='resume-title']"])
        location = self._first_non_empty(
            [
                "[data-qa='resume-personal-address']",
                "[data-qa='resume-block-title-position'] + div",
            ]
        )
        age = self._extract_age(self.driver.page_source)
        salary = self._first_non_empty(["[data-qa='resume-block-salary']", "span"])
        experience = self._first_non_empty(
            ["[data-qa='resume-block-experience']", "[data-qa='resume-experience']"]
        )
        updated_at = self._extract_updated(self.driver.page_source)
        dynamic_fields = self._extract_dynamic_fields()

        return ResumeRecord(
            platform="hh",
            resume_id=resume_id,
            url=current_url,
            title=title,
            candidate_name=candidate_name,
            location=location,
            age=age,
            salary=salary,
            experience=experience,
            updated_at=updated_at,
            dynamic_fields=dynamic_fields,
        )

    def _extract_dynamic_fields(self) -> dict[str, str]:
        dynamic: dict[str, str] = {}
        pairs = self.driver.find_elements(
            By.CSS_SELECTOR, "[data-qa='resume-block-skills'] span, dl dt, dl dd"
        )
        text_chunks = [p.text.strip() for p in pairs if p.text and p.text.strip()]
        if text_chunks:
            dynamic["raw_visible_snippets"] = " | ".join(text_chunks[:30])
        return dynamic

    @staticmethod
    def _extract_resume_id(url: str) -> str:
        match = re.search(r"/resume/([a-zA-Z0-9]+)", url)
        if match:
            return match.group(1)
        parsed = urlparse(url)
        qs = parse_qs(parsed.query)
        return (qs.get("resume") or [""])[0]

    def _text_or_default(self, selector: str, default: str = "") -> str:
        elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
        if not elements:
            return default
        value = (elements[0].text or "").strip()
        return value or default

    def _first_non_empty(self, selectors: List[str]) -> str:
        for selector in selectors:
            value = self._text_or_default(selector)
            if value:
                return value
        return ""

    @staticmethod
    def _extract_age(page_source: str) -> str:
        match = re.search(r"(\d{2})\s*лет", page_source)
        return match.group(1) if match else ""

    @staticmethod
    def _extract_updated(page_source: str) -> str:
        match = re.search(r"Обновлено[^<\n\r]{0,50}", page_source)
        return match.group(0).strip() if match else ""

    @staticmethod
    def _dedupe(records: List[ResumeRecord]) -> List[ResumeRecord]:
        unique = {}
        for record in records:
            unique[record.unique_key] = record
        return list(unique.values())
