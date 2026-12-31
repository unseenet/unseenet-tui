# Changelog

All notable changes to unseenet-tui are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow the
[Unseenet conventions](https://github.com/unseenet/.github/blob/main/CONVENTIONS.md#versions).

## [Unreleased]

### Added

- **Announced nodes and a group's coverage** (unseenet/unseenet#863, UN-RFC 0055). *Your nodes*
  (o) has *Announced ...*: the nodes that announced themselves, each with its own name, what
  it says it carries and whether it was checked; *Check* asks it, and only a checked node
  can be added. A node's details say what it carries in its own words, a group's info how
  many announced nodes carry it, and a group none of your nodes carries says so once when
  you open it. When the core moves you to another node, the client says which one, by
  name. The sentences are the core's (unseenet 0.8).

- **Councils, in people's words** (#122, unseenet/unseenet#928). *Councils* at the end of the
  group list (C, or the command palette) shows the councils that keep the network's names and
  lists, with the open hearings counted, now that their own groups have left the group
  list. A council shows what it keeps, who is in it, what is being decided - with how many
  objections would extend or stop it, and who objected and why - what was decided and what
  happened, what the members measured and who wants to join. Anybody may object, after being
  told it is public; a key not ripened enough is told why. Members sponsor shadows, step
  down and sign a draft they were given (*Sign a council draft*, shown in plain words
  first); the founder asks to admit a key. *Show raw* opens the articles themselves, and a
  !group reference to a council opens it. Every sentence is the core's (unseenet 0.8), the
  same as the graphical client's.

## [0.5.0] - 2026-11-02

Public name claims, on core 0.7. Needs unseenet 0.7 (`unseenet>=0.7,<0.8`): update the nodes first.

### Changed

- Runs on core 0.7 (`unseenet>=0.7,<0.8`): announced nodes, councils and servers that update themselves.

- The docs name the starter groups as unseenet 0.6.9 has them: `test.unseenet`,
  `demo.unseenet.feed` and `demo.unseenet.site` (unseenet#821).

### Added

- **Public name claims** (#114, UN-RFC 0054 section 8): where the registrar is a
  council, claims are public and go out in two steps. Under @ the client says so before a claim,
  renewal, transfer or release is sent, and shows each public claim's state - waiting
  for its hour, sent, answered (issued, refused with the reason, released) or lapsed,
  to claim again.

## [0.4.1] - 2026-10-31

Needs unseenet 0.6.8 (`unseenet>=0.6.8,<0.7`).

### Changed

- **Sharing in the compose window** (UN-RFC 0060, as the graphical client): *Share with a
  comment*, *Share into a group* and *Send to* open the ordinary compose window - subject
  (if you like), text, files, language, tags - with the shared post as a card under your
  words, instead of a line to type in. *Share into a group* chooses the group with a filter
  first; *Send to* the person, with the person picker.

## [0.4.0] - 2026-10-30

Sharing (UN-RFC 0060). Needs unseenet 0.6.6 (`unseenet>=0.6.6,<0.7`), which shares; update the nodes first.

### Added

- **Sharing** (#110, UN-RFC 0060): b shares the selected entry of a feed into your feed;
  Ctrl+P has Share with a comment, Share into a group, Send to, Undo share and Open the
  shared post. A plain share is listed as `↻ Mette shared: <subject>` and read as the
  original, fetched through the core without holding up the view; a share with a comment
  has the original framed under it, "edited after it was shared" when it was; one whose
  original is gone is not listed. In the timeline each post once, "shared by Søren and
  Mette" - never a count. Ctrl+P to hide shares here or everywhere, and for share notices.

### Changed

- **Long comments cut in feeds** (#100, unseenet#781): beside a feed a long comment is cut
  by the core's rule with `… [more]`, its own words first; entries use the same core cut
  as every client. Enter shows either whole.

## [0.3.1] - 2026-10-30

A fix release on unseenet 0.6.5.

- **A post's own pictures before its link card** (unseenet#799, UN-RFC 0059 section 8): the
  read view lists a post's own files first and its card after them as the one line a chat
  shows, `↳ domain - title`.

## [0.3.0] - 2026-10-30

Needs unseenet 0.6.5 (`unseenet>=0.6.5,<0.7`), which makes the link cards; nodes need no update for it.

- **Link previews on chat lines**: a chat line with a link gets a small card, made quietly
  over Tor while the line is sent and shown as `↳ domain - title`, without the page's
  picture. Off with the other link previews (Ctrl+P).

- **Link previews** (#102, UN-RFC 0059; needs unseenet 0.6.5): a post with a link
  shows its card under the text - `┌ domain · site`, the title and description, "preview
  from the poster" - the domain taken from the link, and a warning when it may look like
  another address; a chat line one line `↳ domain - title`; the card's picture is among the
  files (f saves it), marked as the preview's. Before a post or a private post is sent, the
  first link that is not quoted gets a preview made over Tor, shown with "With preview" or
  "Without preview" (Esc). Ctrl+P: "Link previews on/off".

- The manual lists every group a new client starts with, not only the first four.
- **The QR code has the quiet zone the standard asks for** (unseenet-gui#247): four modules
  of white around it, not two, so a phone finds it on a dark terminal too.

## [0.2.0] - 2026-10-29

**On unseenet 0.6 (`unseenet>=0.6,<0.7`): update the nodes first.** Feeds you can live in,
your own rules, tags and content warnings, spam reports and labels you choose to follow,
team inboxes, comments with an entry's own time and *Close comments*, copying your
identity to another device and recovery words, and level 4 by choice - as in the
graphical client.

- **Mark all read** (unseenet#625): a palette command (Ctrl+P) that catches up a whole
  group at once, through the core's `mark_group_read`. Needs unseenet 0.6.

- **Level 4 by choice** (#93, unseenet#740, as the GUI): *Ripen to level 4* in the
  palette (Ctrl+P) says what it costs - weeks of one core while the client is open, at
  this machine's speed - and what it gives - about a quarter of the work for each post -
  before it starts; *Ripen to level 3* stops there again, keeping what was done. The
  title shows the target and the time left ("key level 3 -> 4, about 12 days left").
  This device's choice, kept with the key. Needs unseenet 0.6.
- **How long threads take comments, and closing comments on one thread** (#90,
  unseenet#732, UN-RFC 0030): a new thread can have its own time for comments - as the
  group, none, a day, a week or a month, never longer than the group's. *Close or open
  comments* in the palette (Ctrl+P) closes them on the selected thread with an optional
  note, or opens them again, for its author, the owner and moderators. The thread's head
  says why it takes no comments, with a close's note, and "Comments close in 5 hours"
  once less than a day is left. Create group and Edit group take the days for comments
  or replies in open, moderated and closed groups too, not only channels. Needs
  unseenet 0.6.

- **A group's charter** (#87, unseenet#726): what a group's owner writes about the group
  is now called its *charter* everywhere - "? charter" in the title, *Charter* in group
  info, Create group and Edit group, and the first-time display. *Rules* means only your
  own rules, which the client applies. Needs the core with `charter` (unseenet#727).

- **New screenshots and demo** (#71): the recording goes through the timeline, a discussion,
  a reply, Private chats and the person picker; new screenshots of a feed, the timeline,
  Private chats and the picker, and the guide tells about feeds, People you follow and the
  timeline. The docs tools work again (their test node asked new keys to ripen).
- **Group list order as in the GUI**: For you, Timeline, your feed and site, then Your
  contacts, Private posts and Private chats (#73).
- **People you follow, by person** (as the GUI, #76, unseenet#706): following someone puts
  their feed and site together under their name in *People you follow*, sorted by name -
  one row when they have only one - instead of `feed` and `site` folders.
- **Your contacts, Private posts and Private chats alike** (as the GUI, #73): three fixed
  items at the top in that order, at most three unread chats under Private chats, and **a
  person picker** for `m` and *Chat with someone* instead of typing a name or key: Chat |
  Post (Tab), find or paste a key, recent people first - Chat opens the chat itself.
- **Room to write a post, as the GUI** (#74, gui#203): Ctrl+E gives the text nearly all the
  room (remembered with your identity); content warnings behind one *⚠ Content warning*
  button / Ctrl+W, the chosen ones named on it; Ctrl+B bold and Ctrl+Q quote; language,
  tags and warnings on one row; a short footer with the keys.
- **Fixed:** the composer's *Send* button inserted a read-more line instead of sending
  (since #68); Ctrl+S was not affected.
- **A node that does not answer is said plainly** (#70, unseenet#704): the other nodes'
  groups are shown at once, the status line names the node that is not answering yet, and
  its groups come into the list when it answers.
- **Feeds as in the GUI** (#34): times say how long ago in feeds and the timeline (*now*,
  *5 min*, *Yesterday 14:20*, … - the core's words, kept true every minute), a long entry
  beside the list is cut with *… more* - at the author's read-more line when there is one -
  and Enter shows it whole; comments are folded to the newest one and your own talks, with
  *View N more* (20 at a time) and Ctrl+P *Which comments* (newest, where you wrote, what
  names you).

- **Read more** (#52, UN-RFC 0031 3.2.1): Ctrl+R while writing a post, or Ctrl+P *Insert read
  more*, puts the line of three dots where a feed cuts the post for "… more"; a post shown
  whole leaves the line out (the core's rendering).

- **A heading that is the group** (as the GUI, #35): `unseenet` with `.chat` and `.help` under
  it is one row that opens the group, and Space folds what is under it; headings lose `.*`.
  Enter on a plain folder folds it, as before.

- **Private chats as a fixed item** (asked for by the maintainer, #39): `» Private chats (N)`
  at the top under *Private posts*, with only the chats with unread lines under it (at most
  five, then *Show all*); selecting it, or Ctrl+P *Private chats*, opens the full list -
  find, Contacts, + New chat, closed chats last. The `Chats` folder among the groups is gone.

- **What comes into the timeline** (asked for by the maintainer, #64, UN-RFC 0034 6.2):
  Ctrl+P *Add to timeline / take out of timeline* for the group shown, a `•` on the groups in
  it in the list and its title line, and the Timeline counts groups, not only feeds.
  *Leave group* instead of *Unsubscribe from group*.

- **Choosing a language from a list** (asked for by the maintainer): the *Language* field and
  *Write in … here* are lists of the languages by code and own name (the core's list,
  unseenet#694) - the suggestion and the group's first - and None.

- **The language from your text** (unseenet#686): at a pause in writing, the *Language* field
  takes what the core tells from the text, until you change it yourself; a reply starts
  from the post it answers. *Write in … here* is now a choice for your chat lines and
  comments in the group that wins over the suggestion (unseenet#692).

- **Languages where they belong** (unseenet#671): the *Language* field under the text -
  chosen after writing; *Write in … here* in the palette sets the language of your chat
  lines and comments in a group, remembered for it.

- **Proven from an older key** (unseenet#684, UN-RFC 0049 7.3): *proven from the key …* by a
  post's origin, only when its proof holds.

- **The language of what you write** (#57, unseenet#671): a *Language* field in the compose
  window, filled with what the core suggests and saying why - what you wrote in here
  last, the group's, or your profile's; what you choose is remembered for the group.
  Chat lines get the suggestion by themselves. The reader shows a post's language only
  where it differs from its group's. *Edit group* and *About*: the group's languages.

- **For you and Show all** (#36, unseenet#629): *Show all here, for now* in the palette shows
  the group, the timeline or For you without your rules - the title says *your rules are
  paused* - never saved, ended when you leave. For you says what it is, counts only what
  is new, marks what you have seen, and an entry your `[foryou]` rules quiet says *quiet*.

- **Everything with a tag** (unseenet#672): `t` on a post, or *Everything with a tag* in
  the palette, shows every post with it in your groups and feeds, newest first.
- **Who reads on this device** (unseenet#674, UN-RFC 0053 6.1): an age guide in the
  palette sets what is blurred and hidden; nothing of the answer is kept, and it says it
  covers only what is marked.

- **Tags and content warnings** (#50, UN-RFC 0052, 0053): `▌spoiler` in the warning's own
  colour before the subject in the threads list and over it in the reader, with who set
  it; a post you chose to blur shows *Ctrl+P: Show anyway* in place of its text, one you
  chose to hide is a quiet line `⊘ Hidden: gore, from …` - never silently, never your
  own or your contacts'; a rule's `blur` the same. Tags and topics in a grey line under
  the text. A tags field when writing (`#words` in the text count too). *Content
  warnings and labels* in the palette; the group's tags in *Edit group* and *About*.

- **`!` for groups** (unseenet#666): `!dk.snak` names a group, and `!` on a post goes to
  it (was `#`); `#word` in what you write is a tag now.

- **Report reasons from the core's one list** (unseenet#659): *Threats or harassment*
  is `harassment`, readers can report *Phishing* and *Malware*.

- **Steadier tests** (#29): every click waits until its widget is laid out
  (`tuihelp.click`), and a widget read or set right after its dialog appeared waits
  for it to be drawn - on CI's slow Windows runners it often was not yet, and tests
  failed now and then. Also the page preview and the profile's Follow button.

- **Publishing a spam report says so**: the issuer's postage can take minutes; the
  status line says *Publishing …* until it is done. The manual's *Reporting a post*
  is now a whole section: hidden posts, issuers, reports that reach you, becoming an
  issuer, team inboxes.

- **Publish as the issuer beside you** (unseenet#654): *Publish a spam report* works
  with an issuer beside your own identity in the vault, and says as whom.

- **A report sent to you says what to do** (unseenet#650): *Ctrl+P Open reported post*,
  and for an issuer *Publish a spam report*; becoming an issuer asks where reports
  sent to you land - your inbox or a team inbox you read.

- **Report from a chat too** (asked for by the maintainer): in a chat, where no line is
  selected, *Report post* lets you choose the line, newest by others first; a
  group's *?* says how to report there and who acts on it.

- **PDFs in private posts and reports** (unseenet#637): every inbox takes PDFs now;
  the report window says *Screenshots or PDFs*, and saving a PDF warns that it can
  carry harmful content no node could check. PDFs are never shown in the terminal.

- **Team inboxes** (#13, unseenet#341, UN-RFC 0047), as in the graphical client: the
  post that adds you as a reader says *Ctrl+P: Read this inbox with the team*; a
  team inbox is listed under its name; `r` there answers as the team - "Reply as
  Unseenet (operator)" - without your signature; a message on an inbox's behalf
  shows the team, verified or not, never the person. A removed reader is told in
  the title, with *Forget this team inbox*. The owner has *Who reads this inbox*:
  untick to remove, add by key, the team's name.

- **Spam reports** (#11, unseenet#122, UN-RFC 0045), as in the graphical client: a
  post hidden by a report keeps its place and says so - *⊘ Hidden by Spamjægeren:
  spam* in the list, the reader and the chat, the count in the group's title - with
  *Show anyway* and *Stop following this report issuer* in the palette; never your
  own or a contact's. *Spam reports* in the palette: the issuers that hide posts for
  you (those your hierarchies name, on or off) and following one by its key. As an
  issuer: *Become a spam report issuer*, and *Publish a spam report* on a post or on
  a report sent to you (also its author, for up to a year).
- **A report window that is one** (as unseenet-gui#70): the post in short, what is
  wrong as a choice, who gets it, a real field for the note in Markdown, and
  screenshots by path, sent encrypted to each receiver.

- **The palette says what waits for the network**: while Unseenet is not
  connected yet, what needs it says *Waiting for the network* in the palette and,
  chosen, says so instead of failing - ready by itself once connected. What works
  offline (your rules, nodes, contacts, settings, writing) is as always. *Take
  back your shared profile* says "your" too.

- **Help in the rules editor** (unseenet#615): *Help* (or F1) shows the language
  in short - the core's, the same in every client.
- **"Your", as the client speaks to you**: *Your feed*, *Your site*, *Start your
  feed*, *Export your data*, *Show your key*, *Share your profile* - matching *For
  you* beside them; "my" stays only in your own words (*Use my rules*). The rule is
  in the core's *Write a client*.

- **Your own rules** (unseenet#615, UN-RFC 0051): *Your rules* in the palette -
  an editor checked as you type (the line and what is wrong), a suggestion shown
  when you have none (yours only if you save it), and *Use my rules* to turn them
  off and keep them. With rules, a group's threads and the timeline come as they
  say: hidden posts left out, folded ones with *▸ N folded*, dimmed and
  highlighted ones, and each row's score; *Why is this post here?*; *Watch*,
  *Ignore* and neither for a thread. Without rules the lists are as before.
  While your rules are on, what is shown is marked seen.

- **Emoji** (#6), as the graphical client has them: typing `:ta` in the chat
  box or a post offers up to 8 shortcodes under it (Tab or Enter takes one, Up and
  Down choose, Esc closes; Enter does not send while they are shown), and *Insert
  emoji* in the palette picks one by name or category. Both insert the
  `:shortcode:`, on the core's `find_emoji`.

- **Search engines and your site** (#5): a site's settings say whether search
  engines may index it (UN-RFC 0035 section 3), with the warning that their
  copies can outlive the pages - as in the graphical client.
- **Publish a folder as a site** (#19, on unseenet#538): Ctrl+P on a site you
  write in - the folder and whether pages no longer in it go, then what would be
  sent (+ ~ = - per page, and the changes made on the way), then Publish: only
  what changed is sent, with progress.

- **Docstrings** (#20, part 3): every public function and method of the
  terminal client says what it does (149 added), every file what belongs in it;
  `tests/test_docstrings.py` keeps it so, as the core's does. A Developers page
  with the map of the files.

- **UnseenetApp split into mixins by area** (#20, part 2): `app_groups.py`,
  `app_chat.py`, ... `app_pins.py`; `app.py` (547 lines) puts the class together.
  A pure move: the same 191 members.

- **app.py split by area** (#20, part 1): `helpers.py`, `screens.py` and
  `dialogs/` (base, setup, compose, people, groups, moderation, nodes); `app.py`
  keeps `UnseenetApp` and re-exports every moved name. A pure move: the same
  statements, each in one place.

- **Reactions in private chats and posts** (#9, on unseenet#513): the counts
  under private messages, `l` in a private chat (choosing among their lines) and
  on a private post, any emoji - where the core allows it, never on your own.

- **Export my data** (#14, on unseenet#577): Ctrl+P - your posts, comments,
  chat lines and pages as signed, their files, profile and groups, saved in
  Downloads; never your keys; private posts and chats only when chosen, and then
  the file encrypted with a passphrase typed twice.

- **Notifications** (#4): when something lands in For you - private messages,
  replies, mentions - from the core (`Session.notifications`): a desktop
  notification (OSC 9 / OSC 777) in terminals that show them, else the bell, and a
  line in the client. Asked once; it says only "N new in For you" unless you
  choose to show who and what (Ctrl+P); none for what is on screen; only while
  the client runs; never on the bootable client. The same setting as the GUI's.

- **Imported posts say where they were first published** (#3, UN-RFC 0049):
  `← Facebook` after the subject in threads and feeds, the whole "Imported from
  Facebook · originally 3 August 2026" on chat lines, and in the reader the
  time of posting with the origin as the poster's claim. Order, unread counts
  and For you come from the core.

**Needs the core's 0.6 functions** (unseenet#572, #573; tested against its main).

- **Recovery words** (#15, UN-RFC 0050 section 4): shown after a new identity
  is made, with a check of three words, and again with *Show recovery words*
  behind the passphrase; a reminder at most once a week until they are
  written down; *Save as file…* only on another disk than the vault and not in
  a cloud folder, never on the bootable client. *Restore from recovery words*
  at first start and in the palette, checking the words as they are typed,
  then listing the closed groups that did not come back and asking their
  owners to invite you again.
- **Copy to another device** (#15, UN-RFC 0050 section 3): choose identities and
  whether closed groups' keys go too, a QR code drawn in the terminal and the
  code with a countdown, then the two check words to confirm. *Get identity
  from another device* at first start and in the palette, by typed code.
- New dependency: `segno` (QR codes, pure Python).

## [0.1.0] - 2026-10-25

**For unseenet 0.5** (`unseenet>=0.5,<0.6`). The terminal client in its own
repository and package (unseenet#548), the same client that came with
unseenet 0.5 as `unseenet[tui]`, with its history.

- `pipx install unseenet-tui`, then `unseenet-tui` (needs Python 3.11+ and `tor`).
- `unseenet-tui --version` shows its own version and the core's.
- Its manual is still at [unseenet.org/client](https://unseenet.org/client/).
