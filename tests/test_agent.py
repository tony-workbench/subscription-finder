import base64
from datetime import datetime, timezone
from uuid import uuid4

from uagents_core.contrib.protocols.chat import ChatMessage, Resource, ResourceContent, TextContent

from subscription_finder.agent import build, statement_in

CSV = "Date,Description,Amount\n01/05/2025,NETFLIX.COM,15.49\n02/05/2025,NETFLIX.COM,15.49\n03/05/2025,NETFLIX.COM,15.49\n"


def msg(*content):
    return ChatMessage(timestamp=datetime.now(timezone.utc), msg_id=uuid4(), content=list(content))


def test_attachment_as_data_uri():
    uri = "data:text/csv;base64," + base64.b64encode(CSV.encode()).decode()
    m = msg(TextContent(text="here"), ResourceContent(resource_id=uuid4(), resource=Resource(uri=uri, metadata={})))
    assert statement_in(m, None) == CSV.encode()


def test_pasted_csv_and_plain_words():
    assert statement_in(msg(TextContent(text=CSV)), None) == CSV.strip()
    assert statement_in(msg(TextContent(text="Spotify is fine")), None) is None


def test_agent_builds_with_chat_and_payment(tmp_path):
    import asyncio

    from subscription_finder.billing import Ledger
    asyncio.set_event_loop(asyncio.new_event_loop())   # earlier tests close theirs; uagents needs one
    a = build(local=True, port=8199, seed="test seed for subscription finder only", ledger=Ledger(str(tmp_path / "l.db")))
    assert a.address.startswith("agent1")
    assert len(a.protocols) >= 2   # chat and payment


def test_pasted_lines_that_are_not_a_statement_never_reach_the_model():
    import pytest

    from subscription_finder.statement import StatementError
    with pytest.raises(StatementError):
        statement_in(msg(TextContent(text="2025-01-05\tNETFLIX\t15.49\n" * 5)), None)


def test_big_or_broken_attachment_refused_before_decoding():
    import pytest

    from subscription_finder.statement import StatementError
    big = "data:text/csv;base64," + "A" * 7_000_000
    for uri in (big, "data:text/csv;base64,not base64!"):
        m = msg(ResourceContent(resource_id=uuid4(), resource=Resource(uri=uri, metadata={})))
        with pytest.raises(StatementError):
            statement_in(m, None)
