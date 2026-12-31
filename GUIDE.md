# IRIS ENCODE — User guide

**Version**: 0.9.3.54
**Date**: 2026-12-20

*[Version française : GUIDE.fr.md](GUIDE.fr.md)*

Installation: see [`README.md`](README.md). Internals: see `iris_encode_spec.md`
(in French).

---

## 0. Opening the application

**The "IRIS ENCODE" shortcut on the Desktop**, if it has been created. It is the
only way that guarantees the right terminal: a shortcut aimed straight at
`launch.bat` opens the legacy Windows console, with degraded rendering —
approximate borders, missing glyphs.

To create it, once installed: double-click **`launcher\build.bat`**, which
compiles the launcher and offers the shortcut. Details, and an alternative
without an executable, in **README § 5.1**.

Otherwise `launch.bat` works — preferably started *from* Windows Terminal
rather than by double-click.

**Full screen**: `F11` switches Windows Terminal to full screen and back. The
header recalls it at the top right ("F11 Full screen", next to "F10 Quit"),
only when IRIS runs in Windows Terminal — elsewhere the key does nothing. The Home table needs about
145 columns: in a narrower window it scrolls sideways (README, chapter 10).

**Letter keys** work in upper case as in lower case: `w` and `W` (Shift or
Caps Lock) do the same thing. In a text field, the letter is typed as is.

**When a new version is published**, startup says so before opening the
application:

```
  Update available: v0.8.9.1 → v0.9.0.0
  Install now? [Y/n]
```

`Enter` (or `y`) installs, then the application restarts on the new version;
`n` postpones (the question comes back at the next start). Your settings, your
profiles and the tools in `bin/` are never touched. Offline, nothing is shown.
To install without asking, or to check nothing anymore: `app = "auto"` or
`app = "off"` under `[updates]` in `config.toml`. Details in **README § 5.2**.

**The interface language** is set in the options (`Ctrl+O`, § 2.7) and
takes effect at the next start.

---

## 1. The path in three steps

```
Home  ──F1──>  Dry run  ──F2──>  Encoding
  │
  └──T──>  Tracks  ──F9──>  Sync  ──F3──>  Mux
```

**Always go through the dry run.** It shows what *will* happen — codec,
bitrate, container, estimated size, encoding time — before you spend hours on
it. That is where you spot an unexpected container or a file that should not
have been checked.

Two different operations, not to be confused:

| | What it does | When |
|---|---|---|
| **Encode** (`F2`) | Re-encodes the video, takes in the added tracks in the same pass | You want a smaller file |
| **Mux** (`F3`) | Adds the tracks without touching the video | You just want to add a dub |

Muxing is **not** a step before encoding: `F2` does both in one pass. See § 4.6
for the only exception.

---

## 1bis. Guided mode

The application opens in **guided mode**: one file at a time, five steps, `↵`
to move on and `⌫` to go back.

The mode shows in three places, because it changes what `↵` does on a file:
the profile bar (`W Guided`), the label of the `W` key in the footer, and **the
color of that footer** — manual mode keeps the usual blue, guided mode takes
the theme's accent.

`W` switches between guided and manual mode. The choice holds for the session.

In guided mode, the home screen footer only shows the path: `↵ Prepare the
file`, `␣ Toggle`, `⌫ Up`, `L Filter`, `U YouTube`, `W Switch to manual`,
`H All keys`. The other keys still work; manual mode shows them all.

At the top of guided mode, a trail shows the progress:
`✓ File ─ ● Decision ─ ○ External tracks ─ ○ Launch ─ ○ Done`.

In the list, `↵` on a file opens the path:

| Step | What you do there |
|---|---|
| 1 — File | Check the file and the active profile |
| 2 — Decision | Codec (`F6`), bitrate (`F7`), tracks to keep (`Space`) — all on the same screen, with the name of the file that will come out and the reason for the video decision |
| 3 — External tracks | `F9` presents a file carrying a dub or subtitles, `R` opens the Sync screen to check the offset, `D` removes the last one |
| 4 — Launch | `↵` takes the recommended choice; `F3` forces the mux, `F2` forces the encode — even of a `SKIP` file, at the source bitrate, keeping Dolby Vision if the profile keeps it |
| 5 — Done | The result; `↵` goes back to the list |

**The offset measurement is automatic.** As soon as a track is added, it is
measured, and the offset found on the audio is carried over to the subtitles
from the same file. There is nothing to start.

If the measurement fails — different cut, track too short — the offset stays at
zero and guided mode says so, followed by "`R` to check". The same note follows
a measurement that is applied but uncertain (§ 4.2). `R` opens the Sync screen on
the added tracks, with that measurement already loaded: the cursor sits on the
track concerned and the report is shown, so nothing has to be measured again.
There, `F` forces the candidate, `G` and `P` handle the segments (§ 4.5), `R`
gives an anchor point (§ 4.5bis), `V` and `K` let you listen, `+`/`-` adjust by
hand. `⌫` returns to guided mode, which shows the new offset. Adding a track and
launching stay with guided mode: `F1`, `F2`, `F3` and `F9` are not offered
there.

**In manual mode**, `↵` on a file opens the Tracks screen, and the path is the
one described below.

---

## 2. Screen by screen

### 2.1 Home — browsing and selection

The entry point. One row per file, with its encoding decision computed from the
active profile.

A folder opens at once, even a large one: its files appear by name, greyed,
with `…` as the decision, and fill in as the analysis reads them; a gauge next
to the counter ("Analyzing… 12 / 40") shows how far it has got. You can move
through the list meanwhile; a row still waiting cannot be checked yet.

SD sources then get a second, slower pass: the gauge reads "Interlacing
analysis… 2 / 6". The rows are already usable. If `F1`, `F2`, `T` or the guided
path need a file whose analysis is not done, a message says so and the screen
opens by itself when it ends. The result is kept (`data\analyses.json` in the
installation folder): the next visit does not redo it, even after a rename.

**Locations — network shares.** Below the drives, the home screen lists the
locations, by their label (🌐). They open like a drive; the breadcrumb shows
"Films › Season 1". A network drive shows, next to its letter, the share it
points to: several letters on the same NAS show the same free space, and the
share is what tells them apart.

`E`, on the list of volumes, manages them: `Ins` adds, `↵` edits, `Ctrl+D`
deletes. The form asks for the label ("Films"), the path
(`\\10.0.0.10\Films`), the account (`nas\user`) and its password.
**Test the connection** (`Ctrl+T`) tries the path with the account typed in,
saves nothing, then closes what the test opened. If Windows is already
connected to that share, the test says so: another account cannot be tried
while that connection is open.

- **The account is the server's.** Windows allows one account per server: two
  shares on the same NAS share theirs, and the form says which. Changing it
  applies to all of them.
- **The password goes to the Windows Credential Manager**, not to
  `config.toml`. Left empty when editing, the saved identity does not change.
  Clearing the account removes the server's identity.
- **Deleting a location** removes it from the home screen; the server's
  identity stays in Windows (Explorer may use it).

IRIS connects when the location is opened and, on exit, closes the connections
it opened; an existing network drive is left alone. A refusal (password, server
off, another account already connected) is shown with its cause, and the home
screen comes back.

**Outside Windows**, IRIS does not connect to shares: mount them first; the
account and password are not used, and the form says so.

By hand, it is the same thing: one block per location in `config.toml` (path
between single quotes, which TOML leaves alone), and the identity through
`cmdkey /add:10.0.0.10 /user:nas\user /pass`.

```toml
[[emplacements]]
libelle = "Films"
chemin  = '\\10.0.0.10\Films'
```

| Key | Action |
|---|---|
| `↵` | On a folder: open it. On a file: **open guided mode**, or the Tracks screen in manual mode |
| `W` | Switch **guided / manual** — changes what `↵` does on a file |
| `⌫` | Go up |
| `Space` | Check / uncheck the file |
| `A` | Check all; once everything is checked, uncheck all |
| `T` | Tracks screen of the file under the cursor, whatever the mode |
| `V` | Open in mpv |
| `Ctrl+D` | **Delete permanently** the file, with its `.nfo`, images and `.trickplay` folder created by Jellyfin (confirmation, no recycle bin) |
| `F1` / `F2` | Dry run / Encode the checked files |
| `R` | Encode the folder under the cursor, recursively |
| `F4` / `F5` | Choose a profile / manage profiles |
| `N` | Profile **level**: basic → standard → high, for the session (§ 2.7) |
| `Ctrl+U` | **Upscale** SD sources to 1080p, for the session |
| `X` | **Delete the sources** after a successful encode, for the session — asks for confirmation |
| `B` | Manual mode: **profile options for the session**, or save them as a profile (§ 2.7) |
| `Ctrl+O` | Options (language, folders, after the batch…) — also from the list of volumes, right at startup, where the status bar names the active profile. In guided mode, the footer of a folder only shows the guided path, but `F4`, `F5` and `Ctrl+O` still respond |
| `J` | **Join** the checked files end to end into one (§ 2.1bis) |
| `U` | **Download a YouTube video** (§ 3.8) |
| `I` | Movie Info card: AlloCiné, then IMDB with `Tab` |
| `L` | **Filter** by picture type (Dolby Vision, all profiles or one; HDR without DV; SDR), by video codec, or remuxes only |
| `O` | **Sort** by name, size, resolution, duration, bitrate, codec or estimate |
| `Z` | Hide / show the `SKIP` files |
| `Tab` / `Shift+Tab` | Next / previous column |
| `<` / `>` | Narrow / widen the chosen column (widths remembered) |

The **Decision** column says what will be done: `HEVC`, `H264`, `AV1` or
`SKIP`. A `SKIP` file is already compressed enough — checking it anyway forces
it to be encoded at the source bitrate. **The column shows it as soon as you
check it**: the forced decision replaces `← SKIP`, in orange, and a message
recalls it. Same for a `→ HDR10` row (Dolby Vision removal): checked, it is
re-encoded. A Dolby Vision source checked under a profile that keeps DV is
re-encoded keeping DV (`→ HEVC → DV`), at the source bitrate. `F1` and `F2`
with nothing checked say so instead of doing nothing. Checked files go in
alphabetical order, whatever the sort. A file the analysis cannot read (truncated,
damaged) stays in the list, greyed, with the cause: `unreadable: …`; it cannot
be checked.

**Filtering the list.** `L` shows only one picture type, or only one video
codec (`hevc`, `h264`…), or only the remuxes (§ 4.9bis), or only the files
with **a DTS audio track** (to convert them), or with **image subtitles** (PGS,
VobSub: the ones an MP4 cannot carry, to be turned into text); the choice only offers the types, codecs and tracks present in
the folder, with their count, and holds one of them at a time. `Z` hides the `SKIP` files.
Both add up, hold from one folder to the next during the session, and the
status bar says how many files are hidden. Folders stay visible. **A checked
row is never hidden**: what will go to encoding stays in sight. `A` only checks
what is visible.

**Sorting the list.** The list is sorted by name by default. `O` sorts it by
size, resolution, duration or bitrate (largest first), by codec (A to Z), or
by **Est.** (largest size reduction first). Choosing the current sort again
reverses it. A file whose value is unknown — a `SKIP` file has no estimate —
stays at the end. Folders stay on top. The sort holds from one folder to the
next during the session, and the status bar names it (`Sort: Size ▼`).

**When coming back from an encode**, the list is read again — the outputs
appear — and the files that succeeded are unchecked. A file that failed or was
interrupted stays checked, ready to run again.

**What the application has encoded is recognized by its name.** Every output
ends with `-iris`, preceded by what the processing did: `Movie.2160p.hevc-iris.mkv`,
`Movie.720p.h264-iris.mp4`, `Movie.av1-iris.mkv`, `Movie.dv-iris.mkv` (Dolby
Vision kept), `Movie.hdr10-iris.mkv` (RPU removed). A characteristic the name
already carries is not repeated — `Movie.2160p.DV` comes out as
`Movie.2160p.DV-iris`. These files are grayed out in the list — the status bar
counts them, "2 IRIS outputs (dimmed)" — and left out of
the recursive scan and of `A`: offering them again would mean offering to
re-encode over a file already processed, with the generation loss that implies.

A `.mux-iris` is the exception and **stays offered**: it is not an encode but
added tracks, and encoding it afterwards is a normal sequence. So is a
`.join-iris`, for an even stronger reason: a joined file only exists to be
encoded next (§ 2.1bis).

**The release group does not follow.** The last token of a release name,
detached by a dash — `Movie.1080p.x265-GROUP`, `Movie 1080p - GROUP` — signs
the source; the output loses it: `Movie.1080p.hevc-iris.mkv`. It is only
dropped if the rest of the name carries a release tag (`1080p`, `x265`, `HDR`,
`BluRay`, `MULTi`…) and if it is not a tag itself: `Title-Movie.mkv`,
`Title - Subtitle.mkv`, `Movie.1080p.DTS-HD.mkv` keep their ending.

> Since v0.8.8.11, the old names (`_[hevc]`, `_[av1]`…) are no longer
> recognized: they are treated as ordinary sources. Re-encoded, a
> `Movie_[hevc]` comes out as `Movie.hevc-iris`.

> Since v0.8.9.44, the tag is `-iris` (it used to be `.IRIS`). Outputs with the
> old tag are no longer recognized: they become sources again, and a re-encode
> keeps their `.IRIS` in the name — `Movie.1080p.hevc.IRIS` comes out as
> `Movie.1080p.IRIS.hevc-iris`.

> Before v0.8.5.1, only `_[hevc]` and `_[H264]` were recognized. An AV1 output
> therefore showed up in the list again, and since AV1 is not a codec the chain
> can play back, it was classed "to re-encode in HEVC" — with, on a
> `⚠ del.` profile, the original AV1 deleted.

### 2.1bis Join — putting a movie delivered in parts back together

A movie in `part1` / `part2` cannot be encoded as it is: each part taken alone
would come out on its own, and you would have two files where one is needed.
`J`, on the Home screen, joins first — then the file is handled like any other.

**Check the parts with `Space`** (at least two), then `J`.

| Key | Action |
|---|---|
| `Ctrl+↑` / `Ctrl+↓` | Move the part under the cursor up / down one place |
| `F2` | Join — start the join |
| `⌫` | Back to Home — a join in progress is interrupted and its partial file deleted |

**The order is the only thing to check.** It is deduced from the names, and
numbers count as numbers: `part10` comes well after `part2`, where an
alphabetical sort would slip it between `part1` and `part2`. The table is what
will be joined — if it is wrong, `Ctrl+↑/↓` fix it. Two swapped parts produce a
file of the **right length**, hence wrong without anything telling you.

The **Join** column says, row by row, whether the part matches the first one:

| What is shown | What it means |
|---|---|
| **reference** | The first part. It gives the produced file its codecs, its resolution and its set of tracks |
| **✓** | It joins without losing anything |
| **✓ with reservations** | It joins, but carries more (or fewer) audio or subtitle tracks: only the common positions will survive. Details show under the table |
| **✗ incompatible** | Different video codec, resolution or audio format — `F2` is refused |

The file name column is as wide as on the Home screen: if you widened it there
(`Tab` then `>`), the Join screen benefits.

Joining **re-encodes nothing**: mkvmerge shifts the timestamps of each part to
the end of the previous one. It is a disk copy — allow the time to write the
sum of the parts, and plan the space, since the originals stay in place.

**Nothing is deleted.** The parts are kept; `Ctrl+D` on the Home screen
remains the only action that deletes. The produced file is named
`<common name>.join-iris.mkv` — `Movie part1.mkv` + `Movie part2.mkv` give
`Movie.join-iris.mkv` — and the join refuses to overwrite an existing file.

At the end, the screen compares the length obtained with the sum of the parts.
A gap is announced rather than passed over: an interrupted mkvmerge leaves a
playable and **short** file, which would otherwise pass for a successful join.

`⌫` goes back to Home, where the joined file appears with its decision — from
there, `F1`, `F2`, `T` and the rest work on it as on the others.

### 2.2 Tracks — choosing what to keep

From the Home screen with `T`. One row per audio and subtitle track, plus a
video row at the top.

| Key | Action |
|---|---|
| `Space` | Keep / discard the track |
| `↵` | Confirm the row's choice |
| `←/→` `+/-` | On the video row: change codec, bitrate, Dolby Vision handling |
| `F6` / `F7` | Codec / target bitrate |
| `F8` | Delete or keep the source file after encoding (deleted, it takes its `.nfo`, Jellyfin images and `.trickplay` folder along, not its `.srt`) |
| `F9` | **Add an external track** — leads to the donor file choice |
| `F4` | Change profile |
| `F1` / `F2` | Dry run / Encode this file only, without going back to the list |

Discarding every image subtitle (PGS, VobSub) frees the MP4 container; keeping
one forces MKV.

**H264 does not carry HDR.** Choosing H264 for an HDR source (HDR10, HLG,
Dolby Vision) converts the file to SDR — a message says so at the moment of the
choice, and the Dolby Vision column shows `SDR`. Choose HEVC to keep HDR.

A PGS doubled by an SRT of the same language and kind arrives **unchecked**:
Jellyfin would burn it in, hence transcode, to show what the SRT already says.
A forced SRT only doubles a forced PGS, a full SRT a full PGS. Alone in its
language and kind, the PGS stays checked. Checking it again by hand is enough
to keep it.

### 2.3 Donor file choice

After `F9`. You first choose the file that carries the track to add, then its
tracks within that file. The working file is left out of the list.

`↵` chooses the file, then `Space` checks the tracks to add and `↵` confirms.
`Esc` cancels. A single track is preselected. Several donors can follow one
another without leaving the next screen.

**No subtitle on disk? `O` searches OpenSubtitles.com**, in the profile's
subtitle languages. Rows marked `≡` were uploaded for this exact release: they
are already in sync, take them first. `SDH` flags a subtitle for the deaf and
hard of hearing. `↵` downloads the row; the file comes back here as if you had
chosen it, and the rest is the same — track preselected, language deduced,
resync.

You need an application key and an account (free, 20 downloads a day). At
startup, if the key is missing, a window asks for it: **Get a key** opens
opensubtitles.com/consumers, you paste the key, the username and the password,
and **Check and save** (or `Ctrl+S`) checks them with OpenSubtitles and saves
them. To enter or change them later: `Ctrl+O`, "API keys" section (§ 2.7).

Without them, the screen says what is missing. The `.srt` is written to the
temporary folder, not next to the movie: it only exists for the added track.

**Read the Name column to the end.** A rip commonly carries six French tracks:
France and Canada, each as normal, `(forced)` and `(SDH)`. They have the same
codec and the same language — **the name is the only thing that tells them
apart**, and it is shown in full.

A `(forced)` track only holds the lines in a foreign language: twenty-three on
an episode. Chosen by mistake, it shows up in the player and almost never
displays anything. It is usually the **first** in the list.

### 2.4 Sync — the screen that asks for the most attention

One row per added track. Fields are walked with `←/→`, values changed with
`+/-`.

**The first line of the banner says what the field under the cursor does**,
and it is never cleared — not for a warning, not for a measurement report,
which take the following lines. That is where you read which keys change the
value shown, and they differ from one field to the next: only the offset has
three steps, the other fields cycle through their values.

| Key | Action |
|---|---|
| `←/→` | Previous / next field |
| `Ctrl+↑/↓` | ±10 ms on the offset — to close in on a measured value |
| `+/-` | ±100 ms on the offset, next value on the other fields |
| `Shift+↑/↓` | ±1 s on the offset |
| `↵` | List of values of the current field |
| `M` | **Measure** the offset automatically |
| `F` | Force the candidate of a refused measurement |
| `G` | Details of the detected **segments** |
| `P` | **Apply the segments** to the track under the cursor |
| `C` | Copy the offset of another track |
| `R` | **Anchor point** — when the measurement does not conclude (§ 4.5bis) |
| `V` | Check in mpv |
| `K` | Check sample, actually muxed |
| `D` | Remove the track |
| `F9` | Add another track |
| `F1` `F2` `F3` | Dry run / Encode / Mux |

**The language is required.** Without it, the track would come out as "und" in
every player, and the mux is refused. The screen opens directly on that field
when a track lacks it.

**Carrying over is automatic.** A successful measurement on an audio track
applies at once to the subtitles from the **same file**: their right offset
*is* the audio's, since they were written on its timing. The banner says how
many tracks followed, and their Sync column shows "copied from #N".

Two kinds of track never follow: those from **another file**, and those you
have already measured or set by hand — a decision made is not overwritten. `C`
is there for those cases.

**A track that was not resynced is confirmed before it goes out.** A refused
measurement leaves the track at 0 ms, like a track added and never measured.
`F2`, `F3`, the guided mode's launch and `F2` on Home then ask for
confirmation, naming the tracks concerned; "Go back" (the default) leaves you
on the screen you were on. For a track you know is right at 0 ms: confirm, or
touch its offset (`+` then `-`) to mark it as set by hand.

**A refusal stays on its track.** As long as a refused track is at 0 ms, its
Origin column reads "refused" and, with the cursor on it, the hint bar gives
the cause again and the matching action: `P` for a different cut, `C` for a
subtitle too short, `R` for a subtitle with no alignment, `F` when the
candidate is worth a try — never when nothing could be measured. Measuring
another track no longer erases it, and `F`, `G` and `P` act on the track under
the cursor.

### 2.5 Dry run — what will be done

| Key | Action |
|---|---|
| `Space` | Include / exclude the row |
| `F6` / `F7` | Change the codec / bitrate **of this row only** |
| `U` | Upscale this row or not, in one or two passes, whatever the profile says |
| `K` | Comparison sample: one pass against two passes, on this file |
| `F2` | Start encoding — `↵` starts nothing, on purpose |

**Upscaling** (super-resolution): an SD source (576 lines at most) goes up to
the highest frame — 480p, 720p or 1080p — it reaches at ×2.7 at most; a DVD
goes to 1080p, at 2,500k. A 720p source is not upscaled. Two passes always aim
at 1080p: sharper on a DVD, 4 to 5 times slower. The Action column shows
`→ HEVC ↑1080p` (`×2` in two passes), the Resolution column
`720x400→1920x1066`, and the output name says it: `Movie.576p` becomes
`Movie.1080p.upscaled`. It needs an ffmpeg with
`libplacebo`, the shader IRIS offers to install at startup, and a graphics card
that Vulkan can use; otherwise, or for an HDR source, a notice gives the reason
and the row keeps its resolution.

**Before paying for two passes**, `K` builds a two-minute sample of the file,
taken a quarter of the way in: the same central strip of the picture, one
pass on the left, two passes on the right, encoded like the final file
(same encoder, same bitrate). It opens in mpv once ready — 2 to 3 minutes on
a recent NVIDIA card, 6 to 8 on an Intel integrated GPU; `K` again cancels.
The row does not change: choose afterwards with `U`.

The **Est. (Δ%)** and **ETA** columns — the expected encoding time — rest on a
moving average of the speed measured at each encode: they improve with use and
are approximate on the first runs.

### 2.6 Encoding — the queue

**Encoding no longer blocks navigation.** `F2` — from Home, the dry run,
Tracks, Sync or guided mode — puts the files in **a queue**, which starts as
soon as it has an entry and processes them in order. While it runs, go back to
the files (`⌫` or `F12`), choose others and `F2`: they are added after the
others. `F12` switches between the files and the queue. As long as a batch
exists, the header shows it in the middle, on every screen: "F12 Encoding in
progress · 1/3 · 42%", then "F12 Batch done"; from the queue, "F12 Files".

- Each line shows the file, the **profile** it was queued with, the source
  **duration**, its size and the **estimated output size** (`4.2 GB → 2.1 GB (-50%)`, green when it
  shrinks, orange when it grows — the same estimate as the Home screen), the
  action, then **Decode**, **Filter** and **Encode** — where the video is
  decoded, where its frames are processed (scaling, format), then where it is
  encoded: `GPU` (graphics card) or `CPU` (processor), `—` when it is only
  copied —, and the state. Predicted when queued, they show the chain
  actually used once the file starts. A file restarted off the card (two
  encodes joined together) goes from `GPU GPU GPU` to `GPU CPU GPU`.
- At the end of an MP4, the progress line shows "Finishing the MP4": ffmpeg
  rewrites the file to move its index to the front. It shows how much is
  rewritten, the speed and the time left. On a network share this step can
  take several minutes; the file is not stuck.
- A file already in the queue is refused, with a message.
- Each file keeps the settings it had when added: changing profile afterwards
  does not affect it.
- Files handed to the queue are unchecked on the Home screen.
- A file waiting or running cannot be deleted (`Ctrl+D`).
- Quitting (`F10`) says how many files are still waiting.

| Key | Action |
|---|---|
| `P` | Pause / resume — while paused, the file shows ⏸ "paused" and the status bar "Paused — P to resume" |
| `S` | Skip the current file, without canceling the rest — after confirmation |
| `Ctrl+↑` / `Ctrl+↓` | Move the waiting file under the cursor up / down one place |
| `Del` | Remove the waiting file under the cursor from the queue |
| `X` | **Stop all** — the current file and the queue; asks for confirmation |
| `E` | **After the batch** — sleep, hibernate or shut down the machine once everything is done |
| `⌫` / `Esc` / `F12` | Back to the files — **encoding continues** |

Once the batch is done, the footer keeps only navigation, and the bottom area
gives the summary: succeeded, failed, skipped, then the path of each produced
file. If you were in the files, a notification announces it; the summary waits
until you have seen it (`F12`), then clears when you leave the view. A new
addition starts a new batch.

**The machine no longer sleeps during processing** — encoding, mux, join,
measurement or resync. The header then shows "☾ sleep blocked". The screen
can still turn off, and a sleep requested by hand (Start menu, lid closed) still
goes through. It can be turned off in the options (`Ctrl+O`).

**After the batch** (`E`): once **all** processing is done, the machine
sleeps, hibernates or shuts down — your choice, in the options. By default the
options say **"do nothing"**: `E` then arms nothing and recalls where to choose
an action. The header announces it ("☾ … · then shut down"). A 60 s countdown
comes first: `↵` on "Cancel" (preselected) or `Esc` stops it. The switch starts
unchecked at each new batch, and a batch stopped by `X` triggers nothing.
Windows only.

### 2.7 Profiles (`F5`)

`N` creates, `E` edits, `C` copies, `D` deletes, `↵` activates. Copying opens
the form with the settings of the profile under the cursor and a free name
(`<name>_copie` — a profile name is an identifier, the same in every language):
change what differs, `Ctrl+S` saves the new profile.

`U` opens the **options** (also `Ctrl+O` from the home screen): block sleep while tasks run (on by default), what
the machine does after a batch whose "After the batch" is checked ("do
nothing" by default, sleep, hibernate or shut down), and the **interface
language**: each available language is listed under its own name ("English",
"Français"). The change takes effect at the next start. On the very first
start, IRIS ENCODE takes the Windows language if it is translated, English
otherwise.

The options' **API keys** section (**Change…**) opens the keys of the online
services — OpenSubtitles and OMDb (full IMDB Info card): each service has its button to the page that issues the
key, and a key is checked with the service before being saved. The same window
opens at startup as long as a key is missing; "Do not ask again" dismisses it
for that service.

The list is exactly that of `profiles.toml`, in the file's order: you can edit
it by hand, the application adds or reorders nothing. Every profile can be
deleted except the last one in the list. Renaming a profile is done in the
file: the form's **Identifier** field can only be typed at creation.

**Presets and levels.** IRIS ships four presets — **Series**,
**Series 4K**, **Movie 1080p**, **Movie 4K** — and **Video Basic**,
which re-encodes the video and keeps every audio and subtitle track, whatever its
language (the form's "keep all tracks, audio in AAC" box). Audio that is not AAC is
converted to AAC, never above the source's bitrate; subtitles are copied as they are.
Each preset has three levels, basic, standard and high, which change the
bitrates and how slow the encoder is. The level is chosen on the Home screen
with `N`, for the session: each launch starts again at **standard**. Two other
choices also last for the session only and are never saved: `Ctrl+U` upscales
SD sources, `X` deletes the sources after a successful encode (it asks for
confirmation; the profile bar then shows it in orange). The first launch of
v0.9.3.17 replaces the old profiles with these presets and says so: your
previous file stays as `profiles.toml.avant-presets`.

**Series** and **Series 4K** also serve for animation. They keep
Japanese audio (French, Japanese, English), and each ASS dialogue subtitle comes
out twice: first as an SRT, the default track, then as the original ASS with its
fonts (the form's "keep the ASS after its SRT" box). The Tracks screen shows
`→ SRT + ASS`. The **Anime** preset of v0.9.3.27 to v0.9.3.35, which had the
same bitrates, is withdrawn: the first launch of v0.9.3.36 removes it from your
profiles, adds these two settings to Series and Series 4K, and says so; your
previous file stays as `profiles.toml.avant-fusion-anime`. A version that ships a new preset adds it to your profiles
**once**, and says so. If you delete it, it does not come back.

Editing a preset (`E`) shows its values **at the session's level** and saves
them at that level; a value common to the three levels stays common. A copy
(`C`) starts from the session's level and gives a profile without levels. The
list shows what each profile would apply in the session.

**Manual mode: session options** (`B` on the Home screen). The form of the
active profile opens at the session's level: `Ctrl+S` applies the changed
values for the session only (a `✎` in the profile bar shows it, and choosing
another profile drops them), `Esc` changes nothing. To keep them, type an
identifier at the bottom of the form and press `Ctrl+N`: a new profile is saved
with those settings, without deletion or upscaling, and becomes the active
profile.

The form sets the 480p bitrate, used by sources brought up to 480p. Upscaling
itself is turned on with `Ctrl+U`; two passes are set in `profiles.toml`
(`upscale_passes = 2`). The **Upscale** column of the list shows `↑` (one
pass) or `↑ ×2`.

**Convert H.264 to HEVC** (section "When to re-encode", off by default): in
1080p and above, an H.264 file is no longer left as it is, but converted to
HEVC at a share of its own bitrate — 85% below 5 Mb/s, 70% above, joined at
4,250k, never above the profile's target: an H.264 at 4000k comes out in HEVC
at 3400k. Below the **H.264 floor** (3000k by default), the file stays as it
is: one more generation of loss leaves visible traces there. Under 1080p,
H.264 remains the output and nothing changes. The dry run gives the reason:
"H.264 4000k → HEVC 3400k (85% of the source)". Where these values come from:
[Choosing the right bitrate](docs/determination-debit.md).

---

## 3. Use cases

### 3.1 Adding a dub and its subtitles to an original version

**First of all, look at what the target already contains.** A streaming rip
often carries thirty subtitles, French included: then there is only one audio
track to add, and no subtitle resync to do. The Tracks screen (`T`) lists them
all.

1. Home: cursor on the movie, `T`.
2. `F9`, choose the file carrying the dub, then its tracks.
3. On the Sync screen, cursor on the **audio** track, `M`.
4. **Subtitles are resynced after the audio, never before**: its measurement is
   their reference. Depending on what it gave —

   | Measurement result | On each subtitle |
   |---|---|
   | `✓` or `⚠` (§ 4.1, § 4.2) | **nothing — carrying over is automatic** |
   | `✗ different cut — N segments` (§ 4.5) | `P` — and `P` on the audio too |
   | `✗ too few subtitle lines` (§ 4.3) | nothing, unless another donor → `C` |
   | `✗ image subtitle` (§ 4.4) | nothing, unless another donor → `C` |
   | `✗ no common alignment` (§ 4.5bis) | `R` — give an anchor point |

   A successful measurement **carries over by itself** to the subtitles from
   the same file: their Sync column turns to "copied from #N". This is
   intended — subtitles delivered with a dub are written on that dub's timing,
   so their right offset **is** its offset.

   Carrying over never touches a track you have already set, nor a track from
   another file. For those, `C` is there.
5. Fill in the **language** of each track if it is missing.
6. `V` or `K` to check.
7. `F3` to mux without re-encoding, or `F2` to re-encode the video too.

### 3.2 Re-encoding a whole folder tree with the profile

For a whole season, or a library sorted into subfolders.

1. Put the cursor **on a folder** — `R` does nothing on a file.
2. `R`, then confirm. Every video file in the folder **and its subfolders**,
   with no depth limit, is analyzed with the active profile — four at a time;
   the status bar counts them ("Analyzing… 12 / 40").
3. The dry run opens on the result. `Space` removes a row, `F6` and `F7`
   change the codec or bitrate **of that row only**.
4. `F2` starts.

Two things to know before starting:

- **Files already compressed enough are left out** of the list. The dry run
  only shows what will really be encoded — if a file is missing, it had nothing
  to gain.
- **No manual track selection.** Decisions come from the profile, including
  what happens to each language. Check them on a single file (`T`) before
  starting a batch.

When source deletion is on (`X`, profile bar in orange), each source is
deleted after a successful encode. On a whole folder tree, read this twice.

### 3.3 Making a 4K Dolby Vision that stalls at playback playable

Some players — webOS clients among them — refuse direct play of a Dolby Vision
profile 8 and fall back to transcoding, with audio dropouts. Removing DV
**improves** playback, contrary to what one might think.

With a profile set to `dolby_vision = hdr10` (`F5`, **Dolby Vision** section,
**Handling** field), a DV source the profile has no reason to re-encode comes
out as `.hdr10-iris.mkv` or `.hdr10-iris.mp4`, depending on what its tracks
allow:

- the RPU is removed, **no picture is recomputed**;
- any HDR10+ survives, which no re-encode allows;
- allow two to three minutes for a 15 GB movie, instead of several hours.

The **Decision** column shows `→ HDR10` on these files. It is the most
rewarding case in the application: a lot gained, almost nothing spent.

### 3.4 Slimming down a Dolby Vision without losing it

A profile set to `dolby_vision = dv` (`F5`, **Dolby Vision** section,
**Handling** field) keeps Dolby Vision. Up to v0.8.8.0 it also kept the
bitrate: the video was copied as it was, and a 60 Mb/s movie came out at
60 Mb/s. Now the application takes the DV metadata out before encoding and puts
it back afterwards.

The **Decision** column tells the two cases apart:

| What is shown | What happens |
|---|---|
| `→ HEVC → DV` | the video is re-encoded at the profile's bitrate, Dolby Vision is kept |
| `→ DV (copy)` | the video is copied — the profile's bitrate does not apply |

When you see `→ DV (copy)`, step 2 of guided mode gives the reason under the
video row. Three possible causes:

- **the profile asks for a downscale** (`keep_4k` unchecked on a 4K source).
  DV metadata describes the framing picture by picture: resizing makes it
  wrong. Check `keep_4k` so that re-encoding becomes possible.
- **the source is Dolby Vision profile 5 or 8.4.** Their base layer is not
  HDR10; there is nothing to attach the metadata to. Nothing to do — except set
  the profile to `hdr10` or `sdr` if size comes first. A profile 5 converted
  this way needs the **libplacebo tool** (README, optional tools): without
  it, the file is marked `SKIP` rather than coming out green and purple.
  The same happens when the tool needs a newer NVIDIA driver than the one
  installed: IRIS says so at startup ("Graphics card", with the driver
  version required); SDR tone mapping then runs on the processor and
  upscaling is unavailable. Update the driver to lift it.
- **dovi_tool or mkvmerge is missing.** Run the preflight again.

Before starting a batch, know that:

- **the output is always an `.mkv`**, even if the profile asks for MP4 — MP4
  cannot carry this metadata without rewriting;
- **allow twice the size of the encoded video in temporary disk space**, next
  to the source file. The files are deleted at the end, whether the encode
  succeeds or not;
- **encoding takes longer** than an ordinary encode: three passes over the
  stream add to the encode itself.

> The first file produced deserves a check on your TV: the chain is verified
> on short excerpts, not yet on a whole movie.

### 3.5 Keeping only some languages

A streaming rip commonly carries two audio tracks and **forty subtitles**. The
profile decides what goes through.

`F5`, then `E` on the profile:

| Field | Effect |
|---|---|
| **Languages** | Audio tracks kept, by ISO code — `fre, eng` |
| **Subtitle languages** | Same for subtitles. **Empty = all** |
| **Convert ASS to SRT** | ASS/SSA subtitles become SRT: Jellyfin no longer burns them in. Styles and attached fonts are dropped; italics, bold and top placement stay. A "Signs" or "Songs" track stays in ASS. On in the four shipped presets, off elsewhere |

The two sets of ISO codes are reconciled: writing `fre` also keeps tracks
labeled `fra`, and the same for `ger`/`deu`, `dut`/`nld`, `cze`/`ces`.

The first audio track is always kept, whatever its language: it is the
original track, and losing it would mean losing the movie.

For track-by-track control on a single file, `T` then `Space` — the profile
only decides the general case.

### 3.6 Resyncing a subtitle found on the internet

A downloaded `.srt` is almost never in sync with your file.

1. On the movie, `T` then `F9`, and choose the `.srt`.
2. On the Sync screen, `M` on the subtitle row.
3. Depending on what the measurement gives, see § 4 — and if it does not
   conclude at all, `R` gives an anchor point (§ 4.5bis).
4. `V` to check by eye, `K` for a check sample actually muxed.
5. `F3` muxes without re-encoding — a few minutes, picture untouched.

A subtitle is corrected **exactly**: there are only numbers to shift, nothing
to resample. That is what makes this case much safer than an audio resync.

### 3.7 Encoding a disc image (ISO)

1. In the browser, `↵` on the `.iso` (💿) opens it: a DVD is read in place, a
   Blu-ray is mounted without a drive letter (Windows only, a few seconds), then
   dismounted when you quit IRIS ENCODE.
2. The disc shows its titles.
   - **Blu-ray**: the disc itself lists the disc's **titles**, one row per
     playlist (`01001.mpls`…), with their length. The longest is the movie;
     titles shorter than 2 minutes (menus, loops) are hidden — the limit is in
     Options (`Ctrl+O`, "Blu-ray titles"; `0` lists them all). A title
     made of several clips is joined by mkvmerge before encoding, in the
     output folder: allow its size in free space. The output is named after
     the disc (the `.iso` file, the folder holding `BDMV`, or the drive label), with the
     playlist number for titles other than the movie, and keeps the disc's
     chapters. An encrypted disc (AACS) is refused: decrypt it first.
     `BDMV\STREAM` still shows the raw clips.
   - **DVD**: the disc itself lists the disc's **titles** (`TITLE_01.dvd`…),
     read from its IFO files, with the same length limit; the longest is the
     movie and comes pre-checked. Reading them needs the **DVD tool**, offered
     at startup (see README, chapter 4). A title is first extracted
     losslessly into the output folder (4 to 8 GB, about a minute), with its
     languages and chapters, then encoded like any file; the extraction is
     deleted afterwards. Same naming as a Blu-ray. An encrypted DVD (CSS) is
     refused. External tracks are added to the output, not to the title — the
     same goes for a Blu-ray title made of several clips.
     `VIDEO_TS` still shows the raw `.VOB` files.
3. Check the file, `F2`. The output is written next to the `.iso`. If that folder
   is read-only, IRIS asks for an **output
   folder**. `↵` on the first row accepts the one offered (set in Options,
   `Ctrl+O`; your Videos folder by default); the other rows browse to
   another one.

An image you mounted yourself (right-click → **Mount**) opens from the volume list
(`Ctrl+Home`), like a disc. Its drive is read-only, so IRIS asks for the output
folder, and it is yours to eject. This is also the way for the rare DVD image without
an ISO 9660 directory, which IRIS refuses to open directly. The recursive mode ignores
`.iso` files.

A disc folder copied to a hard drive (`Movie (2020)\BDMV\…` or
`Movie (2020)\VIDEO_TS\…`) works the same way: open the folder that holds
`BDMV` or `VIDEO_TS`. The output is written next to
it, never inside. The recursive mode keeps only the movie of each disc.

Track languages of a `.m2ts` are read from the disc by mkvmerge (an optional
tool: without it, they stay unknown — and a track whose language is unknown is
kept). A TrueHD track and its AC-3 core give a single track in the output.

A DVD, like a 1080i TV recording, is often **interlaced**: when the source says
so, the encode deinterlaces it (bwdif), at the same frame rate. The decision
shows it: in full in guided mode, as "deint." (or "IVTC" for telecine) in the
Resolution column of the `F1` preview. An HD source that calls
itself progressive is left alone — some TV recordings are wrong about it on
part of their frames (ads, trailers), and those parts keep their comb lines.

An SD source (DVD, AVI, up to 576 lines) is checked on the picture itself
during the scan, whatever it declares: about a second when it has no comb
lines, about ten when it does. A **telecined film** — a film put on NTSC
video by repeating fields — gets its whole frames back (**inverse
telecine**): sharper than deinterlacing, which guesses every other line. The
decision says "inverse telecine". The frame rate stays the source's; only a
regular 3:2 pulldown over the whole file is brought back to 23.976 fps. A
silent film transferred at its projection speed (The Kid: 20 to 22.5 frames
per second) keeps 29.97 fps, repeated frames included.

### 3.8 Encoding a YouTube video

Needs the YouTube tools, offered at startup (see README, chapter 4).

1. On the Home screen, `U`. The first time, choose the folder where downloads
   go (`↵` on the first row); Options (`Ctrl+O`) changes it later.
2. Paste the video's address (`Ctrl+V`), then `↵`. IRIS reads the page.
3. Choose the **resolution** among those the video offers (2160p, 1440p,
   1080p; an older video offers only its best one), and the **subtitles**:
   those uploaded with the video, and the one YouTube generated from the
   speech, marked "auto-generated" — often rough, so never checked by
   default. Then **Download**. `Esc` stops a download and removes its pieces.
4. The video opens in its folder, **checked**: `F2` encodes it with the
   active profile, like any file. The file is an `.mkv` named after the
   video, with AAC audio and the chosen subtitles as SRT.

YouTube serves 1440p and 2160p only in VP9 or AV1, which the TV may not
read: the encode turns it into the profile's codec. A private video, or one
that needs an account (age check), cannot be downloaded.

**Only a section.** Play the video to the start you want and copy the address
with its time ("Share", then "Start at"): that is the address for step 2. Do
the same for the end, in the **End** field, or type the time there (`1:43`).
IRIS shows the section, `1:33 → 1:43`, and downloads only that. With no time in
the first address, the section starts at the beginning; with no end, the whole
video is taken. The picture is not re-encoded: it may start a few seconds
early, with its sound, and the subtitles are shifted to match. The section is in
the file name: `[1m33s-1m43s]`.

**Several videos from a channel.** At step 2, paste a channel's address
(`https://www.youtube.com/@name`): IRIS lists its 100 most recent videos
(`+`: the next 100), with their duration and date — "≈" while it is only
approximate. The **Resolution** column fills in while you check videos
(`␣`): IRIS reads each video's page, the checked ones first. Then choose the
**maximum resolution** (each video takes the best one not above it) and the
**subtitles**, offered from the checked videos, then **Download**. The
videos download one after the other; one that fails is reported at the end
without stopping the others. They all arrive checked in their folder. Only
public videos are listed.

---

## 4. Cases met in practice

### 4.0 "Damaged source around 00:01:14…"

Part of the source file cannot be read: most often a download that was never
completed. The times are approximate. A player such as mpv skips these passages
without stopping, so the file may look sound: open it a few seconds before the
time given and watch the counter jump. Nothing can recreate the missing data;
fetch the file again.

When the encode still completes, the output lacks the same passages: the
end-of-batch summary says so, and the source is kept even if you asked for it to
be deleted. Detected on `.mkv` files only.

### 4.1 "✓ +2450 ms (confidence excellent)"

The nominal case. The offset is set. A `V` check remains a good habit but is not
essential.

Confidence reads in words — **none**, **low**, **medium**, **excellent** — not
in numbers: the acceptance threshold varies with the number of subtitle lines
measured, so the same figure does not mean the same thing from one measurement
to another. "Medium" or "excellent" means the measurement was accepted; "low"
or "none", that it was refused.

A successful measurement on the audio carries over to the subtitles of the same
file (§ 2.4). A subtitle from another file keeps its own offset: cursor on it,
`C`, then choose the audio track (§ 3.1, step 4).

### 4.2 "⚠ … — to check"

The correlation is medium and the thirds of the movie did not settle it. The
value is applied but **check before muxing**: `V` by ear, `K` for a check sample
actually muxed.

### 4.2bis "⚠ … durations … apart — check that it is the same cut"

The measurement found a consistent offset, but the two files differ in length
by more than **6 %**. That is a lot: two copies of the same movie only differ
by their credits.

The offset found may be right — a donor missing its end credits stays alignable
over its whole length. It may also mean you took **the wrong file**, or another
version of the movie. `K` settles it in a few minutes: a check sample muxed at
the end of the movie immediately shows whether the alignment holds to the end.

> This warning existed for a long time but **was shown nowhere** before
> v0.8.5.1: it was filed with the failure messages, which the application only
> reads on a refused measurement. A donor from another cut therefore went
> through silently.

### 4.3 "✗ too few subtitle lines"

The subtitle is too short to be measured — typically a **forced** track, which
only holds a few lines. It is not an error. Use `C` to copy the offset of the
audio track.

### 4.4 "✗ image subtitle (PGS, VobSub)"

These subtitles are pictures, with no text to correlate. No measurement is
possible; set the offset by hand or with `C`.

Any other failure to read a subtitle inside a container shows as "cannot
extract the subtitle track", followed by ffmpeg's own reason (unreadable or
disconnected file, for instance). The whole donor file is read to extract the
track: on a large file over the network, allow a few minutes — the progress
bar shows how far it got.

### 4.5 "✗ different cut — N segments"

The two files carry the same content in two different cuts — typically a
broadcast rip, whose commercial breaks shift everything that follows, against
a streaming rip.

**Procedure:**

1. `G` to see the segments. Regular steps (for example five times +2,000 ms)
   confirm the diagnosis; erratic values rather mean the files have nothing to
   do with each other.
2. Cursor on the **audio** track, `P`. The resync takes a few minutes —
   decoding then re-encoding, with a progress bar.
3. Cursor on each **subtitle**, `P`. Instant for a subtitle file; a subtitle
   inside a container is first extracted, which reads the whole donor (progress
   bar).
4. `V` or `K` to check, then `F2` or `F3`.

The segments stay attached to the measured track: a single detection, on the
audio, serves the tracks **from the same donor file**, even after a measurement
on a subtitle. `P` refuses the segments of another file — they describe another
cut — and does not redo a track already resynced over its segments. It is the safest way — the
signal of an audio track is dense, that of a subtitle is sparse. The
application can still find segments on a subtitle alone, but succeeds less
often; if it does not, `R` (§ 4.5bis).

If the report says "no silence found, insertion on the estimated boundary" on a
boundary, the insertion was placed at the estimated position. Nothing is lost,
but that area deserves a listen.

If the report says "insertion point before the previous one, moved by N s",
two boundaries were too close for each one's silence to hold: the second was
moved just after the first. The inserted duration is intact, only its place
moves — listen to that junction.

> **On an audio track produced by `P` before v0.8.4.5**: two insertion points
> could cross, and the passage between them then ended up **twice** in the
> track. The file passed every check. If you hear a repeated line on an old
> added track, that is why: run `P` again with this version.

> **The resync sometimes froze** before v0.8.4.4 — progress bar stuck, no
> message, no way out but quitting the application. It was ffmpeg hanging on a
> full error pipe. Fixed.

### 4.5bis Nothing works — the anchor point (`R`)

Some subtitles cannot be measured, whatever the setting. The typical case: a
community `.srt` whose **text adaptation differs from the dub's**. Lines are
split and condensed differently, so their rhythm does not trace that of the
speech — measured on a real case, the correlation tops out at less than half
the threshold *even when perfectly aligned*.

The correlation can still be used if it is told **where** to look.

1. `R` **suggests a subtitle line** and the moment it is written for. `↓` and
   `↑` suggest another one, if this one cannot be found.
2. Listen to the movie at that point, and give the moment you actually hear it.
   Accepted formats: `13:22`, `1:13:22`, `13:22.5`, `802`.
3. The search centers on the gap between the two. It then finds the offset,
   and the segments if there are several cuts.

If the analysis finds an offset **very different** from the one you gave, it
says so and applies nothing: it is the sign that one of the two moments is
wrong. Check them again rather than insisting.

### 4.6 "needs a stretch factor"

A sped-up PAL source (25 vs 23.976 frames/s) drifts instead of being simply
offset. mkvmerge can stretch it, ffmpeg cannot: the added track goes
automatically through a pre-mux just before encoding. Nothing to do, unless
mkvmerge is missing — then run the preflight again to install it.

A stretch cannot be previewed in mpv (`audio-delay` only applies a constant
offset): use `K`, which produces two windows, start and end, since the drift
builds up.

> **Check the files produced by this path before v0.8.4.3.** The added track
> was muxed into the intermediate file, then **lost** during re-encoding: the
> application reported success and returned a file without the dub you had just
> resynced. Nothing flagged it. If a stretched file seems to be missing a track,
> it is — add it again.

### 4.7 The produced file does not play on the TV

Fixed in v0.8.1.0: a negative offset moved the whole video away from zero,
which hardware decoders sometimes refuse while mpv and VLC silently normalize
it. If the problem persists on an older file, re-encode it with this version.

### 4.8 Deleting fails on Windows

`Ctrl+D` on a file still open in mpv fails: Windows keeps it locked. Close the
player and try again.

### 4.9 "→ HDR10" on a file that has nothing to re-encode

The **`→ HDR10`** decision, in green, is not an encode: it is a Dolby Vision
removal. It appears when the file is DV **profile 8.1** (or 7), the active
profile asks for `dolby_vision = "hdr10"`, and there is otherwise nothing to
re-encode — bitrate under the threshold, resolution within bounds.

In 8.1, the base layer already *is* HDR10: removing the Dolby Vision metadata
is enough. The picture comes out **bit-identical**, any HDR10+ is kept, and a
5.7 GB 4K movie goes through in a little over two minutes — instead of several
hours for a re-encode, which would damage the picture and lose the HDR10+. The
output is a `<name>.hdr10-iris.mkv` or `.mp4` carrying the source tracks that
were kept; a profile 7 always comes out as MKV.

> **MP4 files produced before v0.8.8.15: redo them.** Their video had lost its
> timestamps. On a TV, playback started with sound only, no picture, then
> crashed. Run the removal again from the source; `.mkv` files are not
> affected.

To re-encode anyway, `F6` on the row forces the codec: the decision starts again
from the source bitrate.

Nothing is shown if `dovi_tool` or mkvmerge is missing — the file stays at
`← SKIP` rather than promising an impossible operation.

### 4.9bis "→ remux": the video is fine, a track is not

The **`→ remux`** decision, in green, targets a file whose video has nothing to
re-encode (bitrate, resolution and codec within limits) but which would make the
playback chain transcode because of a track:

- a **kept** audio track that the profile converts — DTS, DTS-HD, TrueHD,
  FLAC, PCM, Opus… (anything that is not AAC, AC3 or E-AC3);
- a **PGS subtitle doubled** by an SRT of the same language and kind;
- a French or English **PGS or DVD (VobSub) subtitle** that OCR converts to
  SRT (see below).

The picture is copied as it is, bit for bit; the audio tracks follow the
profile's rule (bitrates, `audio_hd_codec`), the subtitles its language rules.
The output is a `<name>.remux-iris.mkv` or `.mp4`, whose name states the new
audio format (`DTS` becomes `AC3`). Expect the time of a file copy, plus the
audio conversion.

What does **not** trigger a remux: a track left out by language (the player
does not pick it — it still goes if the remux happens), and a PGS **alone** in
its language that OCR does not convert (another language, or no OCR tool): it
cannot be removed without losing the subtitle.

**PGS and DVD subtitles converted to text (OCR).** When the OCR tool is
installed (offered at startup, about 45 MB in `bin\seconv\`), every French or
English PGS or VobSub subtitle
the output keeps, forced or full, becomes an SRT, whether the file is
re-encoded or remuxed. The SRT **replaces** the PGS and keeps its language,
name and flags. The tracks screen and the wizard show "→ SRT (OCR)", the dry
run "OCR N" in the container column. Expect 5 to 40 seconds per film. The text
is about 99.6% right: a few mistakes remain, mostly on signs written in
capitals. If OCR fails on a track, it keeps its PGS, the file is still produced
(in MKV), and the batch summary flags it with "⚠". Image subtitles in other
languages, DVB subtitles and disc titles stay as they are.

`L` → "Remux: audio / subtitles to convert" shows only these files. Checked, a
remux runs as a remux; to re-encode the video too, `F6` in the dry run forces
the codec. Leaving the offending track out in the tracks screen brings the file
back to `← SKIP`.

### 4.9ter "720x480 ⚠": the picture's aspect ratio is not declared

A DVD converted to AVI (or another format) **without resizing** keeps its
DVD size — 720×480 or 720×576, sometimes 704 wide — but loses the
information that said how to stretch the picture. It then shows distorted: a
4:3 film looks too wide, a 16:9 film too narrow.

During the scan, IRIS spots these files and estimates the most likely aspect
ratio:

- **the film's original format**: looked up on Wikidata from the title and
  year in the file name, then checked against the visible picture (no year in
  the name, no lookup);
- **black bars**: when only one aspect ratio is plausible (bars at the sides
  of a 4:3 film framed in 16:9, or a wide film letterboxed in a 4:3 frame);
- otherwise, **4:3 by default**: a full picture, without bars, does not tell
  4:3 from 16:9.

Scanning such a file takes a few more seconds; without a network, only the
black bars count. The encode applies the estimated aspect ratio, and a file
that would have been left as is gets remuxed to receive it.

As long as the aspect ratio is only estimated, the home screen shows **"⚠"**
in the **Res.** column. To set it: `T` (tracks screen) or `↵` in guided mode
(**Decision** step), then **`P` Aspect ratio**. The window gives the estimate
and what it rests on, then the result of each choice — **4:3**, **16:9**, or
**leave as is** (square pixels) — with its output size and the shape of the
visible picture. **`V` Compare** opens the same frame of the film in
4:3 (left) and 16:9 (right) in the Windows image viewer: a circle, a face or a
wheel tells which one is right; the window stays open to choose. The choice is kept from one scan of the folder to the next,
and the "⚠" goes away. Changing the aspect ratio redoes the video decision
(the output frame depends on it): a codec chosen before has to be chosen
again.

### 4.10 The "Bitrate" column does not say the same as my file explorer

The column shows the **video bitrate alone**, while a file explorer or
MediaInfo shows the container bitrate — audio and subtitles included. On a
movie carrying a TrueHD track, the gap exceeds 40 %.

This is intended: the threshold you set in a profile is a video bitrate, and a
video bitrate is what the encoder receives. Comparing a total with a video
threshold would send to re-encoding files whose picture sits well below it.

To get the total bitrate back, add up the tracks: the Tracks screen (`T`) gives
the details of each one.

### 4.11 A TrueHD or DTS track comes out too degraded

By default, a transcoded track follows the profile's fixed rate: 448 kbps in
AC3 for 5.1. That is right for an already compressed source, and a needless
loss on a 3.5 Mbps TrueHD.

The **Handling** field of the **Lossless audio** section of the profile form
(`F5`, then edit) changes the rule for these tracks:

- **`→ fixed 5.1 / 7.1 bitrate below`** — the fixed rate applies, the original
  behavior.
- **`→ AC3 at the source bitrate`** — capped at **640 kbps**: that is the AC3
  maximum, the encoder silently brings everything else down.
- **`→ E-AC3 at the source bitrate`** — capped at **1,024 kbps**. A DTS at
  768 kbps keeps its 768 kbps; a TrueHD at 3,501 kbps or a DTS at 1,509 kbps
  comes out at 1,024 kbps. The encoder would go up to 6,144 kbps, but above
  1,024 kbps a 5.1 E-AC3 gains nothing audible and weighs three times as much.
- **`copy as they are`** — the track is kept lossless (`preserve_hd_audio`),
  which forces MKV. This also applies to FLAC and PCM tracks (a concert, for
  instance); without it, they follow the fixed rate.

E-AC3 is the right choice for a recent TV: it is decoded natively and carried
over eARC to a soundbar. AC3 remains the universal fallback.

With **`→ E-AC3 at the source bitrate`**, the fixed 5.1 / 7.1 rate also comes
out in E-AC3: it covers the multichannel tracks the source-bitrate rule does
not take — FLAC, PCM, Opus, or TrueHD / DTS whose bitrate cannot be read. In
AC3, a fixed 7.1 rate above 640 kbps was brought down to 640 without a word.

A limit to know: the AC3 and E-AC3 encoders do not go beyond 5.1, so a 7.1
source is folded down — the decision shows it ("→ eac3 5.1").

The track title is fixed along the way: "ENG VO : TrueHD 5.1" becomes
"ENG VO : E-AC3 5.1", and the Atmos mention disappears since it does not
survive the conversion. A title that does not mention the format ("English")
is left as it is.

**A browser does not play E-AC3.** In Chrome, Jellyfin's web client
transcodes it on every playback. The **add a stereo AAC track, played first**
box of the profile form (`audio_aac_fallback`, on in the shipped profiles)
doubles each kept track that is not AAC with a stereo AAC track, written just
before it and marked as default: AAC fre, E-AC3 fre, AAC eng, E-AC3 eng. A TV
that reads E-AC3 also starts on the AAC; pick the E-AC3 track in the player's
audio menu to get 5.1 and Atmos back. A file whose video is fine but that has
no AAC track goes to **remux**; a language that already has an AAC track gets
no second one.

### 4.12 "libx265 unavailable here" on a 4K profile

The HDR10 **quality** mode (`hdr10_quality = "quality"`, field **HDR10 mode**
of the profile form) encodes on the **processor**, with libx265: that is what
lets it inject the static HDR10 metadata some TVs expect, which no graphics
card encoder exposes.

Before v0.8.4.3, the application only checked the card's three encoders at
startup, and treated as unavailable anything it had not tried. On a machine
with a graphics card — so on almost all of them — the profile was refused
before even starting, in the name of a test that had not taken place. It works
now.

If the message persists, your ffmpeg really is built without libx265:
`ffmpeg -encoders | findstr x265` confirms it. Then switch the profile to the
**compat** mode, which goes through the card.

### 4.13 "NVENC refused: this ffmpeg needs NVIDIA driver …"

At startup, a "Graphics card" alert announces that HEVC, H264 and AV1 through
the card are all unavailable. Each ffmpeg is compiled for a version of the
NVENC interface, which requires a minimum driver: an ffmpeg newer than the
driver refuses the whole card. The ffmpeg version number is not enough to
predict it (8.1.2 from gyan.dev requires driver 610, 8.1.3 from BtbN is happy
with 597).

Two ways out: update the NVIDIA driver to the version shown, or install an
older ffmpeg. The application takes the ffmpeg on the `PATH` before the one in
`bin/`. To test an ffmpeg:

```
ffmpeg -v error -f lavfi -i testsrc2=d=1 -c:v hevc_nvenc -f null -
```

No output: it works.

### 4.14 An optional tool is missing

`dovi_tool`, `mkvmerge`, `mpv` and the YouTube tools are optional: when one is missing, a feature
is turned off without blocking startup. The preflight offers to install them at
each start; answer `y`, or put the binaries in `bin/`.

### 4.15 A file fails: where is the full cause?

The "State" column shows only the start of the cause ("subtitles:
preparation failed"). When the batch ends, the summary at the bottom of the
encoding screen gives the full cause of each failed file (the first three),
and every cause is written to `%USERPROFILE%\.iris_encode\iris_encode.log`,
which keeps it after the screen is closed.

A WebVTT subtitle muxed by mkvmerge (`S_TEXT/WEBVTT` code) is not readable by
ffmpeg: up to 0.9.1.9, such a file failed with "subtitles: preparation
failed". IRIS now rebuilds the track as SRT from its cues, in MP4 and MKV
alike.

---

## 5. Conventions shared by all screens

- `⌫` or `Esc` go back, everywhere.
- `Ctrl+Home`, shown as "Volumes" in the footer, **goes back to the list of
  volumes** — the root — from any
  screen: dry run, encoding, mux, guided mode, profiles, Tracks, Sync, and the
  Home screen itself. That is what lets you work through several files without
  climbing back up one screen at a time. The selection is cleared. From
  **Tracks** and **Sync**, a confirmation is asked: those two screens hold work
  that going back does not keep — a selection, added tracks, a measurement.
  From a running **encode** as well: confirming stops the whole batch and
  deletes the partial output. `Home` alone keeps its role, going to the first
  row of the table.
- `F10` quits, from every screen; the header shows it at the top right. The
  confirmation says what is running — encode, mux, join, measurement — and
  what quitting does to it, or "No task in progress." An encode, a mux or a join is stopped and its partial output
  deleted.
- While an encode, a mux or a join runs, its output is called `<name>.iris_encours.mp4` (or
  `.mkv`). It takes its final name once finished and checked, and only then is
  the source deleted, if the profile says so. A file still named that way when
  nothing is running was cut off — session closed, power loss: run it again
  and it is replaced, or delete it.
- `Home` `End` `PgUp` `PgDn` move through tables, and `Tab` `⇧Tab` `<` `>`
  pick and resize columns where they can be resized (Home, Tracks, dry run;
  the status bar names the active column). These conventions are no longer
  repeated in the footer: the key guide (`H`) describes them.
- The footer sorts the shortcuts by role, top to bottom: **the screen's own**,
  then **global** ones (back, volumes), then the **function keys** (`F1`,
  `F2`…), always last. Each band wraps onto as many lines as the
  width requires; no shortcut is hidden, even on a narrow screen.
- Column widths are remembered in `config.toml`, **except on the Home screen**:
  it starts from the default values at each start, to give the same layout from
  one session to the next. Resizing still works during the session.
- Scan errors are logged to `~/.iris_encode/iris_encode.log`.
- **Startup queries the network once a day** to compare your tools with the
  latest published versions. To turn it off, set `check_on_startup = false`
  under `[updates]` in `config.toml` — not under `[ffmpeg]`, which is the wrong
  section. The setting only has an effect since **v0.8.5.2**: until then it was
  read from the wrong place, so it never changed anything. Offline, startup
  carries on without waiting.
- **The key guide** (`H`) lists every key of every screen, built from the keys
  the application actually declares, in the interface language.
