"""Stellar testnet wallet + auditable receipt trail.

Testnet only. Keys are generated at runtime and never written to disk.
The memo of each payment carries the receipt id, so the on-chain record
and the local audit log can be joined by anyone.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from dataclasses import asdict, dataclass
from decimal import Decimal

from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"


@dataclass
class Receipt:
    receipt_id: str
    timestamp_utc: str
    agent_account: str
    recipient: str
    amount_xlm: str
    service: str
    agent_reasoning: str
    policy_decision: str
    policy_rule: str
    policy_detail: str
    tx_hash: str | None = None
    explorer_url: str | None = None


class AuditLog:
    """Append-only JSONL receipt trail. Rejections are logged too —
    an audit trail that only shows successes is marketing, not audit."""

    def __init__(self, path: str = "receipts.jsonl") -> None:
        self.path = path
        self.receipts: list[Receipt] = []

    def add(self, receipt: Receipt) -> Receipt:
        self.receipts.append(receipt)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(receipt)) + "\n")
        return receipt


def receipt_id_for(recipient: str, amount: Decimal, reason: str) -> str:
    digest = hashlib.sha256(
        f"{recipient}|{amount}|{reason}|{time.time()}".encode()
    ).hexdigest()
    return digest[:16]


class TestnetWallet:
    """A throwaway Stellar testnet account, funded by Friendbot."""

    def __init__(self, server: Server | None = None) -> None:
        self.server = server or Server(HORIZON_TESTNET)
        self.keypair = Keypair.random()

    @property
    def public_key(self) -> str:
        return self.keypair.public_key

    def fund_with_friendbot(self) -> None:
        url = f"{FRIENDBOT}/?addr={self.public_key}"
        last_err: Exception | None = None
        for attempt in range(5):
            try:
                req = urllib.request.Request(
                    url, headers={"User-Agent": "orbitguard-demo/0.1"})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    resp.read()
                return
            except Exception as err:  # Friendbot is occasionally flaky
                last_err = err
                time.sleep(3 * (attempt + 1))
        raise RuntimeError(f"Friendbot funding failed: {last_err}")

    def balance_xlm(self) -> Decimal:
        account = self.server.accounts().account_id(self.public_key).call()
        for bal in account["balances"]:
            if bal["asset_type"] == "native":
                return Decimal(bal["balance"])
        return Decimal("0")

    def pay(self, recipient: str, amount_xlm: Decimal, memo: str) -> str:
        """Submit a native XLM payment; returns the transaction hash."""
        source = self.server.load_account(self.public_key)
        tx = (
            TransactionBuilder(
                source_account=source,
                network_passphrase=Network.TESTNET_NETWORK_PASSPHRASE,
                base_fee=100,
            )
            .append_payment_op(
                destination=recipient,
                asset=Asset.native(),
                amount=str(amount_xlm),
            )
            .add_text_memo(memo[:28])  # Stellar text memo limit
            .set_timeout(300)
            .build()
        )
        tx.sign(self.keypair)
        response = self.server.submit_transaction(tx)
        return response["hash"]


def explorer_tx_url(tx_hash: str) -> str:
    return f"https://stellar.expert/explorer/testnet/tx/{tx_hash}"
