"""UnseenetApp's the group list: filling it, choosing, reading and counting groups.

A mixin of the terminal client's app, split from app.py by its sections (#20) - a
pure move. Its methods use the app's widgets and session as self; @on handlers stay
in UnseenetApp, where Textual collects them.
"""

from __future__ import annotations

# ruff: noqa: F401, E402 - app.py's imports, kept as they were
import argparse
import asyncio
import contextlib
import random
import inspect
import os
import re
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from textual import on, work
from textual.message import Message as Message_
from textual.worker import Worker, WorkerState
from textual.app import App, ComposeResult, ScreenStackError, SystemCommand
from textual.binding import Binding
from rich.text import Text
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.markup import escape
from textual.screen import ModalScreen, Screen
from textual.widgets import (Button, Checkbox, DataTable, Footer, Header, Input, Label,
                             OptionList, RichLog, Select, Static, TextArea, Tree)
from textual.widgets.option_list import Option
from unseenet import __version__
from unseenet.portable import portable_root
from unseenet.console import console_css
from unseenet.core.vault import Vault, VaultError
from unseenet.nntp import NNTPError
from unseenet.core import crypto
from unseenet.core import addresses as addr
from unseenet.core.groups import (INBOX_NAME, make_group_id, KIND_CHAT, KIND_POST, group_refs,
                           personal_inbox_id, short_group_id, split_group_id)
from unseenet.client import session as _session_module
from unseenet.client import naming
from unseenet.client import richtext
from unseenet.client.timefmt import ago
from unseenet.client import groupfilter
from unseenet.client.grouptree import fingerprint_suffix, group_tree
from unseenet.core import markup
from unseenet.core import reactions as rx
from unseenet.core import about
from unseenet.core import profiles as prof
from unseenet.core.blobs import FILE_CHOICES, file_choice
from unseenet import names as nm
from unseenet.client.session import MAX_MENTION_NOTICES
from unseenet.client.session import (MAX_SIG_LINES, SIG_SEPARATOR, GroupInfo, Message, Session, SessionError,
                      default_vault_path, split_signature)
from unseenet.client.threads import CONTACT, FOR_YOU, TIMELINE   # the session's pseudo groups (#139)
from unseenet.client.runtime import ClientRuntime
from unseenet.client import events as ev
from .helpers import REFRESH_SECONDS, REPO_URL, DOCS_URL, ACROSS, FEED_MARK, TIMELINE_MARK, START_FEED, START_SITE, CHATS, CHATS_SHOWN, CONTACTS, COUNCILS, FOLDED, FEED_SHOWN, COMMENT_PAGE, OLDER, SHOWN_FIRST, newest_rows, CLIP_LINES, SITE_MARK, REPLY_MARK, MENTION_MARK, for_you_marks, for_you_news, sess_default_pow, group_name_problem, GROUP_KINDS, known_node_details, node_details, ICONS, _ONION, PIN_MARK, ICON_LEGEND, ORIGIN_MARK, NETWORK_NAMES, network_name, origin_text, edited_when, group_icons, is_personal_inbox, by_hierarchy, CSS  # noqa: F401
from .dialogs.base import Dialog, InputDialog, InfoDialog, ConfirmDialog, KeyListDialog  # noqa: F401
from .dialogs.setup import UnlockDialog, ChangePassphraseDialog, OTHER_NODE, SetupDialog, BridgesDialog  # noqa: F401
from .dialogs.compose import ComposeDialog, PageDialog, PreviewDialog, SignatureDialog, PinDialog, ReactDialog, reactions_text  # noqa: F401
from .dialogs.people import ContactsDialog, ChatsDialog, PersonPicker, NamesDialog, PROFILE_WARNING, identicon_text, MARKDOWN_HINT, manifest_text, profiles_clean, writes_markdown, ProfileDialog, EditProfileDialog  # noqa: F401
from .dialogs.groups import DELIVERY_CHOICES, DELIVERY, SITE_CHOICE, KINDS_CHOICES, KINDS, REACTIONS_CHOICES, reactions_choice, COMMENTS_CHOICES, FILES_CHOICES, FILES_GROUP_TYPES, reactions_label, comments_label, GROUP_NAME_HELP, CreateGroupDialog, GroupInfoDialog, EditGroupDialog, BrowseTree, NO_SELECT_ON_FOCUS, BrowseDialog  # noqa: F401
from .dialogs.moderation import ReportDialog, ModerationDialog  # noqa: F401
from .dialogs.nodes import NodesDialog, AddNodeDialog, NodeInfoDialog  # noqa: F401
from .screens import ChatBox, attachments_text, save_name, ReadScreen, AboutDialog  # noqa: F401


from .app_reports import HIDDEN_MARK, reported_text  # noqa: E402


class GroupsMixin:
    _headings: dict = {}                         # heading groups and their folder keys (#35)

    # --- groups ---
    def _groups_from_vault(self, available: dict[str, GroupInfo] | None = None) -> dict[str, GroupInfo]:
        groups = {}
        for g in self.session.subscribed_groups(available, counts=False):   # (#139)
            if g.listed is False:
                g.description = "(not on your nodes)"
            groups[g.group_id] = g
        return groups

    async def show_offline(self) -> None:
        """Show what is in the encrypted local cache before any network access."""
        loaded = self.runtime.open()            # starter groups, then the offline cache
        self.groups = self._groups_from_vault()
        await self._render_groups()
        if self.groups:
            self.current_group = next(iter(self.groups))
            self._render_threads()
        self.set_status(f"{loaded} saved posts available offline - connecting ...")

    @work(exclusive=True, group="groups", exit_on_error=False)
    async def refresh_groups(self) -> None:
        """Read the group list from the nodes again and draw it, with the counts."""
        s = self.session
        if set(s.data["subscribed"]) != set(self.groups):    # just followed or left one:
            self.groups = self._groups_from_vault()          # show it now, not after the round
            await self._render_groups()
        result = await self.runtime.refresh()   # inbox once, then every group (#139)
        if result.error:
            self.set_status(f"Offline ({result.error}) - showing saved posts")
            return
        groups = self._groups_from_vault(self.runtime.available)
        self.groups = groups
        before = getattr(self, "_for_you_seen", None)
        now = s.for_you_counts()
        await self._render_groups()
        news = for_you_news(before, now) if before is not None else None
        if news:
            self.notify(news, timeout=8)
        self._for_you_seen = now
        if self.current_group in groups or self._current_contact() or self.current_group in ACROSS:
            self._render_threads()
        elif groups:
            self.select_group(next(iter(groups)))
        if not groups:
            self.query_one("#threads-title", Static).update(
                "No groups yet - press g to browse the node's groups, or Ctrl+P to create one")
        where = f"{len(s.nodes)} nodes" if len(s.nodes) > 1 else "node"
        down = f" - not reachable: {', '.join(s.node_label(n) for n in s.unreachable)}" if s.unreachable else ""
        slow = list(getattr(s, "slow", {}))                 # asked, not answered yet (#70)
        if slow:
            down += (f" - {', '.join(s.node_label(n) for n in slow)} "
                     f"{'is' if len(slow) == 1 else 'are'} not answering yet; its groups come when it does")
        self.set_status(f"{result.available} groups on {where}, {len(groups)} subscribed{down}")

    async def _render_groups(self) -> None:
        tree = self.query_one("#groups", Tree)
        tree.show_root = False
        # folders are known by ("folder", key): "Chats", a hierarchy ("alt") or a part
        # of a name within one ("alt.history")
        def folder_key(node) -> str:
            if isinstance(node.data, str) and node.data in self._headings:   # a heading group
                return self._headings[node.data]
            return node.data[1] if isinstance(node.data, tuple) else str(node.label).split(" (")[0]

        def all_folders(node):
            for n in node.children:
                if n.children:
                    yield n
                    yield from all_folders(n)
        cursor = tree.cursor_node
        keep = (cursor.data if cursor is not None and cursor.data is not None
                else ("folder", folder_key(cursor)) if cursor is not None else None)
        scroll_y = tree.scroll_y
        was_open = {folder_key(n) for n in all_folders(tree.root) if n.is_expanded}
        known = {folder_key(n) for n in all_folders(tree.root)}
        tree.clear()

        def label(g: GroupInfo, shown: str | None = None) -> Text:
            """The group's line; ``shown`` is its name under its folder (``.history.egypt``)."""
            unread = (self.session.unread_private_posts() if g.group_id == self.session.my_inbox
                      else self.session.unread_count(g.group_id))
            marks = (for_you_marks(self.session.for_you_counts(g.group_id))
                     if g.group_id != self.session.my_inbox else "")
            if shown is None:
                text = Text(self._group_label(g))
            else:
                full = self.session.group_label(g.group_id)
                text = Text(f"{group_icons(g.type, self.session.manifest_data(g.group_id))} ")
                if shown.startswith("."):
                    text.append(".", style="dim")
                    shown = shown[1:]
                text.append(shown + fingerprint_suffix(full))
            text.append((f" ({unread})" if unread else "") + marks)
            if unread:
                text.stylize("bold")
            if self.session.in_timeline(g.group_id):     # in your timeline (UN-RFC 0034 6.2)
                text.append(f" {TIMELINE_MARK}", style="green")
            return text

        def folder_label(name: str, items: list[GroupInfo]) -> Text:
            unread = sum(self.session.unread_count(g.group_id) for g in items)
            text = Text()
            if name.startswith("."):
                text.append(".", style="dim")
                name = name[1:]
            text.append(name + (f" ({unread})" if unread else ""))
            if unread:
                text.stylize("bold")
            return text

        def heading(parent, key: str, shown: str, items: list, own: list, opened: bool):
            """A folder (#35): when a group has its name (unseenet with .chat under it),
            the heading *is* that group - it opens the group, and Space folds it - else
            a folder by name. Returns the node, with the group's namesakes under it."""
            if own:
                g = own[0]
                node = parent.add(label(g, shown), data=g.group_id, expand=opened)
                nodes[g.group_id] = node
                self._headings[g.group_id] = key
                for other in own[1:]:            # the same name with another fingerprint
                    nodes[other.group_id] = node.add_leaf(label(other, shown), data=other.group_id)
            else:
                node = parent.add(folder_label(shown, items), data=("folder", key), expand=opened)
            nodes[("folder", key)] = node
            return node

        def add_branch(parent, node, own_done: bool = False) -> None:
            """A hierarchy's or folder's contents: its own group first (unless it is the
            heading), then the rest."""
            if not own_done:
                for g in node.items:            # alt.history in .history
                    nodes[g.group_id] = parent.add_leaf(label(g, node.own_label), data=g.group_id)
            for child in node.children:
                if child.is_folder:
                    key = child.path
                    inside = {g.group_id for g in child.all_items()}
                    folder = heading(parent, key, "." + child.label, child.all_items(), child.items,
                                     searching or key in was_open
                                     or (key not in known and self.current_group in inside))
                    add_branch(folder, child, own_done=bool(child.items))
                else:
                    for g in child.items:
                        nodes[g.group_id] = parent.add_leaf(label(g, "." + child.label),
                                                            data=g.group_id)

        select = None
        nodes: dict = {}
        self._headings = {}                      # a group that is a heading: its folder key
        groups = list(self.groups.values())
        searching = bool(groupfilter.parse(self.group_query))
        if searching:                            # #13: only what matches, every folder open
            groups = self.session.filter_groups(groups, self.group_query)
            was_open, known = set(), set()
        mine = [g for g in groups if g.group_id == self.session.my_inbox]
        my_feed = self.session.personal_group("feed")
        my_site = self.session.personal_group("site")
        on_top = list(mine)                              # not listed again further down
        for kind, gid_ in (("feed", my_feed), ("site", my_site)):   # "Your feed", "Your site" (#495)
            if not searching and self.session.has_personal_group(kind):
                on_top += [g for g in groups if g.group_id == gid_]
        for_you = self.session.for_you_counts()
        text = Text(f"{REPLY_MARK} For you" + for_you_marks(for_you))
        if for_you.total:
            text.stylize("bold")
        if not searching:
            nodes[FOR_YOU] = tree.root.add_leaf(text, data=FOR_YOU)
            if self.session.timeline_groups():           # UN-RFC 0034 sections 6.2, 7
                nodes[TIMELINE] = tree.root.add_leaf(Text(f"{FEED_MARK} Timeline"), data=TIMELINE)
            # your own feed and site, or a way to start them, where people look (#495)
            for kind, gid_, mark, start in (("feed", my_feed, FEED_MARK, START_FEED),
                                            ("site", my_site, SITE_MARK, START_SITE)):
                if self.session.has_personal_group(kind):
                    unread = self.session.unread_count(gid_)
                    mine_text = Text(f"{mark} Your {kind}" + (f" ({unread})" if unread else ""))
                    if unread:
                        mine_text.stylize("bold")
                    nodes[gid_] = tree.root.add_leaf(mine_text, data=gid_)
                else:
                    nodes[start] = tree.root.add_leaf(
                        Text(f"{mark} Start your {kind}", style="dim"), data=start)
        # Your contacts, Private posts and Private chats, alike, after For you, the timeline
        # and your own feed and site - in the GUI's order (#73, gui#209)
        if not searching:
            nodes[CONTACTS] = tree.root.add_leaf(Text(f"{ICONS['inbox']} Your contacts"), data=CONTACTS)
        for g in mine:
            node = tree.root.add_leaf(label(g), data=g.group_id)
            nodes[g.group_id] = node
        if not searching:                                # private chats: one item (#39)
            self._chats_item(tree, nodes)
        self._for_you_seen = getattr(self, "_for_you_seen", None) or for_you
        # other people's feeds and sites, by person (#76, unseenet#706): under "People
        # you follow", feed and site together under the person's name, not as hierarchies
        by_id = {g.group_id: g for g in groups}
        people = (self.session.followed_people_groups(list(by_id))
                  if hasattr(self.session, "followed_people_groups") else [])
        if people:
            on_top += [by_id[gid] for p in people for gid in p["groups"].values() if gid in by_id]
            unread_all = sum(self.session.unread_count(gid) for p in people for gid in p["groups"].values())
            ptext = Text("People you follow" + (f" ({unread_all})" if unread_all else ""))
            pnode = tree.root.add(ptext, data=("folder", "people:"),
                                  expand=searching or "people:" in was_open or "people:" not in known)
            nodes[("folder", "people:")] = pnode
            for p in people:
                items = [(kind, by_id[gid]) for kind, gid in p["groups"].items() if gid in by_id]
                if len(items) == 1:                      # one thing of theirs: one row
                    kind, g = items[0]
                    unread = self.session.unread_count(g.group_id)
                    text = Text(f"{FEED_MARK if kind == 'feed' else SITE_MARK} {p['label']}"
                                + (f" ({unread})" if unread else ""), style="bold" if unread else "")
                    nodes[g.group_id] = pnode.add_leaf(text, data=g.group_id)
                    continue
                key = "person:" + p["fingerprint"]
                unread = sum(self.session.unread_count(g.group_id) for _, g in items)
                per = pnode.add(Text(p["label"] + (f" ({unread})" if unread else ""), style="bold" if unread else ""),
                                data=("folder", key), expand=searching or key in was_open)
                nodes[("folder", key)] = per
                for kind, g in items:
                    nodes[g.group_id] = per.add_leaf(label(g, kind), data=g.group_id)
        for top, items in by_hierarchy([g for g in groups if g not in on_top]):
            if not top:                          # a hierarchy of one: no folder, full name
                for g in items:
                    nodes[g.group_id] = tree.root.add_leaf(label(g), data=g.group_id)
                continue
            branch = group_tree(top, [(g.group_id.rpartition("@")[0], g) for g in items])
            parent = heading(tree.root, top, top, items, branch.items,   # no ".*" any more (#35)
                             searching or top in was_open or top not in known)
            add_branch(parent, branch, own_done=bool(branch.items))
        if not searching and getattr(self, "councils", None):    # the councils (#122)
            n = self.open_hearings()
            nodes[COUNCILS] = tree.root.add_leaf(
                Text("⚖ Councils" + (f" ({n} open hearing{'s' if n != 1 else ''})" if n else ""),
                     style="bold" if n else ""), data=COUNCILS)
        # Put the cursor back where it was (or on the current group); the tree computes
        # line numbers on its next refresh, so do it after that.
        select = nodes.get(keep) or nodes.get(self.current_group)
        up = select.parent if select is not None else None
        while up is not None and up is not tree.root:     # a group opened from a folded folder
            up.expand()
            up = up.parent

        def restore() -> None:
            if select is not None and select.line >= 0:
                tree.move_cursor(select, animate=False)
            tree.scroll_to(y=scroll_y, animate=False)
        self.call_after_refresh(restore)

    def _group_label(self, g: GroupInfo) -> str:
        if g.group_id == self.session.my_inbox:
            return f"{group_icons('inbox')} Private posts"
        return f"{group_icons(g.type, self.session.manifest_data(g.group_id))} {self.session.group_label(g.group_id)}"

    def action_search_groups(self) -> None:
        """/: to the group filter."""
        box = self.query_one("#groups-filter", Input)
        box.disabled = False
        box.add_class("shown")
        box.focus()

    def _close_group_search(self) -> None:
        box = self.query_one("#groups-filter", Input)
        box.value = ""
        box.remove_class("shown")
        box.disabled = True
        self.query_one("#groups", Tree).focus()

    @work(group="dialog", exit_on_error=False)
    async def action_toggle_inbox_files(self) -> None:
        """Pictures in private posts and chats to you, on or off (#497)."""
        s = self.session
        on = not s.inbox_files()
        try:
            await s.set_inbox_files(on)
        except (SessionError, OSError, ConnectionError, NNTPError) as exc:
            self.notify(f"Not changed: {exc}", severity="error", timeout=8)
            return
        self.notify("People can send you pictures in private posts and chats - encrypted, "
                    "only you see them" if on else
                    "Private posts and chats to you take no pictures now", timeout=6)

    @work(group="dialog", exit_on_error=False)
    async def _offer_pictures(self, gid: str) -> None:
        """Your feed or site made before they took pictures by default: offer it, once (#496)."""
        s = self.session
        kind = next((k for k in ("feed", "site") if gid == s.personal_group(k)), None)
        if kind is None or not s.personal_group_without_files(kind):
            return
        s.group_entry(gid)["files_offered"] = True
        s.save()
        if not await self.push_screen_wait(ConfirmDialog(
                f"Pictures in your {kind}?",
                f"Your {kind} takes no pictures yet - it was started before they were on by "
                "default. Let it carry pictures, up to 4 MiB each? You can change it later in "
                "Edit group.", "Allow pictures")):
            return
        try:
            await s.allow_pictures(gid)
        except (SessionError, OSError, ConnectionError, NNTPError) as exc:
            self.notify(f"Not changed: {exc}", severity="error", timeout=8)
            return
        self.notify(f"Your {kind} takes pictures now", timeout=5)

    def _say_not_carried(self, gid: str) -> None:
        """A group none of your nodes carries: said once, with how many announced nodes
        carry it (UN-RFC 0055 section 7, unseenet#863)."""
        s = self.session
        said = self.__dict__.setdefault("_not_carried_said", set())
        if gid in said or not hasattr(s, "carrying_nodes") or gid not in s.data.get("subscribed", ()):
            return
        try:
            listed = s.group_info(gid).listed
        except Exception:  # noqa: BLE001  - a pseudo group, or not known yet
            return
        if listed is not False:
            return
        said.add(gid)
        cov = s.carrying_nodes(gid)
        self.notify("None of your nodes carries this group. " + (cov.get("text") or "")
                    + (" Add one of them under Your nodes (o)." if cov.get("nodes") else ""),
                    severity="warning", timeout=12)

    @work(exclusive=True, group="fetch", exit_on_error=False)
    async def select_group(self, gid: str) -> None:
        """Show a group: its threads, chat, feed or site, read from the cache then the node.
        A council opens as a council, unless you asked for its articles (Show raw, #122)."""
        if self.is_council(gid) and getattr(self, "_raw_council", None) != gid:
            self.open_council(gid)
            return
        if gid != getattr(self, "_raw_council", None):
            self._raw_council = None
        self._say_not_carried(gid)
        if gid != self.current_group:
            self._show_all = None                       # Show all ends when you leave (0051 3)
        self.current_group = gid
        self.current_message = None
        self.refresh_bindings()
        if gid == FOR_YOU or gid.startswith("tag:"):       # from what is fetched (0052, 7)
            self._render_threads()
            self.query_one("#threads").focus()
            return
        if gid == TIMELINE:
            self._render_threads()                          # what is saved, at once
            self.query_one("#threads").focus()
            try:
                await self.session.refresh_following()      # people's feeds, as they are now
                for feed in self.session.timeline_groups():
                    await self.session.fetch_group(feed)
            except (SessionError, OSError, ConnectionError) as exc:
                self.set_status(f"Offline ({exc}) - showing saved posts")
            if self.current_group == TIMELINE:
                self._render_threads()
            return
        if gid.startswith(CONTACT):
            try:
                await self.session.fetch_group(self.session.my_inbox)
            except (SessionError, OSError, ConnectionError) as exc:
                self.set_status(f"Offline ({exc}) - showing saved messages")
            self._render_threads()
            self._focus_view(gid)
            return
        g = self.groups.get(gid) or GroupInfo(gid)
        self.query_one("#threads-title", Static).update(f"{self.session.group_label(g.group_id)} - loading ...")
        try:
            await self.session.fetch_group(gid)
        except SessionError as exc:
            if "removed by its owner" in str(exc):
                self.notify(f"{self.session.group_label(g.group_id)} was removed by its owner. "
                            "Use 'Leave group' (Ctrl+P) to forget it.",
                            severity="warning", timeout=10)
            else:
                self.set_status(f"{exc}")
        except (OSError, ConnectionError) as exc:
            self.set_status(f"Offline ({exc}) - showing saved posts")
        if self.current_group != gid:            # the user moved on, or the group was removed
            return
        if gid in self.groups:
            self.groups[gid].type = self.session.group_entry(gid).get("type")
        self._render_threads()
        self._focus_view(gid)
        if self.session.charter_unseen(gid) and isinstance(self.screen, Screen) \
                and not isinstance(self.screen, ModalScreen):
            self.action_group_info(first_time=True)

    def _chat_label(self, key: str) -> str:
        """A person in the chats: the name you gave them, else what they call themselves
        with their fingerprint (◦: not a contact)."""
        name = self.session.contact_name(key) or ""
        if name:
            return "• " + name
        said = next((m.from_name for m in reversed(self.session.conversation(key, KIND_CHAT))
                     if m.sender_key == key and m.from_name), "")
        return "◦ " + (self.session.identity_label(key, said) if said else self._key_label(key))

    def _chats_item(self, tree, nodes) -> None:
        """Private chats as one fixed item (#39): its unread count, under it only the
        chats with unread lines - at most five, and the one you are in - then Show all,
        so many chats never push the groups down. One chat per person (UN-RFC 0028 6.2)."""
        partners = self.session.chat_partners()
        unread = {k: self.session.unread_from(k, KIND_CHAT) for k in partners}
        total = sum(unread.values())
        text = Text(f"{ICONS['chat']} Private chats" + (f" ({total})" if total else ""))
        if total:
            text.stylize("bold")
        under = [k for k in partners if unread[k] or self.current_group == CONTACT + k][:CHATS_SHOWN]
        node = tree.root.add(text, data=CHATS, expand=True) if under else tree.root.add_leaf(text, data=CHATS)
        nodes[CHATS] = node
        for key in under:
            leaf = Text(self._chat_label(key) + (f" ({unread[key]})" if unread[key] else ""))
            if unread[key]:
                leaf.stylize("bold")
            nodes[CONTACT + key] = node.add_leaf(leaf, data=CONTACT + key)
        closed = [k for k, _ in self.session.contacts() if self.session.chat_closed(k)]
        if under and len(partners) + len(closed) > len(under):
            node.add_leaf(Text(f"Show all ({len(partners) + len(closed)})", style="dim"), data=CHATS)

    def _fold_comments(self, rows: list) -> list:
        """A feed's rows with each entry's comments folded (#34, UN-RFC 0034 4.4): the
        newest one, and always your own and the answers to them; the rest behind a "View
        N more" row (``(FOLDED, (entry id, n))``), COMMENT_PAGE more at a time. Ctrl+P
        *Which comments* shows where you wrote, or what names you, instead. Never chosen
        by how many answer or react."""
        s = self.session
        mine, patterns = s.my_message_ids(), s._mention_patterns()
        me = s.identity().key_text if s.has_identity() else None
        out, i = [], 0
        while i < len(rows):
            m, depth = rows[i]
            j = i + 1
            while j < len(rows) and rows[j][1] > 0:
                j += 1
            if depth:                                 # a comment without its entry here
                out.append(rows[i])
                i += 1
                continue
            comments = rows[i + 1:j]
            how = self._comments_how.get(m.message_id, "newest")
            extra = self._comments_more.get(m.message_id, 0)
            own = {c.message_id for c, _ in comments if c.author_key == me}
            talks = {c.message_id for c, _ in comments
                     if c.message_id in own or set(c.references or ()) & own}
            if how == "mentions":
                keep = {c.message_id for c, _ in comments if s.for_me(c, mine, patterns) == "mention"}
            elif how == "mine":
                keep = set(talks)
            else:
                keep = {c.message_id for c, _ in comments[-FEED_SHOWN:]} | talks
            newest_hidden = [c.message_id for c, _ in comments if c.message_id not in keep]
            keep |= set(newest_hidden[len(newest_hidden) - extra:] if extra else [])
            hidden = len(comments) - len(keep)
            out.append((m, 0))
            if hidden:
                out.append((FOLDED, (m.message_id, hidden)))
            out += [c for c in comments if c[0].message_id in keep]
            i = j
        return out

    def _entry_of(self, m) -> str | None:
        """The entry a feed's message belongs to: itself, or the first it answers."""
        if m is None:
            return None
        return (m.references or [m.message_id])[0] if m.references else m.message_id

    def action_which_comments(self) -> None:
        """Ctrl+P: which of the entry's comments are shown - the newest, where you wrote,
        or what names you, in turn (#34). Never by how many answer or react."""
        entry = self._entry_of(self.current_message)
        if not entry or self.view_of(self.current_group) != "feed":
            self.notify("Select an entry in a feed first", severity="warning")
            return
        order = ["newest", "mine", "mentions"]
        how = order[(order.index(self._comments_how.get(entry, "newest")) + 1) % len(order)]
        self._comments_how[entry] = how
        self._comments_more.pop(entry, None)
        self.notify({"newest": "Comments: the newest, and your own talks",
                     "mine": "Comments: where you wrote, and the answers to you",
                     "mentions": "Comments: the ones that name you"}[how])
        self._render_threads()

    def show_older(self) -> None:
        """Enter on "View older": twice as many of the group's threads, entries or lines (#86)."""
        gid = self.current_group
        self._shown[gid] = self._shown.get(gid, SHOWN_FIRST) * 2
        self._render_threads()

    def show_more_comments(self, entry: str) -> None:
        """Enter on "View N more": COMMENT_PAGE more of the entry's comments."""
        self._comments_more[entry] = self._comments_more.get(entry, 0) + COMMENT_PAGE
        self._render_threads()

    def _tick_ago(self) -> None:
        """Every minute: how long ago in a feed's list, kept true (#34)."""
        gid = self.current_group
        if not gid or (self.view_of(gid) != "feed" and gid != TIMELINE):
            return
        for table in self.query("#threads"):
            for mid, m in self.messages.items():
                try:
                    table.update_cell(mid, "date", ago(m.date))
                except Exception:  # noqa: BLE001 - a row gone since: nothing to keep fresh
                    pass

    def _render_threads(self) -> None:
        gid = self.current_group
        s = self.session
        mine, patterns = s.my_message_ids(), s._mention_patterns()
        shown = self.view_of(gid) if gid else "threads"
        feed = shown == "feed"
        page_of: dict[str, str] = {}
        if shown == "pages":                     # a site: one row a page, home first (0035, 5.2)
            site = s.site(gid)
            rows = [(p["current"], 0) for p in site["pages"] if p["current"] is not None]
            page_of = {p["current"].message_id: p["path"] for p in site["pages"] if p["current"]}
            home = site["home"]
        else:                                    # the same rows in every client (#139)
            rows = (s.feed_rows(gid) if feed else s.threads(gid)) if gid else []
        self._scores = {}
        if (not feed or gid == TIMELINE) and shown not in ("chat", "pages"):   # your rules (UN-RFC 0051)
            rows, self._scores = self.scored_rows(gid, rows)
        # comments folded in a feed (#34, UN-RFC 0034 4.4); ``rows`` stays every message
        shown_rows = self._fold_comments(rows) if feed and gid != TIMELINE else rows
        older = False                     # a large group: its newest only, older on Enter (#86)
        if gid and shown != "pages":
            shown_rows, older = newest_rows(shown_rows, self._shown.get(gid, SHOWN_FIRST),
                                            chat=shown == "chat")
        table = self.query_one("#threads", DataTable)
        keep = self.current_message.message_id if self.current_message else None
        table.clear()
        self.messages = {}
        pins = self._pins_here(gid)
        pinned = {p["id"] for p in pins}
        by_id = {m.message_id: m for m, _ in rows}
        if pins and self.view_of(gid) != "chat":
            self._pinned_section(table, gid, pins, by_id)
        counted: dict = {}                              # reactions, once per group (0048)
        older_row = (" ", Text(("    ↑" if shown == "chat" else "    ↓") + " View older " + ("lines" if shown == "chat" else "entries" if feed else "threads")
                               + "  (Enter)", style="dim italic"), "", "")
        if older and shown == "chat":                    # a chat's older lines are above it
            table.add_row(*older_row, key=OLDER)
        for m, depth in shown_rows:
            if m == FOLDED:                         # "View N more comments" (#34)
                entry, hidden = depth
                table.add_row(" ", Text(f"    ↳ View {hidden} more comment{'s' if hidden != 1 else ''}"
                                        f"  (Enter: {COMMENT_PAGE} more)", style="dim italic"),
                              "", "", key=FOLDED + entry)
                continue
            share_line = self.share_row(m)            # a plain share (UN-RFC 0060 5.2, 5.4)
            if share_line == "":                      # hidden here, or its original gone
                continue
            self.messages[m.message_id] = m
            flag = "●" if not s.is_read(m) else " "
            title = m.subject or "(no subject)"
            if m.kind == KIND_CHAT and m.readable:     # a chat line among posts: its first line
                first = (m.body.strip().split("\n", 1)[0] if m.readable else "") or "…"
                title = "» " + first[:60] + ("…" if len(first) > 60 else "")
            if feed and depth:                          # a comment: who and what, under its entry
                first = (m.body.strip().split("\n", 1)[0] if m.readable else "") or "…"
                title = first[:70] + ("…" if len(first) > 70 else "")
                subject = "  " * depth + "↳ " + title
            else:
                subject = ("  " * (depth - 1) + "└ " if depth else "") + title
            if share_line:
                subject = share_line
            if getattr(m, "reported", None):            # hidden by a report: never its subject (0045)
                subject = ("  " * (depth - 1) + "└ " if depth else "") + f"{HIDDEN_MARK} {reported_text(m)}"
            elif self.hidden_text(m):                    # a warning you hide: a quiet line (0053)
                subject = ("  " * (depth - 1) + "└ " if depth else "") + self.hidden_text(m)
            if m.message_id in page_of:                 # a page: its title and its path
                path = page_of[m.message_id]
                subject = ("⌂ " if path == home else "  ") + (m.subject or path) + f"   /{path}"
            if m.edited:
                subject += "  (edited)"
            notice = s.is_notice(m)                      # UN-RFC 0032: names you elsewhere
            if m.private and not notice:
                subject = f"{ICONS['inbox']} " + subject
            elif m.encrypted and m.readable:
                subject = f"{ICONS['closed']} " + subject
            if m.message_id in pinned:
                subject = f"{PIN_MARK} " + subject           # in its place too (UN-RFC 0033, 7.2)
            why = s.for_me(m, mine, patterns)
            if why:
                subject = (REPLY_MARK if why == "reply" else MENTION_MARK) + " " + subject
            if gid == FOR_YOU:
                subject += (f"  ({s.group_label(m.mention_group)}, not followed)" if notice
                            else f"  ({s.group_label(m.group)})")
            elif gid == TIMELINE:
                subject += f"  ({s.group_label(m.group)})"
            date = (ago(m.date) if feed else                # how long ago, in feeds (#34)
                    m.date.astimezone().strftime("%d %b %H:%M") if m.date else "")
            stripe = None if getattr(m, "reported", None) else self.warning_stripe(m)   # 0053
            line = Text.assemble(stripe, " ", subject) if stripe is not None else Text(subject)
            if self.hidden_text(m) and not getattr(m, "reported", None):
                line.stylize("dim italic")
            if getattr(m, "origin_network", ""):                 # UN-RFC 0049 section 5.1
                line.append(f"  {ORIGIN_MARK} {network_name(m.origin_network)}", style="dim italic")
            liked = self._reactions_line(m, counted)
            if liked:
                line.append("   " + liked, style="dim")
            res = self._scores.get(m.message_id)
            if res is not None and "quiet" in res.actions:    # [foryou]: listed, not counted
                line.append("  · quiet", style="dim italic")
            if res is not None:                              # your rules: how it is shown
                if "highlight" in res.actions:
                    line.stylize("bold reverse")
                elif "dim" in res.actions:
                    line.stylize("dim")
                folded_n = getattr(self, "_folded", {}).get(m.message_id)
                if folded_n:
                    line.append(f"   ▸ {folded_n} folded", style="dim italic")
                line.append(f"   {res.score:+d}", style="dim")
            table.add_row(flag, line, Text(self._who(m)), date, key=m.message_id)
        if older and shown != "chat":                    # below the threads or entries (#86)
            table.add_row(*older_row, key=OLDER)
        self._render_title()
        # the rows are fresh objects; an open read screen follows them, so it
        # shows an edited post and steps n/p from the right place (#137)
        for screen in self.screen_stack:
            if isinstance(screen, ReadScreen):
                fresh = self.messages.get(screen.msg.message_id)
                if fresh is not None and fresh is not screen.msg:
                    screen.show(fresh, keep_place=True)
        if gid == FOR_YOU and self.messages:            # shown in For you: seen (0051 5.5)
            newest = max((m.date for m in self.messages.values() if m.date), default=None)
            if newest is not None:
                s.mark_seen(FOR_YOU, newest)
        if self._scores and gid not in (FOR_YOU, TIMELINE) and not gid.startswith(CONTACT):
            # seen only while your rules are on: only they use it (UN-RFC 0044 4.5)
            newest = max((m.date for m, _ in rows if m.date), default=None)
            if newest is not None:                   # shown on the screen: seen (UN-RFC 0044 4.5)
                s.mark_seen(gid, newest)
        mode = self.view_of(gid)
        self._apply_view(mode)
        self._render_chat_pins(gid if mode == "chat" else None, pins, by_id)
        self._update_chat_input(gid)
        if mode == "chat":
            chron = [m for m, _ in rows] if gid and gid.startswith(CONTACT) \
                else sorted((m for m, _ in rows), key=lambda m: m.number)
            self._render_chat(chron)
            return
        target = getattr(self, "_open_at", None)          # an address that was opened (#357)
        if target is not None and gid:
            if isinstance(target, tuple):                # a page, by its path
                keep = next((k for k, m in self.messages.items() if m.page == target[1]), keep)
            elif target in self.messages:
                keep = target
            if keep in self.messages:
                self._open_at = None
        if keep in self.messages:
            table.move_cursor(row=table.get_row_index(keep))
        elif gid and gid.startswith(CONTACT) and rows:
            table.move_cursor(row=len(rows) - 1)                  # newest at the bottom
