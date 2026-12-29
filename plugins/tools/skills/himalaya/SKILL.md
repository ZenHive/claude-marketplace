---
name: himalaya
description: Himalaya CLI (email) — pre-authed for Proton/Gmail/Stalwart accounts via IMAP. Use when sending, reading, searching, moving, or exporting email via the himalaya CLI, or discovering/managing mail accounts and folders. Covers account/folder discovery, the query DSL (flags-before-query), the non-interactive template send flow, raw .eml export, and Gmail Trash rescue within the 30-day window.
allowed-tools: Read, Bash, Grep
---

<!-- Auto-synced from ~/.claude/includes/himalaya.md — do not edit manually -->

# Himalaya CLI (email)

**Epistles MCP first:** the global `epistles` MCP (`http://127.0.0.1:47821/mcp`) is the default for interactive email search/reading/triage, GUI compose drafts (`create_draft` never sends), calendar events, and tasks across its enabled accounts. It requires the Epistles GUI running; search is a local-DB substring match (max 50 hits) and excludes PGP/S/MIME and `inetpeopleholding`.
**`himalaya` stays required** for headless/scripted work, sending, attachments, delete/move/mailbox ops, Sieve/vacation, raw RFC822/Message-IDs, PGP/S/MIME, and `inetpeopleholding`.

Himalaya is installed and pre-authed for all mail accounts (Proton via local Bridge, Gmail, Stalwart). Config: `~/.config/himalaya/config.toml`. **Installed CLI: v3.0.0** (since 2026-12-09), a local build of Arch's extra-testing PKGBUILD (`/src/upstream/build/himalaya-3.0.0`); the repo package replaces it once `extra` has 3.0.0 or newer. Repo 2.2.1 has a different search grammar and does not date-sort JMAP listings. All 8 accounts verified on v3 2026-12-07.

**Guardrails (always-on):** confirm with the user before sending or bulk deleting/moving; cite exact message IDs when acting; after ANY send error, check the Sent folder BEFORE retrying (duplicate-send risk).

## Accounts & mailboxes

- `himalaya account list` to discover; **always pass `-a "<account>"`** when acting. Use `himalaya --json account list` and inspect `.accounts[].name` and `.accounts[].backends`.

- ⚠️ **`inetpeople.net` lives on Stalwart — `-a "inetpeople stalwart"`.** The old `inetpeople proton` account was REMOVED from the config on 2026-08-18 (backup: `config.toml.bak-20260818`) after a send through it failed silently — no Bridge submit, no Sent copy — while its mailbox still looked alive (it kept receiving some mail and its Sent folder mirrors the migrated history). The Proton mailbox still exists server-side; reach it via Apple Mail / Bridge, not himalaya. **Sender address is `efries@inetpeople.net`**; `e.fu@inetpeople.net` is a receive-only alias and Stalwart rejects it at MAIL FROM (`501 5.5.4 You are not allowed to send from this address`) — reply to mail addressed to `e.fu@` from `efries@`.
- Mailbox flag is **`-m/--mailbox`** (v1's `-f` on list/read is gone). Names resolve case-insensitively through the per-account `[mailbox.alias]` map first; all accounts have `inbox`/`sent`/`drafts`/`trash` aliases configured, so `-m trash` works everywhere. Raw names still work: Gmail per locale (`[Google Mail]/All Mail` on ernesto.fries2, `[Gmail]/...` on inetpeopleholding), Stalwart `Sent Items`/`Deleted Items`, Bridge `Sent`/`Trash`.
- `himalaya --json mailbox list` returns `.mailboxes[]` with id, name, role; `total`/`unread` are `null` on every backend (counts: see JMAP section).

- **Whole-thread work: search All Mail**, not INBOX/Sent — Sent misses received mail and vice versa.
- IDs are per-mailbox IMAP ids: the same message has DIFFERENT ids in different mailboxes, and a move assigns a new id in the destination. JMAP ids (Stalwart accounts) are different again and backend-specific (see "JMAP for Stalwart mailboxes").

## Listing & searching

- List with `envelope list`. Search with field:value terms, quoted phrases, implicit AND, or explicit `or` and `not`. Address fields accept names, addresses or @domain. Matching depends on the backend.
- Example: `himalaya --json -a "deltahedge stalwart" envelope search -m inbox -s 1 'subject:invoice'`. Other filters include `is:unread` and `date:2026-11..` (also `today`, `3d`, `2w`, `1mo`).
- `envelope list` is newest-first; `envelope search` returns the backend's order unless you pass `--sort newest-first`.
- The v2 form `after 2026-12-01 order by date desc` exits 0 with no results (read as full-text words). Silent, so check the syntax when a search comes back empty.
- A wide `date:` range on a large Stalwart inbox (inetpeople, `date:2026-10..`) fails with `JMAP requestTooLarge`; narrow it to a week or two.
- Read results from `.envelopes[]`. Sender and recipient fields are arrays. Check the exit status and `.errors`; partial results can accompany exit 3. Use the page size and pagination options for longer listings.

## Reading & exporting

- `himalaya message read -m <mailbox> <id>`; `--raw` for the full RFC822 source. **v1's `--preview` and `-H <header>` are gone** — fetch `--raw` and parse headers locally.
- Raw export to file: `message read --raw` redirected, or `attachment` subcommands for parts.

## Sending (non-interactive)

- Supply raw RFC 5322 mail with a Date header via stdin or a file. No account sets `message.send.save-copy` (the config-header comment calling it "gone" is a stale v2 note — v3 honors it). Per-send: `--save <mailbox>` / `--no-save`.
- ⚠️ **JMAP accounts: NEVER pass `--save`.** The JMAP send itself files the submitted email into Sent (Email/import into Drafts → EmailSubmission → moved to Sent); `--save sent` appends a second, identical copy. Verified 2026-11-27 on `deltahedge stalwart`: one delivery (`250 2.1.5`), two Sent rows with the same blob; the run without `--save` produced exactly one. JMAP send goes over HTTPS 443 — the Starlink 465 block below does not apply.
- ⚠️ **On JMAP, `message send` reports `"saved": false` even though the Sent copy exists** — the field covers only a himalaya-side append, not the server's filing. Do NOT react to it with `--save`. Verify instead: `envelope search -m sent 'subject:<tag>'` (expect exactly one) and `jmap submission query` (`deliveryStatus` → `delivered: yes`, `250 2.1.5`). Verified 2026-11-30 on pulau-indah, tapakly, inetpeople and anya: each send delivered, one Sent copy, Drafts empty.
- **All Stalwart accounts are JMAP now → no `--save`.** `--save sent` applies only if a Stalwart account is pinned to `-b smtp` or has no `jmap.*` block (then pass it for a Sent copy). **Gmail and Proton**: never `--save` — both auto-file server-side.
- v2 field observations: missing Date caused APPEND rejection, and an explicit Proton append produced duplicate Sent entries. On v3, verify delivery before retrying any send error.

### Historical delivery checks (v2)

- **Ground truth for "did it go out", in order of strength:** the server delivery log — for Stalwart, `ssh root@mail.deltahedge.io` and grep `/var/log/stalwart/stalwart.<date>` for `delivery.delivered` / `queue.` events, a `250` per recipient being proof. **Proton Bridge does NOT log SMTP** (`logSMTP="false"` in `~/.local/share/protonmail/bridge-v3/logs/*_bri_*.log`), so there the Sent folder IS the signal: because Proton auto-saves every real send, an absent Sent copy is genuine evidence nothing left. Allow ~60s for Bridge sync before concluding. When still unsure, replay the exact failure to a self address rather than retrying at a real recipient.
- **A missing Sent-folder copy does NOT mean a send failed.** Apple Mail files sent copies by thread association, not From address — check the OTHER accounts' Sent folders (esp. `fries.pm proton`) before advising a resend.
- Proton Bridge SMTP (1025) is implicit TLS with a self-signed cert — himalaya v1 could not send through Bridge; v2 with an implicit-TLS `smtps://127.0.0.1:1025` **worked (verified 2026-08-10: send from `fries.pm proton` with From-alias ernesto@fries.fr, delivered + Sent copy)**. Two setup traps hit on first use: the account's `-smtp` keyring entry didn't exist (Bridge uses ONE password for IMAP+SMTP — copy the `-imap` entry: `secret-tool lookup service 'himalaya-<acct>-imap' account '<acct>' | secret-tool store --label 'himalaya-<acct>-smtp' service 'himalaya-<acct>-smtp' account '<acct>'`), and the config had port 465 instead of Bridge's 1025. Bridge queues sends asynchronously — the Sent copy appears ~10–60s after "Message successfully sent"; a missing Sent copy right after sending is normal, not a failure.

## Moving / deleting / flags

- `himalaya message move -f <src> -t <dst> <id>...` — **`-t/--to` is a mandatory FLAG now**, no positional destination. Both resolve through `[mailbox.alias]`.
- Import editable drafts with `message add -m drafts -f draft`. An unflagged v2 import appeared read-only in Apple Mail.
- `message delete -m <mailbox> <id>` uses trash-first deletion. The v2 workflow permanently deleted inside Trash. Check the mailbox and IDs before acting.
- Apply or remove flags with `flag add|remove -m <mailbox> -f <flag> <id>`.

### Historical IMAP observations (v2)

- **Gmail Trash auto-deletes after 30 days** — rescue evidence promptly (`message move -f "[Gmail]/Trash" -t "[Gmail]/All Mail" <id>`), and refresh the local mbsync backup BEFORE bulk-trashing on Gmail.
- **Gmail bulk `message move` can report failure after succeeding** (empty error, moves executed server-side — observed 2026-07-31, ~60 messages across 3 batches). Verify by re-searching source and destination before retrying a "failed" batch.
- Mass operations: IMAP via himalaya or a script beats webmail. Confirm with the user first.

## JMAP for Stalwart mailboxes

Himalaya includes native JMAP commands for mailboxes, emails, threads, identities, submission, vacation responses and raw requests. See `himalaya jmap --help`. Each of the eight configured accounts has IMAP and SMTP. Native JMAP operations require a JMAP configuration block for the selected account.

**JMAP-enabled accounts (2026-11-27): all five Stalwart accounts** (`deltahedge`, `pulau-indah`, `tapakly`, `inetpeople`, `anya pulau-indah`; each `jmap.server = "https://mail.deltahedge.io/jmap/session"`, basic auth, password via the existing `himalaya-<account>-imap` keyring entry; IMAP/SMTP blocks remain; config backup `config.toml.bak-20261127-jmap-all`). Gmail and Proton stay IMAP/SMTP. Verified first on `deltahedge stalwart` (then on all five: counts match IMAP), read-only, against `-b imap` on the same account:

- **`-b auto` picks JMAP** when an account has a `jmap.*` block; `-b imap` still works. Mailbox, envelope and search counts match; `--raw` export is byte-identical (sha256) across backends.
- **IDs are backend-specific**: JMAP ids look like `zaaaaagj`, IMAP ids like `110` for the same message. IDs from an earlier IMAP run are invalid once auto resolves to JMAP — pin `-b` when reusing ids.
- Aliases (`inbox`/`sent`/`trash`) resolve against JMAP mailbox names (`Inbox`, `Sent Items`, …) and roles.
- `from:@domain` search matches the address on JMAP (unlike the v2 IMAP display-name trap).
- `message read` via JMAP does **not** set `$seen`.
- Unified `mailbox list` returns `total`/`unread` as `null`; for counts use `himalaya --json -a <acct> jmap mailbox query` (`.mailboxes[] | .totalEmails, .unreadEmails, .role`).
- `jmap email delete` is Email/set **destroy** (permanent). For trash-first use unified `message delete -m <mailbox> <id>` (returns `"action":"moved-to-trash"`).
- `jmap submission query` shows per-recipient `deliveryStatus` with the SMTP reply — a direct "did it go out" check, no log grep needed.
- `jmap query '<json>'` takes a raw method-calls array and injects `accountId` into calls that name none. `jmap request <file|json|->` takes a full request object.

## SMTP is permanently on 587 STARTTLS — Starlink Indonesia blocks 465 outbound

**Config state since 2026-09-22: every remote SMTP account uses port 587 + STARTTLS.** Five Stalwart accounts (`pulau-indah`, `deltahedge`, `tapakly`, `inetpeople`, `anya pulau-indah`) on `smtp.server = "smtp://mail.deltahedge.io:587"`, both Gmail accounts (`ernesto.fries2 gmail`, `inetpeopleholding gmail`) on `smtp.server = "smtp://smtp.gmail.com:587"` — each with `smtp.starttls = true` (the key is `starttls`, not `encryption`). **Proton Bridge is the one exception and must stay as it is**: `smtp://127.0.0.1:1025` with `smtp.starttls = true` (IMAP `imap://127.0.0.1:1143`, starttls), loopback — no upstream filter can touch it. Backups of the 465-era config: `config.toml.bak-20260922-smtp587` (Stalwart), `config.toml.bak-*-gmail587` (Gmail). **Do NOT build a temp config for this any more** — that was the 2026-09-06 workaround and it is obsolete.

**Why — it is a regulatory block, not a spam measure and not a server fault.** This network egresses through `AS45700 PT Starlink Services Indonesia` (Lombok dish, exit Surabaya). Starlink blocks TCP 25 globally as an anti-spam policy, and per its own support article is **required by Indonesian regulation to block TCP 465**, naming 587 as the workaround. That explains the otherwise arbitrary shape: 465 and 587 are equally capable submission ports, so no spam-motivated filter would take one and leave the other. Source: <https://starlink.com/support/article/c3caacdf-1c1f-98db-b821-bbb36ca9d89b> (JS-rendered — `curl` returns an empty SPA shell; read it in a browser or via a search index).

Measured 2026-09-22 with `nc -4 -z -w 8`, plus an `openssl s_client -starttls smtp` handshake on the 587 paths (two implementations, because a single probe tool that reports "closed" is exactly the kind of detector that lies):

| host:port | from Lombok (Starlink) |
|---|---|
| `mail.deltahedge.io:587` | open |
| `mail.deltahedge.io:465` | **timeout/drop** |
| `mail.deltahedge.io:993` | open |
| `mail.deltahedge.io:443` | open |
| `mail.deltahedge.io:25` | timeout |
| `smtp.gmail.com:587` | open |
| `smtp.gmail.com:465` | **timeout/drop** |
| `smtp.gmail.com:993` | open |

A 2026-09-22 control from another network (a mac mini in KL, not this machine) showed 465 answering fine, which rules out the server. The block is purely destination-independent and port-based — Gmail's 465 dies exactly like ours.

⚠️ **Correction to an earlier note in this file: Gmail is NOT blocked on both ports.** The claim that `smtp.gmail.com:587` also timed out was a **broken detector**, not a measurement: under zsh, `set -- $hp` does not word-split an unquoted variable, so `nc` received an empty port argument and *every* host read as timeout — including `mail.deltahedge.io:443`, over which that same session was actively working. Third instance of this class (see the `LC_ALL=C`/`tr` and `awk`-on-ANSI cases): **a detector that indicts everything is indicting itself.** Sanity-check any port sweep against a port you know is open.

**The failure signature, and why the Sent folder lies about it** (observed twice, most recently 2026-09-22 03:33:43Z): `message send` hangs up to ~4 min and dies with `connect mail.deltahedge.io:465 … Operation timed out (os error 110 on Linux)`. **Nothing is sent on a connect timeout — a resend is safe.** But with `--save sent` himalaya appends the Sent copy over IMAP *before* the SMTP submit, so a message sits in Sent Items having never left. An agent seeing the Sent copy will report "saved but not sent" — believe the *log*, not the folder.

**Ground truth, per message:** grep the server log for the recipient, not for a generic queue word. On `mail.deltahedge.io`, `/var/log/stalwart/stalwart.<date>`:

```bash
ssh root@mail.deltahedge.io \
  'sed -e "s/\x1b\[[0-9;]*m//g" /var/log/stalwart/stalwart.$(date -u +%F) \
   | grep -E "<recipient>" | grep -E "delivery.delivered|queue.authenticated-message-queued"'
```

Two traps, both hit on 2026-09-22:
- **The log is ANSI-colored.** `awk '$1 >= "<timestamp>"'` silently matches nothing because `$1` starts with an escape sequence, and every count comes back `0` — which reads as "nothing happened" instead of "my filter is broken". Pipe through `sed -e 's/\x1b\[[0-9;]*m//g'` first.
- **The submission event is `queue.authenticated-message-queued`**, not `queue.queued`. Grepping the latter returns 0 hits on a server that queued the message fine, and invites the conclusion that a successfully sent mail was lost.
