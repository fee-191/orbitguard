# AGENTS.md — how to run OrbitGuard

One command:

```bash
pip install -r requirements.txt && python3 demo.py
```

- Python 3.10+. Only dependency: `stellar-sdk`.
- No environment variables, no secrets, no accounts to create.
- Needs internet: Horizon testnet (`horizon-testnet.stellar.org`) and
  Friendbot (`friendbot.stellar.org`). Testnet only — never point this
  at mainnet; keys are throwaway and generated at runtime.
- Output: a five-part scenario (autonomous purchases, two policy
  rejections, a human-approved payment, kill switch) and an audit
  trail written to `receipts.jsonl`. Executed payments print their
  testnet transaction hash and a stellar.expert explorer link.
- If Friendbot is slow, the demo retries automatically; a full run
  takes roughly 30–90 seconds depending on testnet latency.
