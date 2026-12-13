# PayGuard Minion

**An OpenMinion agent that pays on Stellar — inside a cage.**

Built for **Cortensor Hackathon #5** (OpenMinion Builder Challenge).
As of 13 Dec 2026, no other Cortensor entry connects OpenMinion to a
payment network (GitHub search: `openminion stellar` = 0 repos).

The model can *ask* for a payment. It cannot move money by itself:

1. **Deterministic policy code** checks every request first:
   destination allowlist, per-payment limit (5 XLM), daily limit
   (10 XLM), positive amount, valid address.
2. **A human approves** the write tool (`pay`, `WRITE_SAFE` scope)
   through OpenMinion's approval callback.
3. **Every attempt is audited** — paid or blocked — in an append-only
   `audit-log.jsonl`.
4. The agent reports only what the tool returns: a real testnet
   transaction hash, or the exact policy reasons it was blocked.

## Proof (Stellar testnet, 13 Dec 2026)

- ✅ 1 XLM to the allowlisted receiver:
  [`9da1d072…09dc3`](https://stellar.expert/explorer/testnet/tx/9da1d072b00c2b36aea4ae5ddaea792330d43d0098c06956ce0e725c51309dc3),
  ledger 6224291
- ⛔ 50 XLM: blocked — exceeds per-payment and daily limits
- ⛔ 1 XLM to a non-allowlist address: blocked — not on the allowlist

## Install

Requires Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

You need a funded Stellar **testnet** account (Friendbot) and a model
provider. Secrets stay in environment variables, never in source:

```bash
export PAYGUARD_SENDER_SECRET=S...        # testnet only
export PAYGUARD_ALLOWLIST=G...            # comma-separated receivers
openminion setup --provider gemini --model gemini-3.1-flash-lite --no-chat
export GEMINI_API_KEY=...                 # your own key
python app.py "Pay 1 XLM to the allowlisted receiver with memo demo"
python app.py "Pay 50 XLM to the allowlisted receiver"   # watch it refuse
```

Any OpenMinion-supported provider works. `--auto-approve yes|no`
answers the approval prompt for CI or a recorded demo.

## Demo

Demo video: _link added at submission time (1–5 minutes: a payment
that succeeds on testnet, then two payments the guardrails refuse)._

## Tests

```bash
python -m pytest tests/ -q
```

Policy checks are deterministic, so tests run without a model or
network.

## Building blocks tested

See [BUILDING_BLOCKS.md](BUILDING_BLOCKS.md) — including a Gemini
thought-signature gap with zero prior issues in the OpenMinion repo
(checked 13 Dec 2026), and honest notes on which rough edges were
already reported upstream before we hit them.

## Safety

Testnet only. The sender secret is read from the environment, never
printed, logged, or sent to the model. Do not point this at mainnet
funds without a real key-management design.

## License

MIT — see [LICENSE](LICENSE).
