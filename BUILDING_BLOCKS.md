# Building Blocks Tested — PayGuard Minion

Cortensor Hackathon #5. SDK `openminion==0.1.25`, Python 3.12,
model Gemini 3.1 Flash-Lite, Stellar testnet via `stellar-sdk`.

## Used

| Building block | How | Result |
|---|---|---|
| `Agent` + instructions | Payment operator persona with hard rules | Works |
| `@tool(READ_ONLY, idempotent=True)` | `check_policy`, `get_balance` | Works |
| `@tool(WRITE_SAFE)` + `approval_callback` | `pay` gated by human yes/no | Works; money never moves without approval |
| `forced_tools` | Policy check forced before any payment | Works |
| `session_id`, `timeout_seconds` | Stable demo session, bounded runs | Works |
| `ProviderError` / `TurnTimeoutError` | Visible failure + exit codes | Works |

## Findings — with duplicate checks (13 Dec 2026)

We searched the OpenMinion issue tracker before claiming anything.

1. **Gemini thought signatures are dropped (no prior OpenMinion
   issue found).** Gemini 3 function calls carry a `thoughtSignature`
   that must be replayed on the next turn; the OpenAI-compatible path
   strips it, so every second tool turn fails with HTTP 400
   "Function call is missing a thought_signature". GitHub search
   `repo:OpenMinion/openminion thought_signature` returned **0**
   results on 13 Dec 2026. Workaround: a local translation proxy
   that caches and reattaches signatures. Suggestion: preserve
   provider-specific part metadata across turns, or ship a native
   Gemini provider.
2. **Gemini rejects Pydantic tool schemas** (`additionalProperties`,
   `$ref`, `anyOf` in function declarations). We sanitize schemas in
   the proxy. Suggestion: strip keywords Gemini does not accept when
   the provider is Gemini.
3. Already reported upstream before we hit them — listed for
   honesty, not claimed as ours: unvalidated `min_scope` strings
   (#1105, #1124, fix PR #1127), `NO_PROXY` bracketed-IPv6 crash
   (#1068), approval-callback exceptions swallowed (#852).
4. **Approval callback arity is easy to get wrong**: it receives
   `(tool_name, args, approval_id)`; a one-argument callback only
   fails when the first write tool runs — exactly when money is
   about to move. Suggestion: validate the signature at `Agent`
   construction.
5. **Typed `output_type` is fragile with small models**: a completed
   run can still raise `AgentOutputValidationError` when the reply
   is not bare JSON. We use a plain verdict line instead.

## What we learned

- For money-moving agents, the model proposes and **code disposes**:
  policy checks must be deterministic tools the model cannot argue
  with, and the write tool must sit behind human approval.
- Audit blocked attempts, not just successes — the refusals are the
  product.
- Force the safety check as the first tool call; do not rely on the
  model remembering to check.
- Duplicate-check your bug reports before filing; the tracker moves
  fast during a hackathon.

## Update 13 Dec 2026 — quote + invoice modules

- Added `quote_remittance` (READ_ONLY): Horizon
  `strict_receive_paths` via stellar-sdk. Live testnet result:
  1 USDC = 0.420986 XLM source amount; receiver trustline absence
  detected and warned. No-path case returns an honest `no_path`
  instead of a rate.
- Added `verify_invoice` (READ_ONLY) + `pay_invoice` (WRITE_SAFE):
  deterministic parsing/verification, missing fields block, payment
  reuses `pay` guardrails. Live: INV-2026-001 paid 1 XLM, tx
  85e5268237417a957595ab44f14e5efc2b5c503ce5c7e78ea6b91375a25cc82b,
  ledger 6225986.
- Finding: adding READ_ONLY tools alongside a forced first tool
  needed explicit instruction ordering (quote/verify before pay);
  the model otherwise reaches for `pay` directly.
