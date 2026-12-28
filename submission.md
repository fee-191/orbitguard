# DoraHacks submission — Stellar Hacks: Full Orbit

Deadline: **29 Dec 2026, 20:00 UTC** (03:00 ICT 30 Dec). Submit well
before; do not cut it close.

## Project name
OrbitGuard

## One-liner
A policy fence for agent wallets on Stellar: AI agents pay for
services autonomously, but only inside human-set caps, allowlists and
approval thresholds — with an auditable receipt for every attempt.

## Description (paste-ready)

In 2026 agents got wallets: x402 and MPP payments went live on
Stellar. But an agent with an unrestricted key is one prompt
injection away from draining its balance. OrbitGuard is the missing
safety layer between an AI agent and its money.

The agent decides what to buy and states its reasoning. A policy
engine — configured by the human, not the agent — decides whether the
payment may be signed: per-transaction cap, daily cap, recipient
allowlist, a human-approval threshold for larger payments, and a kill
switch that halts all spending instantly. Small routine payments flow
autonomously; anything unusual is rejected or held for a human.

Every attempt, approved or rejected, is written to an append-only
audit trail with the agent's reasoning and the policy rule that
decided. Executed payments carry their receipt id in the Stellar
transaction memo, so anyone can join the on-chain record to the audit
log. The demo includes an HTTP-402-style paid API that only returns
data after verifying payment on Stellar testnet via Horizon.

Run it with one command: `pip install -r requirements.txt && python3 demo.py`
Testnet only, throwaway keys generated at runtime, no secrets.

## Problem / solution
- **Problem:** agent payments are live, but agent key management is
  binary — either the agent can't pay at all, or it can pay anything.
  Owners need graduated trust: autonomy for small routine spend,
  human approval for the rest, and proof of what happened.
- **Solution:** policy-first agent wallet. Caps + allowlist +
  threshold + kill switch enforced before signing; reasoning-logged
  receipts for every attempt; on-chain memo joins audit to chain.

## How it maps to judging (Working 30 / Innovation 25 / Market 25 / Code 20)
- **Working product (30):** runs end-to-end on Stellar testnet with
  one command; real Friendbot-funded accounts, real payments, real
  Horizon verification by the paid service. Verified tx hashes are in
  the README. Honest limitations are stated, not hidden.
- **Innovation (25):** most agent-payment demos show an agent paying.
  OrbitGuard shows an agent being *stopped* — policy rejection,
  allowlist defence against a social-engineering DM, human-approval
  hold, kill switch — and logs rejections as first-class audit
  events. Security-first twist on the 2026 "agents got wallets" track.
- **Market fit (25):** anyone giving an agent a budget — personal
  assistants buying API calls, businesses letting agents procure
  data/compute, parents of the agent economy. The buyer is the human
  who wants autonomy without blank-cheque risk.
- **Code quality (20):** small, typed, single-responsibility modules
  (policy / wallet / service / agent), no secrets at rest, MIT
  licence, README + AGENTS.md with exact run instructions.

## Tech stack
Python 3.12, stellar-sdk, Horizon testnet, Friendbot. Native XLM
payments with receipt-id memos. No Soroban contract yet — on-chain
policy enforcement via smart-account delegation is roadmap item #1,
stated honestly in the README.

## What's novel
1. Rejections as audit events (over-cap, non-allowlisted, kill
   switch) logged with the agent's own reasoning.
2. Receipt-id memo joining off-chain audit log to on-chain tx.
3. Graduated trust model (autonomous / held-for-human / rejected)
   instead of binary key access.

## Roadmap
1. Soroban policy contract / smart-account delegation (on-chain caps).
2. USDC + x402/MPP compatibility for real paid APIs.
3. Hosted approve/deny UI + anomaly alerts.
4. Multi-agent budgets under one human policy.

## Links to include in the submission form
- Repo: (public GitHub URL — to be created by owner, see checklist.md)
- Demo video: optional per rules; script in video-script.md
- Testnet tx hashes: listed in README.md
