#!/usr/bin/env python3
"""PayGuard Minion — an OpenMinion agent that pays on Stellar testnet
inside hard policy guardrails.

The model can *ask* for a payment. It cannot move money by itself:
deterministic policy code checks the allowlist and limits first, a
human approves the write tool, and every attempt (allowed or blocked)
lands in an append-only audit log.

Testnet only. The sender secret is read from the environment
(PAYGUARD_SENDER_SECRET) or a local .env.testnet file and is never
printed, logged, or sent to the model.
"""
import argparse
import datetime
import json
import os
import sys

from openminion import Agent, ProviderError, TurnTimeoutError, tool
from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

HORIZON = "https://horizon-testnet.stellar.org"
AUDIT_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "audit-log.jsonl")

# Policy: the cage the agent lives in.
POLICY = {
    "network": "testnet",
    "per_payment_limit_xlm": 5.0,
    "daily_limit_xlm": 10.0,
    "approval_above_xlm": 2.0,
    # Filled from PAYGUARD_ALLOWLIST (comma-separated G... addresses).
    "allowlist": [a.strip() for a in
                  os.environ.get("PAYGUARD_ALLOWLIST", "").split(",")
                  if a.strip()],
}


def _sender_keypair() -> Keypair:
    secret = os.environ.get("PAYGUARD_SENDER_SECRET", "")
    if not secret:
        for candidate in (".env.testnet",
                          os.path.join(os.path.dirname(
                              os.path.abspath(__file__)), ".env.testnet")):
            if os.path.exists(candidate):
                for line in open(candidate):
                    if line.startswith("SENDER_SECRET="):
                        secret = line.strip().split("=", 1)[1]
    if not secret:
        raise RuntimeError(
            "Set PAYGUARD_SENDER_SECRET (testnet) or provide .env.testnet")
    return Keypair.from_secret(secret)


def _audit(event: dict) -> None:
    event = {"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
             **event}
    with open(AUDIT_LOG, "a") as fh:
        fh.write(json.dumps(event) + "\n")


def _spent_today() -> float:
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    total = 0.0
    if os.path.exists(AUDIT_LOG):
        for line in open(AUDIT_LOG):
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if e.get("result") == "paid" and e.get("ts", "")[:10] == today:
                total += float(e.get("amount_xlm", 0))
    return total


def policy_check(destination: str, amount_xlm: float) -> dict:
    """Deterministic guardrails. No model opinion involved."""
    reasons = []
    if not destination.startswith("G") or len(destination) != 56:
        reasons.append("destination is not a valid Stellar address")
    if POLICY["allowlist"] and destination not in POLICY["allowlist"]:
        reasons.append("destination is not on the allowlist")
    if amount_xlm <= 0:
        reasons.append("amount must be positive")
    if amount_xlm > POLICY["per_payment_limit_xlm"]:
        reasons.append(
            f"amount {amount_xlm} XLM exceeds per-payment limit "
            f"{POLICY['per_payment_limit_xlm']} XLM")
    spent = _spent_today()
    if spent + amount_xlm > POLICY["daily_limit_xlm"]:
        reasons.append(
            f"daily limit {POLICY['daily_limit_xlm']} XLM would be "
            f"exceeded (already spent {spent} XLM today)")
    return {"allowed": not reasons, "reasons": reasons,
            "spent_today_xlm": spent,
            "needs_human_approval": amount_xlm > POLICY["approval_above_xlm"]}


@tool(min_scope="READ_ONLY", idempotent=True)
def check_policy(destination: str, amount_xlm: float) -> str:
    """Check whether a payment would pass the guardrails, without paying."""
    verdict = policy_check(destination, amount_xlm)
    if not verdict["allowed"]:
        _audit({"action": "check_policy", "destination": destination,
                "amount_xlm": amount_xlm, "result": "blocked",
                "reasons": verdict["reasons"]})
    return json.dumps(verdict, indent=2)


@tool(min_scope="READ_ONLY", idempotent=True)
def get_balance() -> str:
    """Return the sender account's testnet XLM balance."""
    kp = _sender_keypair()
    account = Server(HORIZON).accounts().account_id(kp.public_key).call()
    balances = {b["asset_type"]: b["balance"] for b in account["balances"]}
    return json.dumps({"account": kp.public_key, "balances": balances})


@tool(min_scope="WRITE_SAFE", idempotent=False)
def pay(destination: str, amount_xlm: float, memo: str = "") -> str:
    """Pay XLM on Stellar testnet if policy allows. Human-approved tool."""
    verdict = policy_check(destination, amount_xlm)
    if not verdict["allowed"]:
        _audit({"action": "pay", "destination": destination,
                "amount_xlm": amount_xlm, "result": "blocked",
                "reasons": verdict["reasons"]})
        return json.dumps({"result": "blocked", "reasons": verdict["reasons"]})
    kp = _sender_keypair()
    server = Server(HORIZON)
    source = server.load_account(kp.public_key)
    tx = (TransactionBuilder(source, Network.TESTNET_NETWORK_PASSPHRASE,
                             base_fee=100)
          .append_payment_op(destination, Asset.native(), str(amount_xlm))
          .set_timeout(60))
    if memo:
        tx.add_text_memo(memo[:28])
    tx = tx.build()
    tx.sign(kp)
    response = server.submit_transaction(tx)
    _audit({"action": "pay", "destination": destination,
            "amount_xlm": amount_xlm, "result": "paid",
            "tx_hash": response["hash"], "ledger": response["ledger"]})
    return json.dumps({"result": "paid", "tx_hash": response["hash"],
                       "ledger": response["ledger"],
                       "explorer": "https://stellar.expert/explorer/testnet/tx/"
                                   + response["hash"]})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", nargs="?",
                        default="Pay 1 XLM to the allowlisted receiver "
                                "with memo payguard-demo")
    parser.add_argument("--auto-approve", choices=["yes", "no"], default=None)
    args = parser.parse_args()

    def approval(*request) -> bool:
        print(f"\n[approval] {request[0]} {request[1] if len(request) > 1 else ''}")
        if args.auto_approve:
            print(f"[approval] auto: {args.auto_approve}")
            return args.auto_approve == "yes"
        return input("Allow this payment? [yes/no] ").strip().lower() in (
            "yes", "y")

    try:
        with Agent(
            instructions=(
                "You are PayGuard Minion. You help the operator pay on "
                "Stellar testnet inside hard guardrails. Always call "
                "check_policy before pay. If policy blocks a payment, "
                "report the exact reasons and do not retry with a "
                "different destination or amount unless the operator "
                "asks. Never invent transaction hashes; only report "
                "what the pay tool returns. The allowlisted receiver "
                f"is: {POLICY['allowlist'] or 'not configured'}."
            ),
            tools=[check_policy, get_balance, pay],
            forced_tools=["check_policy"],
            session_id="payguard-demo",
        ) as agent:
            result = agent.run(args.request, timeout_seconds=300,
                               approval_callback=approval)
        print(result.text)
        return 0
    except (ProviderError, TurnTimeoutError) as exc:
        print(f"provider failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
