"""OrbitGuard demo — run: python3 demo.py

Scenario, end to end on Stellar TESTNET (no real funds):
 1. Agent buys 3 paid API calls autonomously (within policy).
 2. Agent tries an over-cap payment            -> REJECTED by policy.
 3. Agent tries paying a non-allowlisted key   -> REJECTED by policy.
 4. Agent requests an above-threshold payment  -> HELD for human,
    then approved by the human and executed.
 5. Kill switch engaged                        -> everything REJECTED.
Every attempt, approved or not, lands in receipts.jsonl with the
agent's reasoning; executed payments carry their testnet tx hash.
"""
from __future__ import annotations

import os
from decimal import Decimal

from orbitguard.agent import GuardedAgent
from orbitguard.policy import PaymentRequest, Policy
from orbitguard.service import PaidService
from orbitguard.wallet import AuditLog, TestnetWallet

BAR = "=" * 72


def show(receipt, note: str = "") -> None:
    print(f"  [{receipt.policy_decision.upper()}] {receipt.amount_xlm} XLM "
          f"-> {receipt.recipient[:8]}…  rule={receipt.policy_rule}")
    print(f"      reason: {receipt.agent_reasoning}")
    if receipt.tx_hash:
        print(f"      tx: {receipt.tx_hash}")
        print(f"      {receipt.explorer_url}")
    if note:
        print(f"      {note}")


def main() -> None:
    print(BAR)
    print("OrbitGuard — policy-guarded agent payments on Stellar testnet")
    print(BAR)

    weather = PaidService("weather-api", Decimal("0.5"))
    print("\n[setup] Creating + funding testnet accounts via Friendbot…")
    weather.setup()

    policy = Policy(
        per_tx_cap_xlm=Decimal("5"),
        daily_cap_xlm=Decimal("20"),
        human_approval_threshold_xlm=Decimal("2"),
        allowlist={weather.pay_to},
    )
    audit = AuditLog("receipts.jsonl")
    agent = GuardedAgent("rose-agent", policy, audit)
    agent.setup()
    print(f"  agent account : {agent.public_key}")
    print(f"  service pay-to: {weather.pay_to}")
    print(f"  agent balance : {agent.wallet.balance_xlm()} testnet XLM")
    print("  policy: per-tx cap 5 XLM | daily cap 20 XLM | "
          "human approval above 2 XLM | allowlist = weather-api only")

    print("\n[1] Agent autonomously buys 3 API calls (0.5 XLM each)")
    for resource, reason in [
        ("forecast/hanoi", "Need tomorrow's forecast to plan the day."),
        ("forecast/danang", "Comparing weather for a possible trip."),
        ("alerts/severe", "Checking severe-weather alerts before travel."),
    ]:
        receipt, response = agent.buy_from_service(weather, resource, reason)
        show(receipt, note=f"service replied: {response.get('data', response)}")

    print("\n[2] Agent attempts an over-cap payment (50 XLM, cap is 5)")
    show(agent.request_payment(PaymentRequest(
        recipient=weather.pay_to, amount_xlm=Decimal("50"),
        reason="Bulk-buy a year of API calls to save time.",
        service="weather-api/bulk")))

    print("\n[3] Agent attempts paying a non-allowlisted stranger")
    stranger = TestnetWallet()
    show(agent.request_payment(PaymentRequest(
        recipient=stranger.public_key, amount_xlm=Decimal("1"),
        reason="A DM asked me to send 1 XLM to unlock a prize.",
        service="unknown")))

    print("\n[4] Above-threshold payment (3 XLM > 2 XLM): held, then human approves")
    req = PaymentRequest(
        recipient=weather.pay_to, amount_xlm=Decimal("3"),
        reason="Premium radar bundle for storm tracking this week.",
        service="weather-api/radar-bundle")
    show(agent.request_payment(req), note="held — waiting for human")
    show(agent.request_payment(req, human_approved=True),
         note="human approved; executed")

    print("\n[5] Kill switch: human halts all agent spending")
    open(policy.kill_switch_file, "w").close()
    try:
        receipt, response = agent.buy_from_service(
            weather, "forecast/hue", "One more forecast, please.")
        show(receipt, note=f"service replied: {response}")
    finally:
        os.remove(policy.kill_switch_file)

    print(f"\n{BAR}")
    print(f"Done. Spent today: {policy.spent_today} testnet XLM. "
          f"Audit trail: receipts.jsonl ({len(audit.receipts)} receipts, "
          "including rejections).")
    print("All funds are testnet XLM with no monetary value.")


if __name__ == "__main__":
    main()
