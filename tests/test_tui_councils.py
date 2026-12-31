"""#122: councils in the terminal client (UN-RFC 0054, 0061, unseenet#928) - Councils in the
group list with the open hearings counted, the list, one council in the core's words, an
objection said to be public before it is posted, a key not ripened enough told why, a
member warned before stepping down, and a draft shown in words before it is signed."""

import json

import pytest

pytest.importorskip("textual")

from textual.widgets import OptionList, Static, TextArea, Tree  # noqa: E402

from unseenet.client.session import Session  # noqa: E402
from unseenet.core.vault import Vault  # noqa: E402
from unseenet_tui.app import UnseenetApp  # noqa: E402
from unseenet_tui.dialogs.base import ConfirmDialog, KeyListDialog  # noqa: E402
from unseenet_tui.dialogs.councils import (CouncilDialog, CouncilsDialog, DraftPathDialog,  # noqa: E402
                                           ObjectionDialog, council_text)
from unseenet_tui.helpers import COUNCILS  # noqa: E402

from tuihelp import app_ready, press, stack, wait_for  # noqa: E402

KDF = {"ops": 1, "mem": 8192 * 1024}
LISTS = "unseenet.lists@727td54rrn4glwoh"
M1, M2, M3 = "ed25519:" + "a" * 52, "ed25519:" + "b" * 52, "ed25519:" + "c" * 52


def hearing(can=True):
    return {"id": "p1", "kind": "manifest", "seq": 3, "change": {}, "urgent": False, "state": "open",
            "reason": "So that no single key holds it.", "objections": 0, "active": 3,
            "closes": "2027-01-14T17:10:00+00:00", "applies": None,
            "text": "The council keeps the gateway directory, where gateways announce themselves.",
            "state_text": "Open until 14 Jan 2027, 17:10 UTC. 0 objections so far; 2 would extend "
                          "the hearing, 4 would stop it.",
            "extend_at": 2, "stop_at": 4, "objectors": [], "you_objected": False, "can_object": can,
            "why_not": "" if can else "Your key is ripened to level 2; objections count from level 3."}


class FakeAPI:
    """The core's council calls as LocalAPI answers them, recording what is posted."""

    def __init__(self, ripe=True, member=False):
        self.posted, self.ripe, self.member = [], ripe, member

    async def councils(self):
        return {"councils": [{"group": LISTS, "name": "unseenet.lists", "project": True, "counts": True,
                              "title": "", "keeps": "Keeps the network's shared lists: the node list.",
                              "members": 3, "full": 3, "you": None, "open_hearings": 1,
                              "disputed": False, "talk": None}]}

    async def council(self, gid):
        members = [{"key": k, "full": True, "joined": "2026-11-02T00:00:00+00:00", "by_founder": False,
                    "you": self.member and i == 1, "name": "you" if self.member and i == 1 else f"member {i + 1}"}
                   for i, k in enumerate((M1, M2, M3))]
        return {"group": LISTS, "name": "unseenet.lists", "title": "", "members": members, "full": 3,
                "disputed": False, "you": "full member" if self.member else None, "talk": None,
                "founding": None, "keeps": "Keeps the network's shared lists: the node list.",
                "summary": ["A council of 3: all full members.",
                            "Until others join, every seat may be run by the founder."]}

    async def council_hearings(self, gid):
        return {"group": gid, "hearings": [hearing(self.ripe)]}

    async def council_log(self, gid):
        return {"group": gid, "entries": [{"subject": "council 4", "kind": "council",
                                           "date": "2026-12-02T20:50:00+00:00",
                                           "text": "The council takes on the sources list.",
                                           "by": [M1, M2, M3], "by_names": ["member 1", "member 2", "member 3"],
                                           "message_ids": []}]}

    async def council_reports(self, gid):
        return {"group": gid, "days": [{"date": "2026-12-30", "members": [],
                                        "text": "30 Dec 2026: all 3 members reached the same 4 entries."}]}

    async def council_claims(self, gid):
        return {"group": gid, "claims": [{"id": "<c@x>", "date": "2026-12-30T10:00:00+00:00", "state": "given",
                                          "text": "The name sonia was given to Sonia, until 30 Dec 2027."}]}

    async def council_candidates(self, gid):
        return {"group": gid, "candidates": [], "members": {}}

    async def council_post(self, body):
        self.posted.append(body)
        if body["action"] == "preview":
            return {"posted": None, "ok": True, "why": "", "council": await self.council(LISTS),
                    "text": "Read it before you sign: your copy counts towards it."}
        return {"posted": "<x@y>", "text": "Done.", "council": None}


async def _app(tmp_path, monkeypatch, api):
    path = tmp_path / "me.vault"
    s = Session(Vault.open(path, "pw", **KDF))
    s.new_identity("andreas", "Andreas")
    s.add_node("127.0.0.1:9")
    s.save()
    s.vault.close()
    monkeypatch.setenv("UNSEENET_PASSPHRASE", "pw")
    monkeypatch.setenv("UNSEENET_INSECURE_FAST_KDF", "1")
    monkeypatch.setattr(UnseenetApp, "council_api", lambda self: api)
    return UnseenetApp(path)


def test_a_council_in_the_cores_words():
    import asyncio
    api = FakeAPI()

    async def data():
        return {"council": await api.council(LISTS), "hearings": [hearing()], "log": (await api.council_log(LISTS))["entries"],
                "days": (await api.council_reports(LISTS))["days"], "candidates": [], "objected": {},
                "claims": (await api.council_claims(LISTS))["claims"]}
    sections = dict(council_text(asyncio.run(data())))
    assert sections[""].startswith("Keeps the network's shared lists")
    assert "2 would extend the hearing" in sections["Open now"]
    assert "(all 3 members)" in sections["What happened"]
    assert "all 3 members reached the same 4 entries" in sections["Is it working?"]
    assert "Nobody is running a shadow" in sections["Wants to join"]
    assert "The name sonia was given to Sonia" in sections["Name claims"]
    assert "{" not in "".join(sections.values())                  # no raw JSON for a person


async def _open_council(pilot, app):
    await app.load_councils(force=True)
    tree = app.query_one("#groups", Tree)
    assert await wait_for(pilot, lambda: any(n.data == COUNCILS for n in tree.root.children)), stack(app)
    row = next(n for n in tree.root.children if n.data == COUNCILS)
    assert "1 open hearing" in str(row.label)
    app.action_councils()
    assert await wait_for(pilot, lambda: isinstance(app.screen, CouncilsDialog)), stack(app)
    app.screen.query_one("#councils", OptionList).action_select()
    assert await wait_for(pilot, lambda: isinstance(app.screen, CouncilDialog)), stack(app)
    text = " ".join(str(w.render()) for w in app.screen.query(Static))
    assert "The council keeps the gateway directory" in text


async def test_councils_and_an_objection_in_public(tmp_path, monkeypatch):
    api = FakeAPI()
    app = await _app(tmp_path, monkeypatch, api)
    async with app.run_test(size=(140, 50)) as pilot:
        assert await app_ready(pilot, app), stack(app)
        await _open_council(pilot, app)
        assert not app.screen.query("#resign")                   # not a member
        await press(pilot, app, "#object")
        assert await wait_for(pilot, lambda: isinstance(app.screen, ObjectionDialog)), stack(app)
        assert "With 4 objections the proposal stops" in " ".join(str(w.render()) for w in app.screen.query(Static))
        app.screen.query_one("#reason", TextArea).text = "Not yet"
        await press(pilot, app, "#ok")
        assert await wait_for(pilot, lambda: api.posted), stack(app)
        assert api.posted[-1] == {"group": LISTS, "action": "object", "key": "p1", "reason": "Not yet"}
        assert await wait_for(pilot, lambda: isinstance(app.screen, CouncilDialog)), stack(app)   # back to it


async def test_an_unripe_key_is_told_why(tmp_path, monkeypatch):
    api = FakeAPI(ripe=False)
    app = await _app(tmp_path, monkeypatch, api)
    async with app.run_test(size=(140, 50)) as pilot:
        assert await app_ready(pilot, app), stack(app)
        await _open_council(pilot, app)
        await press(pilot, app, "#object")
        assert await wait_for(pilot, lambda: isinstance(app.screen, CouncilDialog)), stack(app)
        assert not api.posted and not isinstance(app.screen, ObjectionDialog)


async def test_a_member_is_warned_before_stepping_down(tmp_path, monkeypatch):
    api = FakeAPI(member=True)
    app = await _app(tmp_path, monkeypatch, api)
    async with app.run_test(size=(140, 50)) as pilot:
        assert await app_ready(pilot, app), stack(app)
        await _open_council(pilot, app)
        await press(pilot, app, "#resign")
        assert await wait_for(pilot, lambda: isinstance(app.screen, ConfirmDialog)), stack(app)
        assert "cannot be undone" in " ".join(str(w.render()) for w in app.screen.query(Static))
        await press(pilot, app, "#cancel")
        assert await wait_for(pilot, lambda: isinstance(app.screen, CouncilDialog)), stack(app)
        assert not api.posted


async def test_a_draft_is_shown_in_words_before_it_is_signed(tmp_path, monkeypatch):
    api = FakeAPI()
    draft = tmp_path / "lists.council.json"
    draft.write_text(json.dumps({"v": 1, "group": LISTS, "body": "{}"}))
    app = await _app(tmp_path, monkeypatch, api)
    async with app.run_test(size=(140, 50)) as pilot:
        assert await app_ready(pilot, app), stack(app)
        app.action_sign_draft()
        assert await wait_for(pilot, lambda: isinstance(app.screen, DraftPathDialog)), stack(app)
        app.screen.query_one("#value").value = str(draft)
        await press(pilot, app, "#ok")
        assert await wait_for(pilot, lambda: isinstance(app.screen, ConfirmDialog)), stack(app)
        assert api.posted == [{"group": LISTS, "action": "preview", "body": "{}"}]
        assert "Keeps the network's shared lists" in " ".join(str(w.render()) for w in app.screen.query(Static))
        await press(pilot, app, "#ok")
        assert await wait_for(pilot, lambda: len(api.posted) == 2), stack(app)
        assert api.posted[-1] == {"group": LISTS, "action": "sign", "body": "{}", "also": []}
