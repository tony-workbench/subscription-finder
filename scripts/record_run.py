"""Play one real run over Fetch.ai and save every message to data/run.json.

Starts Agent Memory (from its own checkout) and Subscription Finder as local Fetch.ai
agents, then a person's agent sends two statements and one sentence in between. The
model names the merchants for real (ASI:One, or Gemini via FAL with SUBSCRIPTION_FINDER_PROVIDER=fal); seeds are made up
for this run unless SUBSCRIPTION_FINDER_SEED / AGENT_MEMORY_SEED are set.

    ~/.local/run_ipv4.sh python scripts/record_run.py
"""
import asyncio
import base64
import json
from pathlib import Path
import os
import re
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from uuid import uuid4

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from uagents import Agent, Context, Protocol  # noqa: E402
from uagents.crypto import Identity  # noqa: E402
from uagents_core.contrib.protocols.chat import (  # noqa: E402
    ChatAcknowledgement, ChatMessage, Resource, ResourceContent, TextContent, chat_protocol_spec)

from subscription_finder.names import FAL_MODEL, MODEL  # noqa: E402

MEMORY_REPO = os.environ.get("AGENT_MEMORY_REPO", os.path.expanduser("~/conductor/repos/agent-memory"))
OUT = os.environ.get("RUN_OUT", os.path.join(ROOT, "data", "run.json"))
TMP = tempfile.mkdtemp(prefix="sf-run-")
MEM_DB = os.path.join(TMP, "memory.db")
FINDER_SEED = os.environ.get("SUBSCRIPTION_FINDER_SEED") or secrets.token_hex(16)
MEMORY_SEED = os.environ.get("AGENT_MEMORY_SEED") or secrets.token_hex(16)
MEMORY = Identity.from_seed(MEMORY_SEED, 0).address
FINDER = Identity.from_seed(FINDER_SEED, 0).address

SCRIPT = [  # (step, file or None, words); a file opens a new chat
    ("first", "samples/card_2024.csv", "Here is my card statement. What am I paying for every month?"),
    ("fine", None, "Spotify and the New York Times are fine, I use them every day."),
    ("next", "samples/card_2025.pdf", "Here's this year's statement."),
]
ITEM = re.compile(r"^\d+\. \*\*(.+?)\*\*: \$([\d,.]+) a (week|month|year) = \$([\d,.]+)/month, \$([\d,.]+)/year\."
                  r"(?: Price went up from \$([\d,.]+).*?\.| Started at \$([\d,.]+).*?\.)? Statement lines: ([\d, ]+)\.$")


def parse(reply):
    """The finder answers in a fixed shape; read its findings back out for the web page."""
    out = []
    for line in reply.splitlines():
        m = ITEM.match(line.strip())
        if m:
            num = lambda s: float(s.replace(",", "")) if s else None  # noqa: E731
            out.append({"merchant": m[1], "price": num(m[2]),
                        "cadence": {"week": "weekly", "month": "monthly", "year": "yearly"}[m[3]],
                        "monthly": num(m[4]), "yearly": num(m[5]),
                        "change": "price_increase" if m[6] else "trial_to_paid" if m[7] else "none",
                        "old_price": num(m[6] or m[7]), "lines": [int(x) for x in m[8].split(",")]})
    kept = re.search(r"You said these are fine, so they are not counted: (.+)\.$", reply, re.M)
    fine = re.findall(r"(?:^|, )(.+?) \(\$([\d,.]+)/month\)", kept[1]) if kept else []
    return out, [{"merchant": m, "monthly": float(v.replace(",", ""))} for m, v in fine]


def memory_rows(since):
    con = sqlite3.connect(f"file:{MEM_DB}?mode=ro", uri=True)
    w = con.execute("SELECT seq, key, value FROM versions WHERE seq > ? AND deleted = 0 ORDER BY seq", (since,)).fetchall()
    r = con.execute("SELECT seq, keys, returned FROM requests WHERE seq > ? ORDER BY seq", (since,)).fetchall()
    con.close()
    notes = [f"saved {k} = {json.loads(v).get('text')}" for _, k, v in w]
    notes += [f"recalled {len(json.loads(keys))} keys, {len(json.loads(ret))} found: "
              f"{', '.join(i['value']['text'] for i in json.loads(ret)) or 'none'}" for _, keys, ret in r]
    return notes, max([x[0] for x in w + r] + [since])


def start(cmd, cwd, env):
    return subprocess.Popen(cmd, cwd=cwd, env={**os.environ, **env}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


procs = [
    start([os.path.join(MEMORY_REPO, ".venv", "bin", "python"), "-m", "agent_memory", "serve", "--local"], MEMORY_REPO,
          {"AGENT_MEMORY_SEED": MEMORY_SEED, "AGENT_MEMORY_PORT": "8121", "AGENT_MEMORY_DB": MEM_DB}),
    start([sys.executable, "-m", "subscription_finder", "serve", "--local"], ROOT,
          {"SUBSCRIPTION_FINDER_SEED": FINDER_SEED, "SUBSCRIPTION_FINDER_PORT": "8122", "AGENT_MEMORY_ADDRESS": MEMORY,
           "SUBSCRIPTION_FINDER_DB": os.path.join(TMP, "finder.db")}),
]
user = Agent(name="person", seed=secrets.token_hex(16), port=8123, endpoint=["http://127.0.0.1:8123/submit"])
inbox: asyncio.Queue = asyncio.Queue()
chat = Protocol(spec=chat_protocol_spec)


@chat.on_message(ChatMessage)
async def got(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(sender, ChatAcknowledgement(timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id))
    await inbox.put((sender, msg.text()))


@chat.on_message(ChatAcknowledgement)
async def ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


user.include(chat)


@user.on_event("startup")
async def play(ctx: Context):
    exit_code = 1
    try:
        await asyncio.sleep(12)   # both agents register their endpoints
        model = FAL_MODEL if os.environ.get("SUBSCRIPTION_FINDER_PROVIDER") == "fal" else MODEL
        run = {"model": model, "agents": {FINDER: "Subscription Finder", MEMORY: "Agent Memory"}, "steps": []}
        seq = 0
        for sid, path, words in SCRIPT:
            content = [TextContent(text=words)]
            if path:
                ctx._session = uuid4()
                data = await asyncio.to_thread(Path(ROOT, path).read_bytes)
                mime = "application/pdf" if path.endswith(".pdf") else "text/csv"
                uri = f"data:{mime};base64,{base64.b64encode(data).decode()}"
                content.append(ResourceContent(resource_id=uuid4(), resource=Resource(
                    uri=uri, metadata={"mime_type": mime, "role": "attachment"})))
            t0 = time.time()
            await ctx.send(FINDER, ChatMessage(timestamp=datetime.now(timezone.utc), msg_id=uuid4(), content=content))
            while True:
                sender, reply = await asyncio.wait_for(inbox.get(), timeout=900)
                if sender == FINDER:
                    break
            findings, kept = parse(reply)
            notes, seq = memory_rows(seq)
            run["steps"].append({"id": sid, "file": os.path.basename(path) if path else None, "user_says": words,
                                 "reply": reply, "findings": findings, "kept": [k["merchant"] for k in kept],
                                 "kept_cost": kept, "memory": notes,
                                 "seconds": round(time.time() - t0, 1)})
            ctx.logger.info(f"{sid}: {len(findings)} findings, kept {[k['merchant'] for k in kept]}")
        await asyncio.to_thread(Path(OUT).write_text, json.dumps(run, indent=1, ensure_ascii=False), encoding="utf-8")
        ctx.logger.info(f"saved {OUT}")
        exit_code = 0
    except (Exception, asyncio.CancelledError) as exc:
        ctx.logger.error(f"Recording failed ({type(exc).__name__})")
    finally:
        for p in procs:
            p.terminate()
        os._exit(exit_code)


if __name__ == "__main__":
    user.run()
