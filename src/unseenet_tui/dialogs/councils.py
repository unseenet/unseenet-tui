"""Councils in people's words (#122, unseenet#928, UN-RFC 0054, 0061): the list of councils,
one council - what it keeps, what is being decided, what happened, who wants to join, who
is in it - and the dialogs to object, sponsor, step down and sign a draft.

The sentences are the core's (``LocalAPI.council*``), the same as the GUI's; this module
only lays them out. Part of the terminal client, split by area (#20).
"""

from __future__ import annotations

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Input, Label, OptionList, Static, TextArea
from textual.widgets.option_list import Option

from .base import Dialog


def council_line(c: dict) -> str:
    """One council in the list: its name, what it keeps, its members, open hearings."""
    head = c.get("title") or c["name"]
    if not c.get("counts"):
        return f"{head}  -  {c.get('keeps', '')}"
    mark = f"  [{c['open_hearings']} open hearing{'s' if c['open_hearings'] != 1 else ''}]" \
        if c.get("open_hearings") else ""
    you = f", you are a {c['you']}" if c.get("you") else ""
    return f"{head}{mark}\n  {c.get('keeps', '')}\n  {c['members']} members, {c['full']} full{you}"


class CouncilsDialog(Dialog):
    """The councils this client relies on and those you know. Dismissed with a council's
    group ID, ``"sign"`` to sign a draft, or None."""

    def __init__(self, councils: list[dict]):
        super().__init__()
        self.councils = councils

    def compose(self) -> ComposeResult:
        """What councils are, the list, and Sign a draft."""
        with Vertical(classes="dialog councils"):
            yield Label("Councils", classes="title")
            yield Label("Councils keep the network's names and lists. They decide by public rules "
                        "that anybody can check, and anybody may object to what they propose.",
                        classes="hint")
            if self.councils:
                yield OptionList(*[Option(council_line(c), id=c["group"]) for c in self.councils],
                                 id="councils")
            else:
                yield Label("Your node has not shown any council yet.", classes="hint")
            with Horizontal(classes="buttons"):
                yield Button("Close", id="cancel")
                yield Button("Sign a draft ...", id="sign")

    @on(OptionList.OptionSelected, "#councils")
    def _chosen(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)

    @on(Button.Pressed, "#sign")
    def _sign(self) -> None:
        self.dismiss("sign")


def council_text(d: dict) -> list[tuple[str, str]]:
    """One council as (heading, text) sections, in the core's words."""
    c = d["council"]
    out = [("", "\n".join([c.get("keeps", ""), *c.get("summary", [])]))]
    open_ = [h for h in d["hearings"] if h["state"] in ("open", "extended")]
    done = [h for h in d["hearings"] if h not in open_][::-1]

    def hearing(h: dict) -> str:
        lines = [h["text"], f"Reason: {h['reason']}", h["state_text"]]
        for o in h.get("objectors", []):
            lines.append(f"  Objection by {o['name']}" + (f": {o['reason']}" if o.get("reason") else "")
                         + ("" if o.get("counts") else " (does not count: the key is not ripened enough)"))
        if h["state"] in ("open", "extended") and not h.get("can_object") and h.get("why_not"):
            lines.append(h["why_not"])
        return "\n".join(lines) + f"\n  ({h['id']})"
    out.append(("Open now", "\n\n".join(hearing(h) for h in open_) or
                "Nothing is being decided right now."))
    if done:
        out.append(("Decided", "\n\n".join(hearing(h) for h in done)))
    full = c.get("full", 0)
    out.append(("What happened", "\n".join(
        f"{e['date'][:10]}  {e['text']}" + (
            f"  ({'all ' + str(full) + ' members' if len(e.get('by', [])) == full and full > 1 else ', '.join(e.get('by_names', []))})")
        for e in d["log"][:20]) or "Nothing in the log yet."))
    if d.get("claims"):
        out.append(("Hierarchy claims" if c.get("kind") == "list council" else "Name claims",
                    "\n".join(f"{x['date'][:10]}  {x['text']}" for x in d["claims"][:20])))
    if d.get("days"):
        out.append(("Is it working?", "\n".join(
            day["text"] + "".join("\n  " + m["text"] for m in day["members"]) if i == 0 else day["text"]
            for i, day in enumerate(d["days"]))))
    cands = d.get("candidates") or []
    out.append(("Wants to join", "\n\n".join(
        "\n".join([x["name"], *x["text"]] + [f"  Objection by {o['name']}: {o['reason']}"
                                            for o in x.get("objections", [])])
        for x in cands) or "Nobody is running a shadow to join right now. Anybody may: a shadow "
        "repeats the council's work in public, and the replicas admit one that agrees with them."))
    objected = d.get("objected") or {}
    out.append(("Members", "\n".join(
        f"{m['name']}  {m['key'][:16]}...  " + ("full member" if m["full"] else "on probation")
        + (", admitted by the founder" if m.get("by_founder") else "")
        + "".join(f"\n  Objection by {o['name']}: {o['reason']}" for o in objected.get(m["key"], []))
        for m in c["members"])))
    return out


class CouncilDialog(Dialog):
    """One council. Dismissed with what to do: ``("object", None)``, ``("object-key", None)``,
    ``("sponsor", None)``, ``("resign", None)``, ``("admit", None)``, ``("renounce", None)``,
    ``("talk", gid)``, ``("raw", gid)`` - or None."""

    def __init__(self, data: dict):
        super().__init__()
        self.data = data

    def compose(self) -> ComposeResult:
        """The council's sections, then what you can do there."""
        c = self.data["council"]
        open_ = [h for h in self.data["hearings"] if h["state"] in ("open", "extended")]
        founder = bool(c.get("founding") and c["founding"].get("you") and not c["founding"].get("renounced"))
        chips = f"council of {len(c['members'])}" + ("  · disputed" if c.get("disputed") else "")
        with Vertical(classes="dialog council"):
            yield Label(f"{c.get('title') or c['name']}  ({chips})", classes="title", markup=False)
            with VerticalScroll(id="council-text"):
                for head, text in council_text(self.data):
                    if head:
                        yield Label(head, classes="section", markup=False)
                    yield Static(text, markup=False)
            with Horizontal(classes="buttons"):
                yield Button("Close", id="cancel")
                if open_:
                    yield Button("Object to a proposal ...", id="object")
                yield Button("Object to a key ...", id="object-key")
                if c.get("you") == "full member" and self.data.get("candidates"):
                    yield Button("Sponsor ...", id="sponsor")
                if founder:
                    yield Button("Admit ...", id="admit")
                    yield Button("Give up founding ...", id="renounce", variant="error")
                if c.get("you"):
                    yield Button("Step down ...", id="resign", variant="error")
                if c.get("talk"):
                    yield Button("Talk", id="talk")
                yield Button("Show raw", id="raw")

    @on(Button.Pressed)
    def _pressed(self, event: Button.Pressed) -> None:
        what = event.button.id
        if what in (None, "cancel"):
            return
        c = self.data["council"]
        self.dismiss((what, c.get("talk") if what == "talk" else c["group"] if what == "raw" else None))


class ObjectionDialog(Dialog):
    """A public objection: to a proposal (a reason may be left out) or to a key (a reason
    is needed). Says first that it is public. Dismissed with the reason, or None."""

    def __init__(self, title: str, about: str, need_reason: bool, limit: int):
        super().__init__()
        self.title_, self.about, self.need_reason, self.limit = title, about, need_reason, limit

    def compose(self) -> ComposeResult:
        """What it is about, the reason, the warning, and Object in public."""
        with Vertical(classes="dialog"):
            yield Label(self.title_, classes="title", markup=False)
            yield Static(self.about, markup=False)
            yield Label("Why" + ("" if self.need_reason else " (optional)") + f", at most {self.limit} characters")
            yield TextArea(id="reason")
            yield Static("Your objection is public: everybody can see which key objected, and why.",
                         classes="hint", markup=False)
            yield Label("", id="error", classes="error")
            with Horizontal(classes="buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Object in public", variant="primary", id="ok")

    @on(Button.Pressed, "#ok")
    def _ok(self) -> None:
        reason = self.query_one("#reason", TextArea).text.strip()
        if self.need_reason and not reason:
            self.query_one("#error", Label).update("Say why: the reason is what the operators read.")
            return
        if len(reason) > self.limit:
            self.query_one("#error", Label).update(f"At most {self.limit} characters.")
            return
        self.dismiss(reason)


class DraftPathDialog(Dialog):
    """The draft file a member was given (``<name>.council.json``). Dismissed with its path."""

    def compose(self) -> ComposeResult:
        """One field for the path."""
        with Vertical(classes="dialog"):
            yield Label("Sign a council draft", classes="title")
            yield Label("The draft file you were given. You see it in plain words before "
                        "anything is posted.", classes="hint")
            yield Input(placeholder="/path/to/name.council.json", id="value")
            with Horizontal(classes="buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Read it", variant="primary", id="ok")

    @on(Input.Submitted)
    @on(Button.Pressed, "#ok")
    def _ok(self) -> None:
        self.dismiss(self.query_one("#value", Input).value.strip() or None)
