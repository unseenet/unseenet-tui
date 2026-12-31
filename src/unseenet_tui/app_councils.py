"""UnseenetApp's councils (#122, unseenet#928, UN-RFC 0054, 0061): Councils in the group
list with the open hearings counted, the list of councils, one council in people's words,
and what a person does there - object, sponsor, step down, admit, give up the founding
period, sign a draft.

The core makes every sentence and checks every act (``LocalAPI.council*``, the same calls
the GUI makes); this lays them out and asks before anything is posted.

A mixin of the terminal client's app, split by area (#20); its methods use the app's
widgets and session as self."""

from __future__ import annotations

import json
import time
from pathlib import Path

from textual import work

from unseenet.client.session import SessionError

from .dialogs.base import ConfirmDialog, InputDialog, KeyListDialog
from .dialogs.councils import CouncilDialog, CouncilsDialog, DraftPathDialog, ObjectionDialog

COUNCILS_EVERY = 600            # seconds between asking the core for the councils again


class CouncilsMixin:
    def council_api(self):
        """The core's council calls, in this process: the same as the GUI's over HTTP."""
        from unseenet.client.localapi import LocalAPI
        api = getattr(self, "_council_api", None)
        if api is None or api.session is not self.session:
            api = self._council_api = LocalAPI(session=self.session)
        return api

    @property
    def councils(self) -> list[dict]:
        """The councils last asked for ([] before, or with a core without them)."""
        return getattr(self, "_councils", None) or []

    async def load_councils(self, force: bool = False) -> None:
        """Ask the core for the councils, at most every ten minutes: each costs a few reads
        from your node. Draws the group list again when the open hearings changed."""
        if not force and time.monotonic() - getattr(self, "_councils_at", -COUNCILS_EVERY) < COUNCILS_EVERY:
            return
        self._councils_at = time.monotonic()
        before = self.open_hearings()
        try:
            self._councils = (await self.council_api().councils())["councils"]
        except (SessionError, AttributeError, OSError, ConnectionError):
            return
        if self.open_hearings() != before or force:
            await self._render_groups()

    def open_hearings(self) -> int:
        """How many hearings wait for people in all the councils: the mark on Councils."""
        return sum(c.get("open_hearings") or 0 for c in self.councils)

    def is_council(self, gid: str | None) -> bool:
        """Whether a group is a council's own group (the council itself)."""
        return bool(gid) and any(c["group"] == gid for c in self.councils)

    def action_councils(self) -> None:
        """C: the councils, and one of them in people's words."""
        self._councils_dialog()

    @work(exclusive=True, group="dialog", exit_on_error=False)
    async def _councils_dialog(self) -> None:
        self.set_status("Reading the councils ...")
        await self.load_councils(force=True)
        self.set_status("")
        got = await self.push_screen_wait(CouncilsDialog(self.councils))
        if got == "sign":
            await self._sign_draft()
        elif got:
            await self._show_council(got)

    def open_council(self, gid: str) -> None:
        """Open one council (from a !group reference or the group list)."""
        self._open_council(gid)

    @work(exclusive=True, group="dialog", exit_on_error=False)
    async def _open_council(self, gid: str) -> None:
        await self._show_council(gid)

    async def _council_data(self, gid: str) -> dict:
        api = self.council_api()

        async def opt(call, empty):
            try:
                return await call(gid)
            except (SessionError, OSError, ConnectionError):
                return empty
        council = await api.council(gid)
        hearings = await opt(api.council_hearings, {"hearings": []})
        log = await opt(api.council_log, {"entries": []})
        reports = await opt(api.council_reports, {"days": []}) if hasattr(api, "council_reports") else {"days": []}
        cands = (await opt(api.council_candidates, {"candidates": [], "members": {}})
                 if hasattr(api, "council_candidates") else {"candidates": [], "members": {}})
        claims = (await opt(api.council_claims, {"claims": []})
                  if hasattr(api, "council_claims") else {"claims": []})
        return {"council": council, "hearings": hearings["hearings"], "log": log["entries"],
                "days": reports["days"], "candidates": cands["candidates"], "objected": cands["members"],
                "claims": claims["claims"]}

    async def _show_council(self, gid: str) -> None:
        """One council, then what you chose to do there - and back to it after acting."""
        while True:
            self.set_status("Reading the council ...")
            try:
                data = await self._council_data(gid)
            except Exception as exc:  # noqa: BLE001  - said, not crashed
                self.set_status("")
                self.notify(str(exc) or "The council could not be read.", severity="error")
                return
            self.set_status("")
            got = await self.push_screen_wait(CouncilDialog(data))
            if not got:
                return
            what, arg = got
            if what == "talk" and arg:
                self.select_group(arg)
                return
            if what == "raw":
                self._raw_council = gid
                self.select_group(gid)
                return
            if not await self._council_act(gid, data, what):
                continue

    async def _post_council(self, body: dict) -> bool:
        try:
            got = await self.council_api().council_post(body)
        except SessionError as exc:
            self.notify(str(exc), severity="error", timeout=8)
            return False
        self.notify(got["text"])
        await self.load_councils(force=True)
        return True

    async def _council_act(self, gid: str, data: dict, what: str) -> bool:
        """Ask for what the act needs, say what follows, and post it. False: nothing done."""
        c = data["council"]
        if what == "object":
            open_ = [h for h in data["hearings"] if h["state"] in ("open", "extended")]
            h = open_[0] if len(open_) == 1 else None
            if h is None:
                pid = await self.push_screen_wait(KeyListDialog(
                    "Object to a proposal", "Which one?", [(x["id"], x["text"][:70]) for x in open_], "Choose"))
                h = next((x for x in open_ if x["id"] == pid), None)
            if h is None:
                return False
            if h.get("you_objected"):
                if not await self.push_screen_wait(ConfirmDialog(
                        "Take back your objection?", f"{h['text']}\n\nTaking it back is public too.",
                        "Take it back")):
                    return False
                return await self._post_council({"group": gid, "action": "object", "key": h["id"],
                                                 "reason": "", "withdraw": True})
            if not h.get("can_object"):
                self.notify(h.get("why_not") or "You cannot object to this one.", severity="warning", timeout=8)
                return False
            stop = f"With {h['stop_at']} objections the proposal stops" + (
                f"; with {h['extend_at']} its hearing is extended." if h.get("extend_at") else ".")
            reason = await self.push_screen_wait(ObjectionDialog(
                "Object to this proposal", f"{h['text']}\n\n{stop}", False, 1000))
            if reason is None:
                return False
            return await self._post_council({"group": gid, "action": "object", "key": h["id"], "reason": reason})
        if what == "object-key":
            people = [(x["key"], x["name"] + " (wants to join)") for x in data.get("candidates", [])]
            people += [(m["key"], m["name"] + " (member)") for m in c["members"] if not m.get("you")]
            key = await self.push_screen_wait(KeyListDialog(
                "Object to a key", "A shadow or a member. It changes nothing the replicas compute; "
                "the members' operators read it before they decide to hold.", people, "Choose"))
            if not key:
                return False
            name = next((n for k, n in people if k == key), key)
            reason = await self.push_screen_wait(ObjectionDialog(f"Object to {name}", key, True, 2000))
            if reason is None:
                return False
            return await self._post_council({"group": gid, "action": "object", "key": key, "reason": reason})
        if what == "sponsor":
            me = next((m["key"] for m in c["members"] if m.get("you")), "")
            people = [(x["key"], x["name"] + (" (you sponsor it)" if me in x.get("sponsors", []) else ""))
                      for x in data.get("candidates", [])]
            key = await self.push_screen_wait(KeyListDialog(
                "Sponsor a shadow", "Sponsoring is a promise, not a vote: it is public, and you can "
                "sponsor one shadow in 180 days.", people, "Choose"))
            if not key:
                return False
            mine = any(x["key"] == key and me in x.get("sponsors", []) for x in data.get("candidates", []))
            act = "unsponsor" if mine else "sponsor"
            if not await self.push_screen_wait(ConfirmDialog(
                    "Take back your sponsorship?" if mine else "Sponsor this shadow?", key,
                    "Take it back" if mine else "Sponsor")):
                return False
            return await self._post_council({"group": gid, "action": act, "key": key})
        if what == "admit":
            key = await self.push_screen_wait(InputDialog(
                "Ask to admit a key", "The replicas admit it once it has run as a shadow for 7 days, "
                "agreeing with the council. Your request is public.", "ed25519:..."))
            if not key:
                return False
            return await self._post_council({"group": gid, "action": "admit", "key": key})
        if what in ("resign", "renounce"):
            title, text = (("Step down from the council?",
                            "The other members' replicas remove your key, and your replica stops "
                            "counting. This cannot be undone.") if what == "resign" else
                           ("Give up the founding period?",
                            "Then only the shadow route admits members. This cannot be undone."))
            if not await self.push_screen_wait(ConfirmDialog(title, text, "Yes, " + what, danger=True)):
                return False
            return await self._post_council({"group": gid, "action": what})
        return False

    def action_sign_draft(self) -> None:
        """Sign a council draft you were given: in plain words first."""
        self._sign_draft_worker()

    @work(exclusive=True, group="dialog", exit_on_error=False)
    async def _sign_draft_worker(self) -> None:
        await self._sign_draft()

    async def _sign_draft(self) -> None:
        path = await self.push_screen_wait(DraftPathDialog())
        if not path:
            return
        try:
            draft = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
            gid, body = draft["group"], draft["body"]
        except (OSError, ValueError, KeyError, TypeError):
            self.notify("That is not a council draft.", severity="error")
            return
        try:
            seen = await self.council_api().council_post({"group": gid, "action": "preview", "body": body})
        except SessionError as exc:
            self.notify(str(exc), severity="error", timeout=8)
            return
        c = seen["council"]
        text = "\n".join([c.get("keeps", ""), *c.get("summary", []),
                          "Members: " + ", ".join(m["name"] for m in c["members"]), "", seen["text"], gid])
        if not seen.get("ok"):
            self.notify(seen["text"], severity="warning", timeout=10)
            return
        if await self.push_screen_wait(ConfirmDialog(f"Sign {c.get('title') or c['name']}?", text, "Sign")):
            await self._post_council({"group": gid, "action": "sign", "body": body,
                                      "also": draft.get("also") or []})
