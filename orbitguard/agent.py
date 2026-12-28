"""GuardedAgent: an AI agent that can pay, inside a policy fence.

The agent decides WHAT to buy and states its reasoning. The policy
engine decides WHETHER the payment may be signed. Humans set the
policy, approve anything above the threshold, and hold the kill switch.
"""
from __future__ import annotations

import time
from decimal import Decimal

from .policy import Decision, PaymentRequest, Policy
from .service import PaidService
from .wallet import (AuditLog, Receipt, TestnetWallet, explorer_tx_url,
                     receipt_id_for)


class GuardedAgent:
    def __init__(self, name: str, policy: Policy, audit: AuditLog) -> None:
        self.name = name
        self.policy = policy
        self.audit = audit
        self.wallet = TestnetWallet()

    def setup(self) -> None:
        self.wallet.fund_with_friendbot()

    @property
    def public_key(self) -> str:
        return self.wallet.public_key

    def request_payment(self, req: PaymentRequest,
                        human_approved: bool = False) -> Receipt:
        """Evaluate policy; sign and submit only if allowed."""
        result = self.policy.evaluate(req)
        rid = receipt_id_for(req.recipient, req.amount_xlm, req.reason)
        receipt = Receipt(
            receipt_id=rid,
            timestamp_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            agent_account=self.public_key,
            recipient=req.recipient,
            amount_xlm=str(req.amount_xlm),
            service=req.service,
            agent_reasoning=req.reason,
            policy_decision=result.decision.value,
            policy_rule=result.rule,
            policy_detail=result.detail,
        )

        allowed = result.decision is Decision.APPROVED or (
            result.decision is Decision.NEEDS_HUMAN and human_approved
        )
        if allowed:
            tx_hash = self.wallet.pay(req.recipient, req.amount_xlm,
                                      memo=f"og:{rid}")
            self.policy.record_spend(req.amount_xlm)
            receipt.tx_hash = tx_hash
            receipt.explorer_url = explorer_tx_url(tx_hash)
            if result.decision is Decision.NEEDS_HUMAN:
                receipt.policy_decision = "approved_by_human"
        return self.audit.add(receipt)

    def buy_from_service(self, service: PaidService, resource: str,
                         reason: str) -> tuple[Receipt, dict]:
        """Full pay-per-call loop: quote -> policy -> pay -> verify -> data."""
        quote = service.quote(resource)
        req = PaymentRequest(
            recipient=quote["pay_to"],
            amount_xlm=Decimal(quote["price_xlm"]),
            reason=reason,
            service=f"{service.name}/{resource}",
        )
        receipt = self.request_payment(req)
        if receipt.tx_hash is None:
            return receipt, {"status": 402,
                             "error": f"policy {receipt.policy_decision}: "
                                      f"{receipt.policy_detail}"}
        return receipt, service.fetch(resource, receipt.tx_hash)
