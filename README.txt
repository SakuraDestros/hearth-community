HEARTH COMMUNITY 0.4
Windows source preview • 30 December 2026

Chat with a model you run locally. Start as Guest or make your own companion.
This source package includes no model, engine, account, preset character,
user database, telemetry or automatic cloud connection.

FIRST RUN

CHECK_PACKAGE.cmd checks the listed files, Python and Tcl before launch.
The inventory detects an incomplete extraction. Use a trusted release.

1. Extract the entire ZIP to a private writable folder. Use the Windows
   Python 3.11 or 3.12 distribution with Tk. Running from source requires
   no pip packages. Keep the launch console open while using the app.
2. Open TRY_PRACTICE.cmd. In Settings choose Connect. Check that the
   model is practice-only and the temporary practice banner is visible.
   Send two fictional messages, then try Stream reply as it arrives. The scripted
   responder counts earlier exchanges and reports whether extra context
   was present. No GPU is needed. Normal exit removes this workspace.
   A crash can leave temporary files.
3. Use Quit Hearth. If you want to bring a previous library forward, read
   RESTORE below before the first standard run.
4. Open RUN_HEARTH.cmd. The client starts on a random loopback port in
   your default browser. Use one active client. Reloading loses the
   session token. Relaunch the app if the session expires.
5. Start your chosen local server. Check the port in Settings, Connect
   and verify the model ID against the server console. Set the context
   window to the actual per-chat capacity. Begin with a short question.
   Ctrl+Enter sends. A stop disconnects the browser. The server can keep
   generating and a previous request may need to finish before retrying.
6. Quit Hearth ends the client. Closing just the tab can leave the helper
   running for about 30 minutes. Stop a separate server in its own console.

On the standard welcome screen, Try practice opens a separate temporary
session. Start a GGUF opens the Windows server controls. Connect to a
server shows the settings to check before connecting. To try the app
without creating a standard library, use TRY_PRACTICE.cmd directly.

READ A BRANCH

The line beneath the chat title shows the copy number, source and how
many turns were inherited. Each pair is labeled. A divider marks the
first new exchange. Reading Saved chats makes no model call. Both copies
can have the same time because they are saved together after the answer.

The preview flags repeated numbers and word pairs. An answer can repeat
an old detail even if its original exchange was omitted. Search the
outgoing messages for that detail. Search is local and excludes the
warnings. Review the replies and remove any pair you want to leave out.
Re-enter just the current fact in the new message. A missing literal
match cannot rule out paraphrases. No automatic editing takes place.

Stream reply as it arrives displays a local draft. First text is the
interval from the start of the completion call to the first nonblank
visible draft emitted by the parser. It excludes server discovery.
Total time includes the client round trip and, for a branch, saving.

BRANCH FROM A CONVERSATION

1. In practice, Connect and send "Water the basil on Friday." Wait for a
   complete reply. Send "The old key was on shelf 47." and wait again.
2. Type "The key is in bin 83. What happens on Friday?" Choose Branch...
   in the header. Expand any question to read both messages. Check Keep 1.
   Choose nothing for a fresh chat using the current workspace context.
3. Preview request. Check that Friday and bin 83 appear and shelf 47 is
   absent. Current instructions, selected notes and approved memories
   still apply. Look at all the text. An older reply might repeat something
   obsolete. A changed workspace revision warns about the entire chat.
4. Send and save branch. Practice should count one prior exchange. It is
   scripted and has no knowledge of the correct answer. Both the original
   and a new conversation should appear in Saved chats. Only included
   pairs and the new turn go into the branch. No facts are approved by it.
5. Turn on Stream reply as it arrives and repeat. Press Stop during the reply. Check
   that the same choices and draft return. Preview again to retry once
   the server finishes. Back with draft puts your text in the original
   composer and clears the selection. A normal Send there continues the
   open chat.

Preview requires a connected model but sends no request to it. If an
older selected exchange cannot fit, its number is listed before you send.
Changing the question or the selection requires a new preview. A changed
companion or model can require reopening the workspace and reconnecting.
When the completed answer reaches your browser, Hearth saves a separate
copy locally in plaintext. It also saves an unsaved original in the same
transaction. If the final save confirmation is lost, check Saved chats
before retrying. Practice data is temporary. A saved branch is independent
of the original. Deleting one leaves the other in place.

To branch to a different model, save any open chat, start a new chat and
connect to the destination. Choose a saved conversation in the same
workspace and select Branch from copy. Check the two model IDs and all
current instructions and notes in the preview. Open resumes a chat on its
original connection. The client cannot identify a model replaced under
the same ID.

WORKSPACES AND REMEMBERED INFORMATION

Guest uses no companion instructions or approved memories. It can still
save chats, notes and profiles. Choose + Companion to enter a name and
standing instructions. Each workspace has a separate list of saved items.
Changing workspace clears the conversation, draft, API key, connection,
temporary instructions and selected notes. Reconnect in the new workspace.
A workspace is an organizational boundary within one local user account.
Anyone with access to the app can switch workspaces.

Type a draft and use Context to see the messages planned for the next
regular send. This preview contacts only the local client. The client
assembles the selected companion instructions and current approved
summaries. It also adds selected notes and temporary instructions.
Without a model and a draft, Context shows the active additions only.

After a completed reply, Remember lets you choose one of your messages
(up to 2,000 characters) and edit an 800-character summary. Approval keeps
the entire selected message as evidence even if the chat is later deleted.
All active summaries accompany that companion's chats. There is a limit
of 32. Review or remove summaries if they occupy too much of the window.

Open an approved memory in Settings to inspect evidence, correct it or
delete it. A correction retains earlier versions. Only the current summary
goes into newly assembled context. Older transcripts can still repeat old
claims. A warning appears before using earlier history after a change.
Choose New chat to leave those turns out. Deleting a memory removes its
evidence and earlier versions from the active workspace. It cannot recall
text already present in other saved chats, backups or server logs.

Save copy keeps completed exchanges and their model settings. Save server
profile keeps connection settings. Neither action stores the API key,
temporary instructions or selected note list. Answers can repeat any text
the model received. A note must be opened and selected to join a chat.
Reopening a chat requires the original server preset, port and model ID.
Changing the actual weights behind an ID cannot be detected by the label.

History holds up to 100 completed exchanges, with a 400,000-character
input guard. Hearth estimates space for instructions, the current message
and a reply. You will be asked before older whole exchanges are left out.
The open transcript stays intact. Actual tokenizer counts can differ.
Only complete text answers are appended. An interrupted response leaves
the question available for a retry. Save before leaving a conversation.

LOCAL SERVER SUPPORT

Tandem and llama.cpp can attach or launch on Windows. Under Start a GGUF
server choose a trusted tandem-server.exe or llama-server.exe and a local
GGUF or first shard. Keep the required runtime DLLs beside the server.
Read and confirm the command. Launch uses 127.0.0.1, one slot and no key.
GPU layers -1 and cache margin 0 omit those switches. The expert cache
margin option applies only to Tandem. Wait for startup before Connect.
For special server flags, start it separately and attach.

Strata, vLLM, LM Studio, Ollama and Custom are connection presets. Start
each service separately and enable its compatible local API. All requests
go to 127.0.0.1 on your selected port. Only use a server you trust. It may
record inputs, forward them elsewhere or identify a model incorrectly.
An optional bearer key is held for the active browser session and goes to
the selected port. Avoid browser password saving for this temporary field.

The client uses GET /v1/models and POST /v1/chat/completions. It requires a
matching model ID, a single visible text answer and a clean stop. Streaming
requires text/event-stream, model IDs on choice frames, delta content and a
terminal [DONE] event. Turn off Stream reply as it arrives if unsupported. Increase
the reply limit for truncated outputs or ask for a shorter answer. Protocol
tests use scripted responses. Actual engine versions need individual tests.

STORAGE AND BACKUP

Standard runs use %LOCALAPPDATA%\HearthCommunity-0.4\community.sqlite3.
All extracted copies of 0.4 and the Windows package share this location.
There is no automatic import from 0.1, 0.2 or 0.3. Local records and backups are plain
SQLite files. Keep them outside shared or synced folders. Removing the
installed application leaves this folder in place.

Use Privacy & storage > Back up all workspaces or close the app and launch
BACKUP_LIBRARY.cmd. Choose a fresh private filename. The backup includes
all saved workspaces, instructions, memories, original excerpts, correction
history, chats, notes and profiles. Drafts and unsaved exchanges are excluded.
SQLite integrity, table shape and references are checked. Use trusted files
only. A structurally sound file can still contain inaccurate information.

RESTORE OR COPY AN EARLIER LIBRARY

Close the old app cleanly. Run RESTORE_LIBRARY.cmd before the first standard
0.4 launch. Choose a trusted 0.4, 0.3 or 0.2 backup, a closed 0.3 file at
%LOCALAPPDATA%\HearthCommunity-0.3\community.sqlite3, a closed 0.2 file at
%LOCALAPPDATA%\HearthCommunity-0.2\community.sqlite3 or a closed 0.1 file at
%LOCALAPPDATA%\HearthCommunity\community.sqlite3. An imported 0.1 chat,
profile or note belongs to Guest. The original stays unchanged.

Restore never replaces an existing destination. For a later recovery, close
all clients, back up the current workspace, then move the entire existing
HearthCommunity-0.4 directory to a separate private location. Restore into
the vacant location and confirm a saved item. Keep the previous folder
until verified. Keep SQLite sidecar files with their databases. Roll back
by closing all clients and putting the original folder back in its place
after moving the test copy aside. No merge is performed.

DEVELOPMENT AND WINDOWS BUILD

RUN_TESTS.cmd runs the standard-library suite with synthetic data. The
optional command node check_ui.cjs uses Node 20+ and in-memory stand-ins.
For a visual browser test, smoke.py requires Playwright and its Chromium.
These optional developer tools are unnecessary to use Hearth.

BUILD_WINDOWS.cmd runs tests in a clean, allowlisted source folder. A
temporary Python environment downloads PyInstaller 6.x through pip. Build
time needs internet access. The portable EXE runs a disposable self-check
before publication. The output folder builds\date-time contains
HearthCommunity.exe and SHA256.txt. With Inno Setup 6 present it can also
produce HearthCommunity-Setup.exe. The installer uses a separate per-user
0.4 location. The EXE supports --practice, --backup and --restore.

These are source build instructions. Verify the portable executable and
installer on a clean Windows account, including first launch without Python,
uninstall, restore, browser layout, scaling and actual engine compatibility.
Inspect build metadata and review distribution terms before a public release.


RELEASE BOUNDARIES

Supported in this preview
  Guest, independent companions, explicit memory approval and correction,
  local notes, model discovery, reviewed branches, recovery and practice.

Retained for compatibility
  Older copies without branch details remain readable. A workspace controls
  which records are selected. It does not create a separate OS account.
  The portable build and optional installer are Windows build targets.

Deferred
  Signing, an updater, broader hardware coverage, accessibility checks and
  clean-account installation tests are pending. This preview ships source.
  Automatic memory approval, background agents and network synchronization
  are outside this edition. An engine must be supplied separately.

Outside scope
  In-place upgrades and automatic provider startup are excluded. Use the
  explicit restore and connection choices above. Keep older releases until
  a recovery check succeeds.
