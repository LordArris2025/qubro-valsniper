# Demo video script (target 2:40, hard limit 3:00)

Rules from the Official Rules: under 3 minutes, shows the project working on the device it was built for, public on YouTube, **no third-party trademarks and no copyrighted music** (record with no music at all; voice only). Speak in English.

## Before you record (10 minutes)
- Use a **clean browser window** (new profile or a private window) with no other tabs. In an earlier screenshot the tab bar showed other products' names: hide the bookmarks bar and use one tab only.
- Do not show: the `data/grid` folder, the Muse API-keys page, any key, player nicknames from the raw data, Riot or VALORANT logos. The demo shows player ids only, which is fine.
- Window about 1366 x 768 or larger; zoom the browser to 110% if text is small. Close notifications. No background music.
- Rehearse once with `./demo.sh` so the first-run set-up is not on camera (it is already done); start the recording with the app already open or just launching.
- Say "Operator" for the rifle and "the game" or "tactical shooter" for the title. Avoid showing any game logo or artwork; this project has none.

Timing check: the narration below is 325 words, about 2:10 at a normal speaking pace; the rest of the time is pauses while you click. If your first take runs over 3:00, cut the 'How it was built' scene to two sentences.

## Script (what you say / what is on screen)

**0:00 to 0:15. The problem.** Screen: the project title on a plain dark slide, or the empty app.
> "Before a match, a coaching staff spends hours in video review to learn how an opposing Operator player behaves: where they hold, how often they take the rifle, and how they do in the first duel. Qubro ValSniper turns official GRID match data into that answer in under a minute."

**0:15 to 0:30. One command.** Screen: terminal, type `./demo.sh`, the browser opens on the app. Point at the top-right badge.
> "A judge clones the repo and runs one command. It needs no API key, no GRID download and no network. The badge says offline demo: this runs on committed aggregate fixtures."

**0:30 to 1:10. The minimap.** Screen: pick a player, a map, click Attack then Defence.
> "I pick an Operator player, a map and a side. The map outline is not game art. It is drawn from where fights happen across 857 series of data. The glow is where this player's Operator kills and deaths happen. The numbered rings are the three busiest cells. Teal dots are Operator kills; diamonds are deaths while holding one."

**1:10 to 1:50. Five metrics, honestly.** Screen: the five cards; hover the confidence badge and the estimate tag.
> "Five metrics, each with its sample size and a confidence label. Operator presence, opening pick, anchor spots, utility link and re-peek. Two are marked estimate, because the data has no purchase or blind events. Anchor concentration is shown against the map norm, because on real data snipers mostly use the map's standard angles, so a high number alone proves nothing."

**1:50 to 2:20. The brief and the evidence.** Screen: the brief card, then click a cited round chip, then the round timeline, then Export briefing.
> "The counter-play brief names its source: this one was written by Muse Spark from the numbers only, and the badge says AI-written; some demo briefs are template text, and their badge says so. It can only cite rounds that were in its input. Click one and the round's positions light up on the map. A validator rejects any made-up round or number. Export gives a one-page printable briefing."

**2:20 to 2:50. How it was built and checked.** Screen: PyCharm with the Agents panel, then the evidence log, then a terminal showing `pytest -q` passing.
> "It was built inside PyCharm with a coding agent running in JetBrains Air, and Junie wrote the interface unit tests. Every session is logged, every commit is tagged by the tool that wrote it, and a second agent audited the repo from the raw data: the metrics matched, and it found validator gaps that we then closed. 99 backend tests pass."

**2:50 to 3:00. Close.** Screen: the repository page with the licence in the About box.
> "Open source, AGPL-3.0. Limits and methodology are in the repo. Thank you."

## Which profile to show at 1:50
Show 15059, lotus, both: its brief is AI-written and was read in full (evidence row 26). Check the badge says AI-written before recording. If you show a profile whose badge says Template, say so instead.

## Do not say
That Junie did more than the UI unit tests (it did one task), that a coach validated the tool, that the metrics predict anything, or that all demo briefs are AI-written (8 of 18 are template text), or that the validator proves every sentence true.


## Video as published
The published video is `Qubro_ValSniper_Demo_v3` (2:39). The narration is computer-generated (voice `am_michael`, Kokoro) and is stated as such in the video footer and the YouTube description. The picture was rendered from the real offline demo (`./demo.sh`) in a cloud copy of the project, with scripted camera and cursor moves; it is not a screen recording of the Mac. Captions are burnt in, and an `.srt` file was uploaded to YouTube.
