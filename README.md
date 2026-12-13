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

## Features

- **Guarded payments** — `check_policy` + human-approved `pay`, as above.
- **Remittance quote** (`quote_remittance`, read-only) — asks Horizon
  strict-receive path finding for the cheapest route to deliver an
  amount (XLM or testnet USDC), compares it with a direct payment,
  and explains the route and cost in plain English. If no path
  exists, it says so — rates are never invented. It also warns when
  the destination has no trustline for the destination asset.
- **Invoice verification** (`verify_invoice` + `pay_invoice`) — parses
  a JSON or simple `key: value` text invoice, then verifies
  deterministically: required fields present (missing = blocked,
  never guessed), payee on the allowlist, amount within policy
  limits, valid address, due date not past, XLM only. `pay_invoice`
  pays through the same guardrails only when the verdict is `ready`.

```bash
python app.py "Quote delivering 1 USDC to the allowlisted receiver, paying in XLM"
python app.py "Verify this invoice and pay it if ready: {\"invoice_id\":\"INV-1\",\"payee\":\"G...\",\"amount\":1.0,\"asset\":\"XLM\",\"due_date\":\"2026-12-20\"}"
```

## Proof (Stellar testnet, 13 Dec 2026)

- ✅ 1 XLM to the allowlisted receiver:
  [`9da1d072…09dc3`](https://stellar.expert/explorer/testnet/tx/9da1d072b00c2b36aea4ae5ddaea792330d43d0098c06956ce0e725c51309dc3),
  ledger 6224291
- ⛔ 50 XLM: blocked — exceeds per-payment and daily limits
- ⛔ 1 XLM to a non-allowlist address: blocked — not on the allowlist
- 💱 Quote: delivering 1 USDC costs 0.420986 XLM via Horizon path
  finding (13 Dec 2026), with a warning that the receiver has no
  USDC trustline yet
- 🧾 Invoice INV-2026-001 verified `ready` and paid 1 XLM:
  [`85e52682…cc82b`](https://stellar.expert/explorer/testnet/tx/85e5268237417a957595ab44f14e5efc2b5c503ce5c7e78ea6b91375a25cc82b),
  ledger 6225986; a non-allowlist 50 XLM invoice was blocked with
  exact reasons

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

Demo video (2:01): [payguard-demo-animated.mp4](payguard-demo-animated.mp4)
— a payment that succeeds on testnet, then two payments the
guardrails refuse (over-limit and non-allowlist).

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
