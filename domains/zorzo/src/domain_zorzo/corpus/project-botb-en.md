---
doc_key: project-botb-en
title: Battle of the Bits — robot combat game in the browser
kind: project_doc
lang: en
authority: 2
source_url: https://github.com/battle-of-the-bits
updated: 2026-11-28
reviewed_by_owner: false
---
# Battle of the Bits — robot combat game in the browser

Battle of the Bits is a personal project of André's: a free 3D robot combat game that runs in the browser,
with no download and no account needed, live at botb.run. The player configures a robot, watches two
autonomous robots fight in a 3D arena, and exports the clip of the battle to share. The game is available
in English, Portuguese and Spanish. Its source code is closed; a public GitHub organization
(github.com/battle-of-the-bits) describes it and takes bug reports and feature ideas.

## How it plays

- **Three robot types:** Hammerbot (high-power strikes), Spinner (gyroscopic blade) and Flipper (hydraulic
  launch).
- **Customization:** four attribute sliders (armor, power, speed, battery) within a shared build budget, a
  fight style (Aggressive, Balanced or Counter) and eight colors. Up to five robots can be saved to a
  profile and reused across battles.
- **Clip export:** the battle is recorded in the browser, with the 3D scene and the HUD (names, HP bars,
  winner banner) in one video, ready to share. The exported clip is the game's main mechanic.

## Modes

- **AI vs AI:** configure both robots, watch the battle and export the clip.
- **Human vs AI:** the player drives Robot A with WASD or the arrow keys.
- **VS Friend:** share a room link; each player builds a robot and the battle runs live.
- **Live arena:** a host opens an arena and shares its code or link, the audience joins from their own
  devices, and battles run one after another against a champion with a live scoreboard.

## Technology, in short

The front end is plain JavaScript with Three.js, with no framework and no build step. The backend runs on
Cloudflare: Pages and Workers at the edge, a D1 (SQLite) database for users, robots and battle history,
Durable Objects for the live WebSocket rooms, and Google sign-in. Battles are deterministic, so the same
battle plays out the same way across browsers and operating systems. The game is a PWA, installable on
Android and iOS and playable offline after the first load, and a Playwright suite tests it across seven
screen sizes, from a small phone to Full HD.

## Status

The game is live at botb.run. It is a weekend project, "built on weekends, shipped when it feels right",
in the words of its public page. Features listed there as planned: public arenas where anyone can
challenge a published robot, a global leaderboard, robot unlocks from ranked wins, programmable robots
whose behavior is written in JavaScript, and, in the long term, ranked online multiplayer.
