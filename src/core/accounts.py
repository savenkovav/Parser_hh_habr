from __future__ import annotations

from typing import List

from src.core.config import Account


class AccountRotator:
    def __init__(self, accounts: List[Account]) -> None:
        self._accounts = accounts
        self._index = 0

    def has_accounts(self) -> bool:
        return bool(self._accounts)

    def current(self) -> Account:
        if not self._accounts:
            raise RuntimeError("No accounts configured.")
        return self._accounts[self._index]

    def next(self) -> Account:
        if not self._accounts:
            raise RuntimeError("No accounts configured.")
        self._index = (self._index + 1) % len(self._accounts)
        return self.current()
