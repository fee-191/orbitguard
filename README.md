# OrbitGuard — policy-guarded agent payments on Stellar

**AI agents got wallets in 2026 (x402, MPP). OrbitGuard is the fence
around the wallet:** an agent can pay for services autonomously on
Stellar, but only inside a human-set policy — per-transaction cap,
daily cap, recipient allowlist, human-approval threshold, and a kill
switch. Every attempt, approved or rejected, is written to an audit
trail with the agent's stated reasoning, and every executed payment
carries its receipt id in the transaction memo so the on-chain record
and the audit log join up.

Built for **Stellar Hacks: Full Orbit** (Dec 2026). Testnet only —
no mainnet funds, no real keys.

## What it does

- **Policy engine** (`orbitguard/policy.py`) — checks every payment
  request before anything is signed: kill switch, allowlist,
  per-transaction cap, daily cap, human-approval threshold.
- **Guarded agent** (`orbitguard/agent.py`) — decides what to buy,
  states its reasoning, and can only spend through the policy engine.
- **Paid service** (`orbitguard/service.py`) — an HTTP-402-style
  pay-per-call API: it quotes a price in XLM, and only returns data
  after verifying the payment on Stellar testnet via Horizon.
- **Audit trail** (`orbitguard/wallet.py`) — append-only
  `receipts.jsonl`; rejections are logged too. An audit trail that
  only shows successes is marketing, not audit.

## How to run

```bash
pip install -r requirements.txt
python3 demo.py
```

That's the one command. It creates throwaway testnet accounts, funds
them with Friendbot, and runs a five-part scenario:

1. Agent autonomously buys 3 API calls (0.5 XLM each) — approved.
2. Agent attempts a 50 XLM payment (cap is 5) — **rejected**.
3. Agent attempts paying a non-allowlisted stranger who DM'd it —
   **rejected**.
4. A 3 XLM payment (above the 2 XLM human threshold) — **held**,
   then executed after human approval.
5. Kill switch engaged — everything **rejected**.

No environment variables, no secrets, no signup. Requires internet
access to Horizon testnet and Friendbot. A sample audit trail from a
real run is in `sample-receipts.jsonl`.

### Verified testnet transactions (17 Dec 2026 run)

- Agent account: `GB547D6Q6JFFU747KNLVGEYZZZ7SO6GGRRLLQ7HXBL7DE6WRREUVRPSG`
- Paid API call: https://stellar.expert/explorer/testnet/tx/d66bdb1fb23612d06b16b7934302fcd450c9fca4995bc0e83baa4462649fe2ee
- Paid API call: https://stellar.expert/explorer/testnet/tx/a3c77c7af96a4e3e96a90b9f53cfc596a65b5288371ea8c55554db2e2f35b137
- Paid API call: https://stellar.expert/explorer/testnet/tx/00aa848666eb103751405ee5e091eb75a98d7bb5c018940aafddf5a342d03814
- Human-approved payment: https://stellar.expert/explorer/testnet/tx/c9ba7691fa5d3d450e2cae14b0f5eeab7951cf2bb15190f767bf31bf0c06a947

## Architecture

```
 agent reasoning ──► PaymentRequest ──► Policy engine ──► sign + submit
 (what & why)                           (caps, allowlist,   (Stellar testnet)
                                         threshold, kill)         │
                                              │                   ▼
                                              └────► AuditLog ◄── tx hash
                                                     (receipts.jsonl,
                                                      incl. rejections)
 paid service: quote (402) ──► verify payment on Horizon ──► return data
```

## Security model

- **Least privilege by construction.** The agent's key can only ever
  move money the policy allows; the policy is set by the human, not
  the agent. A prompt-injected or malfunctioning agent hits the cap,
  the allowlist, or the kill switch — not the user's balance.
- **Human in the loop where it matters.** Small, routine, allowlisted
  payments flow autonomously; anything above the threshold waits for
  a human. The human can halt all spending instantly (kill switch).
- **Auditable by default.** Reasoning + policy decision + tx hash for
  every attempt; receipt id in the on-chain memo.
- **No secrets at rest.** Demo keys are generated at runtime, never
  written to disk. Testnet only.

## Honest limitations

- The paid service is a mock (in-process), not a hosted HTTP API; the
  402 quote/verify loop is real, the weather data is not.
- Policy state (daily spend) is in-memory; a production version needs
  durable storage and, ideally, enforcement via Stellar smart-account
  delegation / Soroban so the fence holds even if the agent process
  is compromised.
- Native XLM only; stablecoin (USDC) support is roadmap.
- The agent's "reasoning" in the demo is scripted strings; in
  production it comes from the LLM and is logged verbatim for review.

## Roadmap

1. Soroban policy contract / smart-account delegation so caps and
   allowlists are enforced on-chain, not just in-process.
2. USDC + x402/MPP compatibility so real paid APIs can be bought.
3. Hosted approval UI (push approve/deny) and anomaly alerts.
4. Multi-agent budgets: per-agent sub-caps under one human policy.

## License

MIT. All funds used are Stellar testnet XLM with no monetary value.
