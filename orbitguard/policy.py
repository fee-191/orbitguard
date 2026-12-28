"""OrbitGuard policy engine.

Every payment an AI agent wants to make is checked against a human-set
policy BEFORE anything is signed. The agent never holds an unrestricted
key: it holds a key whose spending is fenced by these rules.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class Decision(Enum):
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_HUMAN = "needs_human_approval"


@dataclass
class PaymentRequest:
    recipient: str          # Stellar public key (G...)
    amount_xlm: Decimal
    reason: str             # agent's stated reasoning, logged verbatim
    service: str = ""       # what is being bought, e.g. "weather-api/forecast"


@dataclass
class PolicyResult:
    decision: Decision
    rule: str               # which rule decided
    detail: str


@dataclass
class Policy:
    per_tx_cap_xlm: Decimal = Decimal("5")
    daily_cap_xlm: Decimal = Decimal("20")
    # Above this amount a human must approve, even if under the caps.
    human_approval_threshold_xlm: Decimal = Decimal("2")
    allowlist: set[str] = field(default_factory=set)
    # Kill switch: if this file exists, every payment is rejected.
    kill_switch_file: str = "KILL_SWITCH"

    def __post_init__(self) -> None:
        self._spent_today = Decimal("0")
        self._day = time.strftime("%Y-%m-%d", time.gmtime())

    def _roll_day(self) -> None:
        today = time.strftime("%Y-%m-%d", time.gmtime())
        if today != self._day:
            self._day = today
            self._spent_today = Decimal("0")

    @property
    def spent_today(self) -> Decimal:
        self._roll_day()
        return self._spent_today

    def evaluate(self, req: PaymentRequest) -> PolicyResult:
        self._roll_day()
        if os.path.exists(self.kill_switch_file):
            return PolicyResult(Decision.REJECTED, "kill_switch",
                                "Kill switch is engaged; all payments halted.")
        if req.amount_xlm <= 0:
            return PolicyResult(Decision.REJECTED, "positive_amount",
                                "Amount must be positive.")
        if self.allowlist and req.recipient not in self.allowlist:
            return PolicyResult(Decision.REJECTED, "allowlist",
                                f"Recipient {req.recipient[:8]}… is not allowlisted.")
        if req.amount_xlm > self.per_tx_cap_xlm:
            return PolicyResult(Decision.REJECTED, "per_tx_cap",
                                f"{req.amount_xlm} XLM exceeds per-transaction cap "
                                f"of {self.per_tx_cap_xlm} XLM.")
        if self._spent_today + req.amount_xlm > self.daily_cap_xlm:
            return PolicyResult(Decision.REJECTED, "daily_cap",
                                f"Daily cap {self.daily_cap_xlm} XLM would be exceeded "
                                f"(spent {self._spent_today} XLM today).")
        if req.amount_xlm > self.human_approval_threshold_xlm:
            return PolicyResult(Decision.NEEDS_HUMAN, "human_threshold",
                                f"{req.amount_xlm} XLM is above the "
                                f"{self.human_approval_threshold_xlm} XLM "
                                "human-approval threshold.")
        return PolicyResult(Decision.APPROVED, "within_policy",
                            "Within caps, allowlisted, below human threshold.")

    def record_spend(self, amount_xlm: Decimal) -> None:
        self._roll_day()
        self._spent_today += amount_xlm
