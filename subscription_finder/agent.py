"""The Fetch.ai chat agent.

    python -m subscription_finder serve            # Agentverse mailbox (reachable from ASI:One)
    python -m subscription_finder serve --local    # local endpoint on SUBSCRIPTION_FINDER_PORT

A person attaches a statement (CSV or PDF) or pastes a CSV. The agent reads it in
memory, sends only redacted description strings to the model, and answers with the
repeating charges and the lines behind each. "Spotify is fine" is remembered in
Agent Memory, so it is not flagged again. Statements are never written to disk or logs.
"""
from __future__ import annotations

import asyncio
import base64
import binascii
import os
from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, EndSessionContent, ResourceContent, TextContent, chat_protocol_spec)
from uagents_core.contrib.protocols.payment import (
    CancelPayment, CommitPayment, CompletePayment, Funds, RejectPayment, RequestPayment, payment_protocol_spec)

from . import billing, core
from .keep import keeper as make_keeper
from .statement import StatementError, read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "docs", "LISTING.md")
MAX_BYTES = 5_000_000


def fetch_resource(item: ResourceContent, identity) -> bytes:
    """The attached file's bytes: a data: URI (local runs) or Agentverse storage (ASI:One uploads)."""
    res = item.resource[0] if isinstance(item.resource, list) else item.resource
    uri = res.uri or ""
    if uri.startswith("data:"):
        body = uri.split(",", 1)[1] if "," in uri else ""
        if len(body) * 3 // 4 > MAX_BYTES:
            raise StatementError("the file is too big for one statement (5 MB at most)")
        try:
            return base64.b64decode(body, validate=True)
        except (binascii.Error, ValueError):
            raise StatementError("the attached data is not base64") from None
    from uagents_core.storage import ExternalStorage

    storage = ExternalStorage(identity=identity, storage_url=os.environ.get(
        "AGENTVERSE_STORAGE_URL", "https://agentverse.ai/v1/storage"))
    got = storage.download(str(item.resource_id))
    if len(got.get("contents") or "") * 3 // 4 > MAX_BYTES:
        raise StatementError("the file is too big for one statement (5 MB at most)")
    return base64.b64decode(got["contents"])


def statement_in(msg: ChatMessage, identity) -> bytes | str | None:
    for item in msg.content:
        if isinstance(item, ResourceContent):
            return fetch_resource(item, identity)
    text = msg.text().strip()
    if text.count("\n") >= 3:
        read(text)       # several lines that are not a statement get "couldn't read", never go to the model
        return text
    return None


def build(local: bool = False, port: int | None = None, seed: str | None = None, keeper=None,
          ledger: billing.Ledger | None = None, name: str = "subscription-finder") -> Agent:
    seed = seed or os.environ.get("SUBSCRIPTION_FINDER_SEED")
    if not seed:
        raise RuntimeError("Set SUBSCRIPTION_FINDER_SEED (kept in ~/.hermes/.env)")
    port = port or int(os.environ.get("SUBSCRIPTION_FINDER_PORT", "8111"))
    kw = {"endpoint": [f"http://127.0.0.1:{port}/submit"]} if local else {"mailbox": True}
    agent = Agent(name=name, seed=seed, port=port, publish_agent_details=True,
                  readme_path=README if os.path.exists(README) else None, **kw)
    keeper = keeper or make_keeper()
    ledger = ledger or billing.Ledger(os.environ.get("SUBSCRIPTION_FINDER_DB", "subscription_finder.db"))
    last: dict[str, list[str]] = {}          # user -> merchant names in their last answer (RAM only)
    chat = Protocol(spec=chat_protocol_spec)

    async def say(ctx, to, text):
        await ctx.send(to, ChatMessage(timestamp=datetime.now(timezone.utc), msg_id=uuid4(),
                                       content=[TextContent(text=text), EndSessionContent()]))

    async def ask_to_pay(ctx, sender):
        ref, funds, what = billing.offer(ledger, sender)
        await ctx.send(sender, RequestPayment(accepted_funds=[Funds(**funds)], recipient=str(agent.wallet.address()),
                                              deadline_seconds=600, reference=ref,
                                              description=f"{what}. Put {ref} in the transfer memo."))

    async def on_statement(ctx, user, data):
        if billing.left(ledger, user) <= 0:
            await say(ctx, user, "Your free statements are used up. I sent a payment request for the next pack.")
            await ask_to_pay(ctx, user)
            return
        ledger.count(user)          # counted before the slow read, so two messages at once can't both be free
        try:
            result = await asyncio.to_thread(core.analyze, data)
        except BaseException:
            ledger.count(user, -1)
            raise
        found = result["findings"]
        try:
            kept = await keeper.kept(ctx, user, [f.merchant for f in found])
        except Exception as e:   # memory unreachable: answer anyway, counting everything
            ctx.logger.warning(f"memory unavailable: {type(e).__name__}")
            kept = set()
        last[user] = [f.merchant for f in found]
        await say(ctx, user, core.reply(result, kept))

    async def on_words(ctx, user, text):
        names = last.get(user)
        if not names or len(text) > core.MAX_WORDS:
            await say(ctx, user, core.HELP)
            return
        said = await asyncio.to_thread(core.read_keep, text, names)
        for n in said["keep"]:
            await keeper.keep(ctx, user, n)
        for n in said["flag_again"]:
            await keeper.unkeep(ctx, user, n)
        parts = []
        if said["keep"]:
            parts.append(f"Got it: {', '.join(said['keep'])} {'is' if len(said['keep']) == 1 else 'are'} fine. "
                         "I won't flag them in your next statements.")
        if said["flag_again"]:
            parts.append(f"I'll flag {', '.join(said['flag_again'])} again.")
        await say(ctx, user, " ".join(parts) or core.HELP)

    @chat.on_message(ChatMessage)
    async def on_chat(ctx: Context, user: str, msg: ChatMessage):
        await ctx.send(user, ChatAcknowledgement(timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id))
        try:
            data = await asyncio.to_thread(statement_in, msg, agent._identity)
            if data is not None and len(data) > MAX_BYTES:
                await say(ctx, user, "That file is too big for one statement (5 MB at most).")
            elif data is not None:
                await on_statement(ctx, user, data)
            elif msg.text().strip():
                await on_words(ctx, user, msg.text().strip())
        except StatementError as e:
            await say(ctx, user, f"I couldn't read that as a statement: {e}. {core.HELP}")
        except Exception as e:  # never leave the user waiting; never log what the statement said
            ctx.logger.error(f"chat failed: {type(e).__name__}")
            await say(ctx, user, f"Something went wrong for a moment ({type(e).__name__}). Please try again.")

    @chat.on_message(ChatAcknowledgement)
    async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
        pass

    agent.include(chat, publish_manifest=True)

    pay = Protocol(spec=payment_protocol_spec, role="seller")

    @pay.on_message(CommitPayment)
    async def on_commit(ctx: Context, sender: str, m: CommitPayment):
        ok, why = await asyncio.to_thread(billing.accept, ledger, sender, m.reference or "", m.transaction_id,
                                          m.funds.dict(), str(agent.wallet.address()))
        ctx.logger.info(f"payment from {sender[:16]}: {why}")
        await ctx.send(sender, CompletePayment(transaction_id=m.transaction_id) if ok else
                       CancelPayment(transaction_id=m.transaction_id, reason=why))

    @pay.on_message(RejectPayment)
    async def on_reject(ctx: Context, sender: str, m: RejectPayment):
        ctx.logger.info(f"payment declined by {sender[:16]}")

    agent.include(pay, publish_manifest=True)
    return agent
