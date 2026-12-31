"""unseenet#863: announced nodes and coverage in the terminal client - the nodes that
announced themselves, in their own words, checked before one can be added; a node's own
word in its details; a group's coverage in its info; and which node you use now, said
when the core moved you."""

import pytest

pytest.importorskip("textual")

from textual.widgets import DataTable, Static  # noqa: E402

from unseenet.client import events as ev  # noqa: E402
from unseenet.client.session import Session  # noqa: E402
from unseenet.core.vault import Vault  # noqa: E402
from unseenet_tui.app import UnseenetApp  # noqa: E402
from unseenet_tui.dialogs.nodes import AnnouncedDialog, NodesDialog  # noqa: E402
from unseenet_tui.helpers import node_details  # noqa: E402

from tuihelp import app_ready, press, stack, wait_for  # noqa: E402

KDF = {"ops": 1, "mem": 8192 * 1024}
KVISTEN = "kvistenkvistenkvistenkvistenkvistenkvistenkvistenkviste.onion"


async def _app(tmp_path, monkeypatch):
    path = tmp_path / "me.vault"
    s = Session(Vault.open(path, "pw", **KDF))
    s.new_identity("andreas", "Andreas")
    s.add_node("127.0.0.1:9")
    s.data["announced"] = {"ed25519:kvisten": {
        "address": KVISTEN, "addresses": [KVISTEN], "name": "kvisten", "date": "2026-12-30T10:00:00Z",
        "carries": {"groups": ["alt.*"]}, "operator": "", "contact": "", "checked": None}}
    s.save()
    s.vault.close()
    monkeypatch.setenv("UNSEENET_PASSPHRASE", "pw")
    monkeypatch.setenv("UNSEENET_INSECURE_FAST_KDF", "1")
    return UnseenetApp(path)


def test_a_nodes_own_word_in_its_details():
    text = node_details("x.onion", {"name": "kvisten", "carried": {"groups": ["alt.*"], "files": True},
                                    "policy": {}}, None, 0)
    assert "Carries:  alt.*; pictures and files too." in text


async def test_an_announced_node_is_checked_before_it_is_added(tmp_path, monkeypatch):
    app = await _app(tmp_path, monkeypatch)
    async with app.run_test(size=(140, 45)) as pilot:
        assert await app_ready(pilot, app), stack(app)
        s = app.session

        async def check(key):
            s.data["announced"][key]["checked"] = True
            return True
        monkeypatch.setattr(s, "check_announced", check)
        await pilot.press("o")
        assert await wait_for(pilot, lambda: isinstance(app.screen, NodesDialog), 400), stack(app)
        await press(pilot, app, "#announced")
        assert await wait_for(pilot, lambda: isinstance(app.screen, AnnouncedDialog)), stack(app)
        assert app.screen.query_one("#announced-table", DataTable).row_count == 1
        details = str(app.screen.query_one("#announced-details", Static).render())
        assert "alt.*; no pictures or files." in details and "Not checked yet" in details
        await press(pilot, app, "#add")                              # not checked: refused
        assert isinstance(app.screen, AnnouncedDialog) and KVISTEN not in s.nodes
        await press(pilot, app, "#check")
        assert await wait_for(pilot, lambda: isinstance(app.screen, AnnouncedDialog)
                              and "checked" in str(app.screen.query_one("#announced-table", DataTable)
                                                   .get_row_at(0)[2])), stack(app)
        await press(pilot, app, "#add")
        assert await wait_for(pilot, lambda: KVISTEN in s.nodes), stack(app)


async def test_coverage_and_a_new_default_said(tmp_path, monkeypatch):
    app = await _app(tmp_path, monkeypatch)
    async with app.run_test(size=(140, 45)) as pilot:
        assert await app_ready(pilot, app), stack(app)
        s = app.session
        assert s.carrying_nodes("alt.test@abcdefghijklmnop")["text"] == \
            "Carried by 1 announced node, none checked yet."
        from unseenet_tui.dialogs.groups import GroupInfoDialog
        app.push_screen(GroupInfoDialog("alt.test@abcdefghijklmnop", {"type": "open"}, "someone", False, False))
        assert await wait_for(pilot, lambda: isinstance(app.screen, GroupInfoDialog) and any(
            "Carried by 1 announced node, none checked yet." in str(w.render())
            for w in app.screen.query(Static))), stack(app)
        app.pop_screen()
        app._on_event(ev.DefaultNodeChanged("b.onion", "127.0.0.1:9", "fallback",
                                            "127.0.0.1:9 does not answer - you now use unseenet-node3"))
        assert await wait_for(pilot, lambda: any("you now use unseenet-node3" in str(n.message)
                                                 for n in app._notifications))
