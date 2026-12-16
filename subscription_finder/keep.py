"""Which subscriptions the user said are fine to keep, kept in Agent Memory so they say it once.

    AGENT_MEMORY_ADDRESS=agent1q...   the Agent Memory agent on Fetch.ai (github.com/tony-workbench/agent-memory)

One key per merchant, "keep:<merchant>", in this agent's own space for that user.
Without AGENT_MEMORY_ADDRESS the agent keeps the list in this process only (LocalKeeper),
which is what the tests use.
"""
from __future__ import annotations

import os

from .core import keep_key
from .memory_protocol import Forget, MemoryReply, Recall, Remember


class LocalKeeper:
    def __init__(self):
        self.data: dict[tuple[str, str], str] = {}

    async def kept(self, ctx, user, names):
        return {keep_key(n).split(":", 1)[1] for n in names if (user, keep_key(n)) in self.data}

    async def keep(self, ctx, user, name):
        self.data[(user, keep_key(name))] = name

    async def unkeep(self, ctx, user, name):
        self.data.pop((user, keep_key(name)), None)


class AgentMemoryKeeper:
    """Talks to Agent Memory with its typed messages (Remember, Recall, Forget)."""

    def __init__(self, address: str):
        self.address = address

    async def _ask(self, ctx, msg, request_timeout_s: int = 30):
        reply, status = await ctx.send_and_receive(self.address, msg, response_type=MemoryReply, timeout=request_timeout_s)
        if not isinstance(reply, MemoryReply) or not reply.ok:
            raise RuntimeError(f"Agent Memory did not answer ({getattr(reply, 'error', status)})")
        return reply.data

    async def kept(self, ctx, user, names):
        if not names:
            return set()
        keys = sorted({keep_key(n) for n in names})
        data = await self._ask(ctx, Recall(user=user, keys=keys))
        return {i["key"].split(":", 1)[1] for i in data.get("items", [])}

    async def keep(self, ctx, user, name):
        await self._ask(ctx, Remember(user=user, key=keep_key(name), value={"text": name}, source="user_edit"))

    async def unkeep(self, ctx, user, name):
        await self._ask(ctx, Forget(user=user, key=keep_key(name)))


def keeper():
    a = os.environ.get("AGENT_MEMORY_ADDRESS", "")
    return AgentMemoryKeeper(a) if a else LocalKeeper()
