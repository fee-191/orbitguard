"""A mock paid API service: HTTP-402-style pay-per-call, settled in XLM.

The service quotes a price; the agent must pay on Stellar testnet and
present the transaction hash before the service returns data. This is
the x402 pattern in miniature, with a policy engine on the payer side.
"""
from __future__ import annotations

from decimal import Decimal

from stellar_sdk import Server

from .wallet import HORIZON_TESTNET, TestnetWallet


class PaidService:
    def __init__(self, name: str, price_xlm: Decimal) -> None:
        self.name = name
        self.price_xlm = price_xlm
        self.wallet = TestnetWallet()
        self.server = Server(HORIZON_TESTNET)
        self.calls_served = 0

    def setup(self) -> None:
        self.wallet.fund_with_friendbot()

    @property
    def pay_to(self) -> str:
        return self.wallet.public_key

    def quote(self, resource: str) -> dict:
        """402-style quote: what to pay, where, for what."""
        return {
            "status": 402,
            "resource": resource,
            "price_xlm": str(self.price_xlm),
            "pay_to": self.pay_to,
            "network": "stellar-testnet",
        }

    def _payment_verified(self, tx_hash: str) -> bool:
        try:
            tx = self.server.transactions().transaction(tx_hash).call()
            ops = self.server.operations().for_transaction(tx_hash).call()
        except Exception:
            return False
        if not tx.get("successful"):
            return False
        for op in ops["_embedded"]["records"]:
            if (
                op.get("type") == "payment"
                and op.get("to") == self.pay_to
                and Decimal(op.get("amount", "0")) >= self.price_xlm
            ):
                return True
        return False

    def fetch(self, resource: str, tx_hash: str) -> dict:
        if not self._payment_verified(tx_hash):
            return {"status": 402, "error": "payment not verified on testnet"}
        self.calls_served += 1
        return {
            "status": 200,
            "resource": resource,
            "data": f"[{self.name}] result for '{resource}' "
                    f"(paid call #{self.calls_served})",
        }
