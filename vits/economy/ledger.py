"""Double-entry ledger in whole centavos.

Every movement has a source and a destination, so the sum of all balances is always zero.
The outside world is explicit (accounts ``ext.*``) and is the only place allowed to go
negative: that is where money enters or leaves the city, and the totals show how much.
A payment that cannot be made is refused; the caller must record an obligation. Nothing is
ever clipped to zero.
"""
from __future__ import annotations

JOURNAL_LIMIT = 2500  # entries kept for display; totals per account and category are never discarded


class InsufficientFunds(Exception):
    pass


class Ledger:
    __slots__ = ("balances", "totals", "journal", "entries")

    def __init__(self):
        self.balances: dict[str, int] = {}
        self.totals: dict[str, dict[str, int]] = {}  # account -> category -> signed centavos
        self.journal: list[list] = []  # [time, source, destination, centavos, category, memo]
        self.entries = 0

    def balance(self, account: str) -> int:
        return self.balances.get(account, 0)

    def post(self, t: int, source: str, destination: str, amount: int, category: str, memo: str = "") -> None:
        if not isinstance(amount, int) or amount <= 0:
            raise ValueError(f"amount must be a positive whole number of centavos, got {amount!r}")
        if source == destination:
            raise ValueError("source and destination are the same account")
        have = self.balances.get(source, 0)
        if have < amount and not source.startswith("ext."):
            raise InsufficientFunds(f"{source} has {have}, needs {amount}")
        self.balances[source] = have - amount
        self.balances[destination] = self.balances.get(destination, 0) + amount
        for account, signed in ((source, -amount), (destination, amount)):
            by = self.totals.setdefault(account, {})
            by[category] = by.get(category, 0) + signed
        self.entries += 1
        self.journal.append([t, source, destination, amount, category, memo])
        if len(self.journal) > JOURNAL_LIMIT * 1.2:
            del self.journal[:-JOURNAL_LIMIT]

    def problems(self) -> list[str]:
        """Accounting identities; an empty list means the books close."""
        out = []
        if sum(self.balances.values()):
            out.append(f"soma dos saldos = {sum(self.balances.values())}")
        for account, value in self.balances.items():
            if value < 0 and not account.startswith("ext."):
                out.append(f"{account} negativo: {value}")
            if sum(self.totals[account].values()) != value:
                out.append(f"{account}: categorias não fecham com o saldo")
        return out

    def external(self) -> dict[str, int]:
        """Net money that entered (negative) or left (positive) the city, by outside account."""
        return {a: b for a, b in sorted(self.balances.items()) if a.startswith("ext.")}

    def recent(self, accounts, limit: int = 30) -> list[list]:
        wanted, out = set(accounts), []
        for e in reversed(self.journal):
            if e[1] in wanted or e[2] in wanted:
                out.append(e)
                if len(out) == limit:
                    break
        return out

    def to_dict(self) -> dict:
        return {"balances": self.balances, "totals": self.totals, "journal": self.journal, "entries": self.entries}

    @classmethod
    def from_dict(cls, d: dict) -> "Ledger":
        led = cls()
        led.balances, led.totals, led.journal, led.entries = d["balances"], d["totals"], d["journal"], d["entries"]
        return led
