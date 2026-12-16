import asyncio

from subscription_finder import core
from subscription_finder.find import Finding
from subscription_finder.keep import LocalKeeper
from tests.fake_model import TABLE, FakeModel


def f(name, monthly):
    return Finding(name, "monthly", monthly, monthly, round(monthly * 12, 2), [2, 3, 4], [])


def test_tell_once_then_not_counted():
    k = LocalKeeper()
    model = FakeModel(TABLE, keep={"keep": ["Spotify"], "flag_again": []})
    said = core.read_keep("spotify is fine, I use it", ["Netflix", "Spotify"], client=model)

    async def go():
        for n in said["keep"]:
            await k.keep(None, "u1", n)
        return await k.kept(None, "u1", ["Netflix", "Spotify"])
    kept = asyncio.run(go())
    text = core.reply({"charges": 40, "findings": [f("Netflix", 15.49), f("Spotify", 11.99)]}, kept)
    assert "1 repeating charges to check: $15.49 a month" in text
    assert "not counted: Spotify ($11.99/month)" in text


def test_flag_again():
    k = LocalKeeper()

    async def go():
        await k.keep(None, "u1", "Netflix")
        await k.unkeep(None, "u1", "Netflix")
        return await k.kept(None, "u1", ["Netflix"])
    assert asyncio.run(go()) == set()


def test_reply_lists_lines_for_each():
    text = core.reply({"charges": 10, "findings": [f("Netflix", 15.49)]}, set())
    assert "Statement lines: 2, 3, 4." in text


def test_keep_survives_a_leading_the():
    from subscription_finder.core import keep_key
    assert keep_key("The New York Times") == keep_key("New York Times")
