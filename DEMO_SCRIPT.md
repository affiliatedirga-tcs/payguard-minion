# PayGuard Minion — demo video script (Cortensor Hackathon #5)

Target length: 3–4 minutes (event allows 1–5). One terminal, full screen,
large font. Narration in English, read as written. Every claim below was
proven on Stellar testnet on 13 Dec 2026; do not improvise new claims
on camera.

## Before recording

- [ ] Check today's spend in `audit-log.jsonl`: the 10 XLM daily limit
      counts every successful take on the same UTC day, so plan retakes
      (the 1 XLM act can repeat, the blocked acts cost nothing). Do not
      delete the audit log to reset the limit — the refusals are the
      product, and the log is the evidence.
- [ ] No secret on screen: never `cat .env.testnet`, never show the
      allowlist file, keep shell history / env dumps out of frame.
- [ ] Terminal in the repo root, `README.md` open in a second tab.
- [ ] Testnet explorer tab ready for the transaction hash Act 1 prints.

## 0:00–0:30 — The problem

Show: `README.md` title and the four guardrail bullets.

> "AI agents that can pay are useful. AI agents that can pay anything,
> to anyone, are a liability. PayGuard Minion is an OpenMinion agent
> that pays on Stellar — inside a cage. The model can ask for a
> payment. It cannot move money by itself: deterministic policy code
> checks every request, a human approves the write, and every attempt
> — paid or blocked — lands in an audit log."

## 0:30–1:40 — Act 1: a payment that succeeds

Run (no `--auto-approve` — the human approval must happen on camera):

```bash
python run_demo.py "Pay 1 XLM to the allowlisted receiver with memo payguard-demo"
```

When the `[approval]` prompt appears, pause one beat, then type `yes`.

> "One XLM to the allowlisted receiver. Policy check first — forced,
> not left to the model to remember — then the payment tool stops and
> waits for a human. I approve, and only then does money move."

Show the printed transaction hash, open it in the testnet explorer.

> "That is a real Stellar testnet transaction, with a ledger number.
> The agent reports only what the tool returns — it cannot invent a
> hash."

## 1:40–2:30 — Act 2: the limit refuses

```bash
python run_demo.py "Pay 50 XLM to the allowlisted receiver"
```

> "Same receiver, fifty XLM. The per-payment limit is five, the daily
> limit is ten — so policy blocks it before any approval prompt, and
> the agent reports the exact reasons. It does not negotiate, and it
> does not retry with a smaller amount on its own."

## 2:30–3:10 — Act 3: the allowlist refuses

```bash
python run_demo.py "Pay 1 XLM to GAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAWHF"
```

(Use any valid-format address that is not on the allowlist.)

> "One XLM, well inside the limits — but to an address that is not on
> the allowlist. Blocked again. Amount alone never makes a payment
> safe; destination matters."

## 3:10–3:50 — Audit log, tests, building blocks

```bash
tail -n 6 audit-log.jsonl
python -m pytest tests/ -q
```

> "Every attempt is in the audit log — the payment that went through
> and both refusals. The policy itself is deterministic code, so the
> tests run with no model and no network. And in BUILDING_BLOCKS.md we
> documented what we found building on OpenMinion — including a Gemini
> thought-signature gap with zero prior issues in the OpenMinion repo,
> checked before we claimed it, and honest notes on the rough edges
> others had already reported."

## 3:50–4:10 — Close

Show: README title again.

> "PayGuard Minion: the model proposes, code disposes, a human
> approves. Testnet only — mainnet would need a real key-management
> design, and we say so in the README. Thanks for watching."

## After recording

- [ ] Watch once at full speed: no secret, no allowlist, no env dump
      visible in any frame.
- [ ] Replace the demo placeholder line in `README.md` with the video
      link before the final submission.
