# FirstFinder changes

English · [Français](CHANGELOG.fr.md)

## 1.2.76 — 2026-12-23

- In English, the line with the star and the planets ("F star · Planets: …") is back at the top
  of the system card; it fell to the bottom, and disappeared in the folded overlay.
- Help brought up to date: Map, Refuel nearby, Worth a look, black holes and Wolf-Rayet, route
  history, updates.
- Shortcuts are written in the language of EDMC ("Ctrl+Shift+J" in English, "Ctrl+Maj+J" in
  French), planet types in the "Planet scans" line too, and distances on the surface radar use
  the right decimal mark. Before the game has told its language, species names follow EDMC.
- "To discover near you": the reason a system is suggested is no longer cut after 40 characters.
- Words left in French in the English interface translated (rings in Worth a look, labels of the
  route). "Go exploring" is now called Map in the settings and messages too.
- Several French sentences and tooltips corrected.

## 1.2.75 — 2026-12-23

- Auto jump: back in a neutron star system where the FSD had already been supercharged
  before, the next step was targeted at once without waiting for the new supercharge. A jump
  now always clears the supercharge.

## 1.2.74 — 2026-12-23

- Black hole hunt: a probable with an ordinary star (TTS, B…) no longer makes the star check
  type the next boxel into the galaxy map search, on top of the next name (odd names with 1 or
  2 letters).
- End of a hunt started while waiting for the supercharge on a neutron star: the next step is
  targeted again (range ×4) instead of the route being recalculated.

## 1.2.73 — 2026-12-23
- Map: when it opens, the view is framed on the current route (your position and the steps left, up to the end).

## 1.2.72 — 2026-12-23
- The "Nearest refuel" button is now "Refuel nearby", and it swapped places with "Map": "Map" is now right of ✕, "Refuel nearby" in the second row.

## 1.2.71 — 2026-12-23
- Buttons renamed: the "Map" button (where to sell nearby) is now "Nearest refuel", and its window is titled "Refuel nearby". "Go exploring" is now "Map".
- In the map, a "Route" heading sits above Near, Medium, Far and Manual.

## 1.2.70 — 2026-12-23
- "Go exploring" map: the whole current route is drawn (steps already done in dark, the rest in pink, next step circled), with the number of steps and the distance left. The route end stays marked.
- Saved routes window: the selected route is shown on a map (start, steps, end). Wheel to zoom, drag to move, double-click to see the whole route again.

## 1.2.68 — 2026-12-22

- « Go exploring » map: the end of the current route is shown (pink square with its name and
  distance, dotted line from your position).

## 1.2.67 — 2026-12-22

- Black holes window: one list with the black holes and Wolf-Rayet found by FirstFinder (kept)
  and those already discovered by players (Spansh, within 500 ly). Each line shows the kind
  (Black hole / Wolf-Rayet) and a badge UNDISCOVERED / ALREADY DISCOVERED / VISITED BY YOU.
  Two boxes, « Undiscovered » and « Already discovered », filter the list (remembered). ✕
  removes a found star from the list.

## 1.2.66 — 2026-12-22

- Black hole hunt (Alt+n on a probable): a mass letter whose learned chance is under 2 % is
  skipped (f boxels at the moment), at most 2 names per boxel and 15 names per hunt (before:
  40). On 22/12, 30 of 39 names were f boxels at 1 %.
- Every black hole and Wolf-Rayet seen by the game is now kept (data file), even after a
  restart; if not visited yet it comes back in « To discover near you ».
- « Go » on a black hole or Wolf-Rayet of the black holes window plots a fast route (no
  neutron highway, not economical), without changing the route setting.

## 1.2.65 — 2026-12-22

- The end-of-hunt panel « NO BLACK HOLE OR WOLF-RAYET FOUND » now stays really visible for at
  least 3.5 s (time while it is hidden, galaxy map or game in the background, does not count).
  The route resumes only after it. « BLACK HOLE FOUND » stays visible at least 3 s.

## 1.2.64 — 2026-12-22

- Auto jump, fuel: on a neutron star the fuel check ran before the supercharge and judged the
  boosted jump to be « several jumps », so it was skipped at every star (8 neutron stars in a
  row, 32 t down to 1.8 t). A supercharge being waited for now counts as a boosted jump, and the
  detour to scoop starts when you would arrive with less than two full jumps of fuel.

## 1.2.63 — 2026-12-22

- « Go exploring »: destinations are checked for a permit before leaving. A system the game has
  refused (remembered in `donnees/permis.json`), or a guessed name right next to it, is never
  proposed: the next suggestion is shown. An area where Spansh knows a permit-locked system asks
  for a second « Go » (you may own the permit). Note: a pristine permit-locked system is unknown
  to the databases, it is only learned when the game refuses it.

## 1.2.62 — 2026-12-22

- The « Copy #1 » button (and Ctrl+number in the EDMC window) copies to the clipboard again.
  Since 1.2.58 nothing was copied when auto-targeting was on. Targeting in game still leaves
  the clipboard alone.

## 1.2.61 — 2026-12-22

- « Calculate » works again with the destination of a long voyage (1.2.59 kept the voyage and
  calculated nothing).
- A destination refused by Spansh (unknown, or needing a permit) is replaced by the nearest known
  system that needs no permit. Long voyage: after two refusals in the same sector (area under
  permit), the neighbour is taken in another sector, 3 tries at most.

## 1.2.60 — 2026-12-21

- Auto jump: when the galaxy map opens, the game may plot its route again toward a destination of
  the current route (for example the end of a long voyage). This was taken for a detour chosen by
  the player: auto jump stopped and the galaxy map stayed open. The targeting now carries on.

## 1.2.59 — 2026-12-21

- Auto jump: a long route (thousands of light years) can take the game more than 10 s to plot.
  FirstFinder now waits longer, depending on the distance, and no longer presses Select again,
  which erased the route that had just arrived.
- « Calculate » with the destination of a long voyage keeps the voyage (it used to replace it with
  a Spansh route to the nearest known system).
- Long voyage: a step the game will not plot (guessed name missing, or a system that needs a
  permit) is replaced by the nearest system known to Spansh (150 ly at most), then targeted.

## 1.2.58 — 2026-12-21

- The clipboard is no longer used by the auto-targeting: system names are typed as Unicode
  characters in the galaxy map search (no « @ » even on an AZERTY keyboard), and Alt+n no longer
  copies the name. Shift+1 types the last name when it is not in the clipboard.

## 1.2.57 — 2026-12-21

- Auto jump targeted steps already passed: after a step was replaced, a new targeting could start
  during the jump, or from a route that had already been replaced. This extra targeting (1.2.53)
  is removed; arriving at the original system of a replaced step still counts.
- Neutron star: on arrival, before the supercharge, a step 0.3 ly beyond the boosted range
  started a new route calculation that ignored the supercharge. The decision now waits for the
  supercharge, with a 1 % tolerance; if the step is really out of reach, the route is replotted
  with the supercharge.

## 1.2.56 — 2026-12-21

- Late route to an ordinary probable while the auto jump is off: the game target you had before
  the hunt is plotted again (otherwise a message asks you to choose another destination). Before,
  the late route stayed and could be followed by mistake.
- A late route is also recognised after EDMC has been restarted.

## 1.2.55 — 2026-12-21

- A route plotted late by the game towards an ordinary probable (often when the galaxy map is
  reopened) is now replaced: the next route step is plotted with a long press (a new route)
  instead of being only targeted, so the game no longer comes back to the late route.

## 1.2.54 — 2026-12-21

- Auto jump cut by mistake: when a name was not found, the "Target system" icon could target the
  next jump of the route already plotted in the game, which was taken for a detour chosen by
  you. Every system of that route now counts as FirstFinder's own.
- Auto jump resumed off the route, near the destination: the destination was taken as already
  reached and nothing was targeted. The destination is now targeted; if no step is left, a
  message says so.

## 1.2.53 — 2026-12-21

- Auto jump stopped after arriving at a step that had just been replaced (by a scoopable star):
  the old step was still targeted, and on arrival FirstFinder no longer recognised it. Arrival at
  the original system of a replaced step now counts, and when the next step is replaced, auto
  jump targets the new one.

## 1.2.52 — 2026-12-21

- Auto jump at a neutron star: on arrival, before the supercharge, the next step (boosted jump)
  was taken as out of range and a new route calculation started. Targeting then waited for it,
  about 20 seconds after the supercharge. The coming supercharge now counts: targeting is back
  to about 3 seconds after it.

## 1.2.51 — 2026-12-21

- Auto jump did not restart: the route calculation waited behind the many name checks sent to
  Spansh (probable rare stars). Route calculations now go first. If Spansh fails or is paused,
  auto jump targets the planned step anyway (the game plots the jumps in between).

## 1.2.50 — 2026-12-21

- Auto jump at a neutron star that is not a neutron step of the route (Auto mode, replacement
  system): it targeted the next step right away. It now waits for the FSD supercharge, as on a
  neutron route, then replots with a boosted first jump and targets about 3 seconds after the
  supercharge.

## 1.2.49 — 2026-12-21

- Probables already tried and not found by the game are no longer proposed again after EDMC is
  restarted (before, they were only skipped until the restart).
- What is learned about pasting names in the galaxy map is kept between restarts. Before, after
  each restart every probable was pasted, then typed again letter by letter (~21 s per name).

## 1.2.48 — 2026-12-21

- New box « Automatic range » under the probables range (unticked by default). The range then
  starts at 500 ly, grows by 100 ly every 30 s while the database checks are idle, and shrinks
  (down to 300 ly) when they are overloaded. The range setting becomes the maximum.

## 1.2.47 — 2026-12-21

- Probable black holes / Wolf-Rayet: range now set in Settings > To discover (100 to 1000 ly,
  1000 by default; it was 500 ly fixed). Twice as many f, g, h boxels are watched at 1000 ly.

## 1.2.46 — 2026-12-21

- Settings > To discover: black holes and Wolf-Rayet each have two boxes, « undiscovered » and
  « already discovered ». Tick one or both. Already discovered ones (the nearest within 500 ly,
  from Spansh, or seen by the game) are shown in grey on the rare line. Default: undiscovered
  only, as before. No sound for a kind whose « undiscovered » box is unticked.

## 1.2.45 — 2026-12-21

- After a black hole / Wolf-Rayet hunt (Alt+n on a probable line) with no rare star and no route
  to resume, the game target you had before the hunt is targeted again. Before, the game route
  still led to the last ordinary star found (often a B star).

## 1.2.44 — 2026-12-21

- When a black hole / Wolf-Rayet hunt (Alt+n on a probable line) has tried every name without
  finding one, the galaxy map now closes by itself, even if you had opened it, and a panel says
  « NO BLACK HOLE OR WOLF-RAYET FOUND » with the number of names tried, for 3.5 seconds. Then the
  route's auto jump resumes.
- Probables far away (several jumps) can have their route plotted by the game well after
  FirstFinder gave up on them. That late route used to replace your current route. Now: if it
  leads to a black hole or a Wolf-Rayet, a « BLACK HOLE FOUND » panel shows, the game route is
  kept and the auto jump pauses; otherwise the late route is ignored and your route stays. The
  learned chances are corrected (the name was not « not found »).

## 1.2.43 — 2026-12-21

- When a black hole / Wolf-Rayet hunt ends without finding one (no probable left, same key
  pressed again, or galaxy map closed), the route's auto jump resumes by itself. If a rare star is
  found, the auto jump stays paused so you can go there.

## 1.2.42 — 2026-12-21

- Probable black holes / Wolf-Rayet are checked much faster: they go to the front of the check
  queue, ahead of ordinary guessed systems, and Spansh's answer is enough (EDSM, limited to 20
  requests a minute and shared with the bubble searches, was the bottleneck).

## 1.2.41 — 2026-12-21

- A probable black hole / Wolf-Rayet still « checking… » can now be targeted with its shortcut:
  before, the key did nothing until the databases answered (only a message in the EDMC window).

## 1.2.40 — 2026-12-21

- Probable black holes / Wolf-Rayet could stay « checking… » forever: they were removed from the
  database check queue at each jump (too far from the new system) and were refused when the queue
  was full. They now stay in the queue and are checked first.
- Hunt, faster again: when a name does not exist, the long press clears the route already
  plotted; FirstFinder now takes it as the answer at once instead of waiting, and only replots
  your route.

## 1.2.39 — 2026-12-21

- Black hole / Wolf-Rayet hunt, faster: for each probable, the wait for the search results is
  1.2 s at most and the wait for the map camera 1.5 s (instead of up to 3.5 s and 3 s).

## 1.2.38 — 2026-12-21

- Black hole / Wolf-Rayet hunt: the shortcut of the probable line (Alt+2) now tries probables one
  after the other until a black hole or a Wolf-Rayet is found, the galaxy map is closed, or you
  press the same key again (40 names at most). An ordinary star is skipped instead of keeping
  the route.
- Faster: when a number does not exist in a boxel (for example « f0 »), the following numbers
  are not tried either, and each probable waits 2.5 s for the game's answer instead of 4 s.

## 1.2.37 — 2026-12-21

- Guessed boxels: after a name without a dash such as « Pha Aeb OA-Z b0 », the next name was
  guessed as « b0-1 », which does not exist (about 70 s lost targeting it). It is now « b1 ».

## 1.2.36 — 2026-12-20

- Auto-targeting: the system name is now pasted (Ctrl+V) in the galaxy map search instead of
  being typed letter by letter, which sometimes inserted stray characters such as « @ ». If the
  game ignores the paste, the name is typed again, and FirstFinder remembers which way works.
- Probable black holes / Wolf-Rayet: a name the game does not confirm is only skipped until
  EDMC restarts; its whole boxel is no longer dropped for good.
- Galaxy map: when you click a black hole or a Wolf-Rayet (for example with the map's star type
  filter), a banner tells at once whether it is UNDISCOVERED (with its sound), ALREADY
  DISCOVERED, or still being checked.
- Probables: one try per Alt+n. Each targeted probable is noted (not found, ordinary star, black
  hole / Wolf-Rayet) and FirstFinder learns the real chance of each mass letter; the line shows it
  (≈30 %) and the best chance comes first.

## 1.2.35 — 2026-12-20

- Route card: on a step of several jumps (for example towards a rare star), the number of jumps
  left stayed frozen until arrival (5 jumps all the way). It is now counted again from your
  position after each jump.

## 1.2.34 — 2026-12-20

- Black hole and Wolf-Rayet sounds: they now play when the star is really listed as
  undiscovered (unknown to the databases), no longer as soon as the game shows it. A star
  targeted or on a route plotted in the galaxy map rings as soon as the check is done, even
  when the overlay is hidden.

## 1.2.33 — 2026-12-20

- To discover near you: black holes, Wolf-Rayet and probables now take a single line (a confirmed
  Wolf-Rayet first, then a confirmed black hole, otherwise the nearest probable), in 2nd place (Alt+2), shown even when the overlay is folded. With 3 results, they used to
  fill every line and the systems to discover disappeared. The next one shows up once the first
  is visited or dropped.

## 1.2.32 — 2026-12-20

- Auto jump: a long route (supercharged FSD) can take more than 4 seconds to plot; the
  confirmation came just after and the targeting was counted as failed. FirstFinder now waits
  up to 6 seconds for a plotted route.

## 1.2.31 — 2026-12-20

- Probable black holes / Wolf-Rayet (Alt+n): a name the game does not know (empty boxel) is
  dropped for good and only other probable names are tried, 3 at most. Before, the search went
  on with ordinary guessed boxels (up to 15 names) and the galaxy map stayed open.

## 1.2.30 — 2026-12-20

- Auto jump: a system just beyond the jump range (here 82.97 ly for 82.77 ly with 8 t of cargo)
  was taken as reachable in one jump and only targeted, without a route, so the game refused to
  jump. The range check now keeps a small safety margin, and a system out of range is always
  reached by plotting a route.

## 1.2.29 — 2026-12-20

- Probable black holes and Wolf-Rayet (◇ PROBABLE) watched all the time around you: guessed
  names of the nearest f, g and h boxels touching a 500 ly sphere, unknown to the databases,
  with an approximate distance and Alt+n shortcuts. The mass letter of a name gives the size of
  its main star (known black holes: 36 % e, 36 % f, 20 % g, 7 % h; Wolf-Rayet: 92 % h). Once
  targeted, the game gives the real star: rare = confirmed with its sound, otherwise dropped.
- Help: new paragraph on how and when black holes and Wolf-Rayet are spotted.
- "To discover" tab: box for the probable ones.

## 1.2.28 — 2026-12-20

- Auto jump: fix for 1.2.26. Right after a jump, a route still plotted in the game was dropped
  and the end of the route (out of range) was targeted directly, so the game refused to jump
  ("not enough fuel"). A route saved by the game now only counts as stale when it was written
  before the game was last loaded.

## 1.2.27 — 2026-12-20

- Black holes and Wolf-Rayet stars to discover: they come first in "To discover near you"
  with their own mark (● BLACK HOLE, ✦ WOLF-RAYET). Those seen by the game (route plotted in
  the galaxy map, targeted system) and unknown to the databases are marked "probably
  undiscovered" and get the first Alt+1, Alt+2… shortcuts.
- A sound for each new black hole (low note falling) and each new Wolf-Rayet (two bright notes
  rising), once per star.
- New "To discover" settings tab (Advanced): choose what the card shows (undiscovered, partial,
  guessed names, black holes, Wolf-Rayet, or only black holes and Wolf-Rayet) and the two sounds.
- The "Black holes, Wolf-Rayet" window (from "Worth a look") also lists Wolf-Rayet stars.

## 1.2.26 — 2026-12-20

- Auto jump after restarting the game: the route saved by the game (NavRoute.json) from the
  previous session was taken as still plotted, so nothing was targeted and you had to plot the
  route again in the galaxy map. It now counts only if the game really has a destination on it.

## 1.2.25 — 2026-12-20

- Detour: when you target a system yourself outside the route (even while auto jump is typing
  the next step), auto jump stops ("Auto jump stopped: detour to …"). The route is kept;
  the "target now" shortcut resumes it from where you are.
- Auto jump is faster: the pause between typing the system name and choosing the result was
  3.5 s every time. It now starts at 1.5 s and adapts by itself (1 to 3.5 s): it gets shorter
  after each confirmed target and longer when the game did not confirm.
- Fuel on a neutron highway: when the next neutron star is one jump away, not scoopable, and
  you would arrive with less than a full jump of fuel, auto jump now targets the nearest
  scoopable star instead, then goes back to the route. (Real case: 6 neutron stars in a row,
  27.8 t down to 1.9 t.)
- Automatic FSS: in a system already discovered, it opens only if the databases are missing
  bodies. Before, it opened in almost every known system.
- Overlay: hidden as soon as another window is active. The game is now recognised by its own
  window, not by the title (a folder or web page named "Elite Dangerous" kept the overlay).
- "Worth a look": a megaship shows its name and its distance from arrival when Spansh knows it,
  otherwise "position: navigation panel".
- EDMC window: long sentences wrap at the width of the button bar (up to "Worth a look").
- Stacked cards (vertical mode, galaxy map): the system panel is as wide as the cards below it.
- Updates: once a day at most, FirstFinder checks the latest version on GitHub. If a newer one
  exists, the EDMC window says so and More ▾ > "Update to version …" downloads and installs it
  (your data folder is kept, the old version is saved in donnees/maj); then restart EDMC.
  More ▾ > "Check for updates" checks right away.

## 1.2.24 — 2026-12-20

- "Black holes nearby" button in the "Worth a look" window: black holes within 500 ly.
  "Known to Spansh" lists those already visited; "Seen by the game" lists the black holes on
  the route plotted in the galaxy map or the targeted system, checked against the databases
  ("unknown to the databases: probably undiscovered"). "Go" plots the route.
- Undiscovered black holes are in no database: filter the galaxy map by star type (black
  holes), then target one or plot a route.
- "Worth a look" (overlay) shows the black holes of the game route (★★) until you reach them.

## 1.2.23 — 2026-12-17

- English interface: no more French words when EDMC is in English. Theme names, numeric keypad
  keys in shortcuts (End, Down, Left…), relevance (high, medium, low), the Analysis tab
  filters, the EDAstro and "Spansh only" notes in the EDMC window, "width" and "unknown
  position" on the exploration map, atmospheres in "Worth a look" (nitrogen, iron…) and the
  installation error message are now translated. Your saved theme does not change.
- Decimal numbers follow the language: "2.1 M" in English, "2,1 M" in French.
- French: 91 sentences get their accents back; "route only" is translated.
- Analysis tab filters: "not checked" and "pending" filter boxels again (in English they had no
  effect).
- README (English and French): the 3 levels of "Worth a look", the "Worth a look" button and
  the "♥ Support" link. The change log now exists in English (this file) and French
  (CHANGELOG.fr.md).

## 1.2.22 — 2026-12-17

- "Worth a look" folded fits on one line: "Worth a look ★★ Mars 831 ls", without the number of
  points or the detail.
- "Worth a look" unfolded: the detail sticks to the name on its line (before, it started after
  the longest name, far to the right); the frame is narrower.
- Neutron highway fuel alert fixed: when the route plotted by the game to the step has been
  checked and is enough (neutron star included), the worst-case alert disappears. Without a
  plotted route it says "Fuel to check" instead of "refuel before jumping".

## 1.2.21 — 2026-12-17

- "Worth a look" in the overlay: 10 points at most, then a line "+n more: "Worth a look" button
  in EDMC".
- New "Worth a look" button in the EDMC window, right of "Map": it opens the full list of points
  of the current system, ranked by interest, updated every 2 s.

## 1.2.20 — 2026-12-17

- "Worth a look": a must-see site (Thargoid, Guardian…) stays shown, marked "here", while you are
  on its planet. Before, it disappeared as soon as you probed or approached it, just when you were
  looking for it. It leaves when you leave the planet. Other points still disappear once visited.

## 1.2.19 — 2026-12-17

- "Worth a look" card ranked in 4 levels that never mix: ★★★ must-see (Guardian sites, Thargoid
  sites, Titan, non-human signal, notable stellar phenomenon), ★★ rare (earth-like, water world,
  ammonia world, terraformable, black hole, exotic, neutron, Wolf-Rayet and carbon stars),
  ★ worth a look (megaship, installation, listening post, tourist beacon, high grade emissions,
  close orbits, rings seen from the ground, oxygen atmosphere), then the rest without a star.
  Within a level: most interesting first, then closest. Folded, the card always shows a must-see
  site if there is one.
- Sound: only must-see sites play a sound, once per site, as soon as the game reports them
  (signal, FSS scan, probe), even during the FSS or with cards hidden. An earth-like world no
  longer plays two sounds.
- New must-see sound: three soft, low, falling notes.

## 1.2.18 — 2026-12-17

- French wording of the cards reviewed (refuel, neutron cone), never the same word twice in an
  alert.
- Plurals computed from the number ("1 jump", "4 jumps") instead of "jump(s)", in English too.
- Decimal comma everywhere in French; 76 French sentences fixed.

## 1.2.17 — 2026-12-16

- Auto jump: the first try waits for the game's search to finish (3.5 s) before choosing the
  result. Before, it often picked a result that was still greyed out.
- Auto jump: if the name is still not found, a third try types the characters themselves,
  whatever the Windows keyboard language (an English keyboard gave "@" instead of a digit). The
  keyboard language is written in the log at each entry.
- Auto jump: a screenshot (game in the background for less than 2.5 s) no longer stops it; no key
  is sent until the game is back.
- Route card: the detail wraps instead of being cut; short boosted jump text.
- Help: keep the same keyboard language in Windows while playing.

## 1.2.16 — 2026-12-16

- Auto FSS (experimental option) on a neutron star: waits for the FSD supercharge, opens about
  3 s later, reads the spectrum and closes; the auto jump then targets the next step. "Target
  now" (Ctrl+Shift+J) cancels a pending FSS. Nothing changes on other stars.
- Settings: "♥ Support" link in the top bar (Ko-fi page, opened in the browser).

## 1.2.15 — 2026-12-16

- Auto jump: when the game does not confirm a name, a slower second try is made (map closed and
  reopened, 3.5 s wait for the results).
- Neutron highway: if a step stays not found, the game route is plotted to the next step (the
  missing step is dropped). Before, the auto jump stopped.
- Auto jump: about 3 s pause after the FSD supercharge before opening the galaxy map.
- Name entry: if Ctrl or Alt is held (keys that unfold the overlay), typing waits until it is
  released (4 s at most), otherwise it stops. Ctrl+Alt = AltGr gave "@" characters.
- Fuel: when you must scoop before jumping to go on, a red line says so in the Route card, even
  folded. The auto jump is no longer blocked by this check.

## 1.2.14 — 2026-12-16

- Auto jump: when the route plotted in the game already goes to the next step (for example after
  restarting EDMC in the middle of a neutron route), the plugin no longer retargets it.
  Confirming that system again in the galaxy map cleared the route instead.
- Safety net: if the route is cleared anyway right after confirming, one more long press plots it
  again instead of giving up.

## 1.2.13 — 2026-12-16

- Auto jump on a neutron highway: the next neutron star is targeted again. The fuel check of
  1.1.42 used the whole distance to it (388 ly for a 92 ly range) and stopped the auto jump; it
  now only applies to single-jump steps.
- New check on the route actually plotted by the game (NavRoute): fuel simulated jump by jump,
  refuel assumed on each scoopable star (K G B F O A M). If you would arrive on a non-scoopable
  star with less than one jump of fuel, or run dry: alert and nearest scoopable star. Nothing is
  blocked.

## 1.2.12 — 2026-12-16

- Biology: each species name is written in the real colour of the plant to look for on the
  ground. The colour is predicted from the parent star (or the elements, for species that depend
  on them), then replaced by the colour noted by the game after the first sample. When several
  colours are possible, the name stays white with one small dot per colour (3 at most).

## 1.2.11 — 2026-12-16

- Auto jump on a route plotted in the game map: once the auto jump (Ctrl+Shift+J) targets a step
  of that route, it takes it over and targets the following steps too, waiting for the
  supercharge on neutron stars.

## 1.2.10 — 2026-12-16

- Auto jump: a choice shortcut (Alt+n, Ctrl+n or Shift+n) pauses it. The chosen system is
  targeted and the route is kept. The overlay shows "Auto jump paused: Ctrl+Shift+J to resume".
- Ctrl+Shift+J after a pause resumes from where you are: it targets the nearest step ahead, or
  recalculates if the next step is out of range.

## 1.2.9 — 2026-12-16

- Targeting shortcuts in a galaxy map already opened by the player: the search starts directly in
  that map, which stays open at the end. The route's automatic targeting still waits for the map
  to be closed.
- Help: the table of chances by distance is replaced by a rule of thumb.

## 1.2.8 — 2026-12-16

- Auto FSS (experimental option): also opens in partial systems, when the honk finds less than
  100 % of the bodies.
- Route: a short route plotted in the galaxy map (1 or 2 jumps to a nearby system) no longer
  replaces the current route to another destination; it is a detour.
- Galaxy map: unfolded cards are placed further right (9 % of the screen width) so they no longer
  cover the game's icon column.

## 1.2.7 — 2026-12-15

- Neutron route mode: it could be replaced by the old Auto route after a recalculation; only the
  current route is now saved as active. A saved neutron highway is kept as is when EDMC restarts.
- Route calculation: a calculation that ends after a newer one is discarded; ✕ also cancels the
  recalculation planned at restart.
- Fuel: the search for a refuel along the route did not see nearby known scoopable stars in
  dense areas; a small search by distance is added when a refuel is needed.
- Auto jump stopped for lack of fuel: the message gives the nearest scoopable star in range.
- Alt+1 (boxel search, galaxy map open): when the game does not know a guessed name, no "blind"
  key is sent any more (before, it could click in the ship panel). The search stops if the map
  closes.
- Galaxy map (new option, ticked by default): cards are hidden so they do not cover the map; hold
  Ctrl, Alt or Shift to see them unfolded on the left.

## 1.2.6 — 2026-12-15

- Route mode menu: the tick mark is written after the label (with Windows scaling above 100 %,
  Tk's tick covered the first letter).

## 1.2.5 — 2026-12-15

- Auto jump: when the game cannot find a route step, it is replaced by a nearby system in range of
  the current and next steps, and the auto jump goes on. One try only; the final destination is
  never replaced.

## 1.2.4 — 2026-12-15

- Auto jump: when the game does not target a replaced step, the original step is targeted
  instead if fuel allows. A name the game did not target is copied to the clipboard.

## 1.2.1 to 1.2.3 — 2026-12-15

- Help: "Where to find pristine systems" moved right after "What is it for?", with fixed
  reference figures for all players.

## 1.2.0 — 2026-12-15

- Multilingual: the plugin texts are now in English with a full French translation
  (`L10n/fr.strings`). The language follows EDMC's, so Windows' by default. Names coming from the
  game always follow the game language.
- "Sell nearby" map: two boxes "Universal Cartographics" and "Vista Genomics", ticked by default.
- Stations the game showed under construction, damaged or under repair are skipped until they
  work again.

## 1.1.48 — 2026-12-15

- The bubble also starts when you appear in a system (game login, carrier jump), not only after
  a jump.

## 1.1.46 to 1.1.47 — 2026-12-15

- Help completed and corrected ("Worth a look", experimental options, shortcuts that follow your
  settings, filters, status lights, More ▾ menu…).

## 1.1.45 — 2026-12-15

- Auto paste of the next boxel after a non-scoopable star moves to Settings > Experimental, off by
  default for new installs.
- Licence: FirstFinder is published under the GNU GPL v3 (`LICENSE` file).
- Recommended install folder: `FirstFinder` (no dash or dot, EDMC rule).

## 1.1.42 to 1.1.44 — 2026-12-15

- Fuel: when the route reaches a non-scoopable step with less than 2 jumps of fuel, an extra jump
  to a known scoopable star is added. The auto jump no longer targets such a step.
- "To discover near you" shows how far the analysis has gone ("42/100 ly") with a grey, orange or
  green light.

## 1.1.41 — 2026-12-15

- More responsive EDMC window: background updates are grouped (one every 150 ms at most) and
  lines are only rebuilt when their text changed (it could freeze for 13-14 s).

## 1.1.39 to 1.1.40 — 2026-12-15

- New "Experimental" settings tab (Advanced mode) with a warning: auto jump, chained boxel search,
  automatic discovery scanner, automatic FSS and emergency game close. These options press game
  keys for you; Frontier's rules forbid automation in principle. All are off on a new install.
- The emergency close is refused in danger, in an interdiction, or in combat against another
  player.

## 1.1.31 to 1.1.38 — 2026-12-15

- Fewer requests to Spansh (60 detailed systems per analysis at most), lower default limits.
- New installs get sensible defaults; every setting never saved gets its default at first start.
- Freeze watchdog: if the EDMC window stops responding for 12 s, the plugin writes what each
  thread was doing to the log and to `donnees/gels/`.
- Supercharged FSD is read back from the journal after an EDMC restart; the route is recalculated
  with a x4 first jump.
- Status lights on the Route and "To discover near you" cards.

## 1.1.22 to 1.1.30 — 2026-12-14

- New "Sell nearby" window (now the "Map" button): nearest stations and fleet carriers that buy
  both exploration data and exobiology, with a mini map (zoom, drag), Sol, and "Go" for each.
- "Plotting…" shown in the overlay during a route calculation.
- The FSS no longer opens by itself when the honk already found everything.

## 1.1.7 to 1.1.21 — 2026-12-14

- FSS spectrum recalibrated on real scans (earth-like, water and ammonia worlds).
- Automatic discovery scanner: remembers the right fire group per ship, switches the HUD to
  Analysis mode first, waits for you to come back to the game.
- Biology names shown as in the game, in the game's language.
- Probe mapping (DSS): the system panel with its biology stays visible, probed planet first.
- "Shown banners" block in the settings; planet numbers written "#7".

## 1.1.0 to 1.1.6 — 2026-12-13

- Route: a step is only replaced by something better; known steps can be replaced by guessed
  boxels.
- Faster bubble while travelling (Spansh first, EDSM in parallel), guessed names shown at once as
  "★ TO CHECK".
- With the auto jump, names are no longer copied to the clipboard on each arrival.

## 1.0.0 — 2026-12-12

First stable version, tested in game.

## Before 1.0 (summary)

- 0.70 to 0.74: Simple and Advanced settings, "To discover near you" card, "Go exploring" window
  with a galaxy map, themes with their own card look, layout per ship.
- 0.60 to 0.69: important worlds in colour, soft discovery sounds, folded and unfolded overlay,
  "Worth a look" card, star type filter, clipboard kept out of the Windows history.
- 0.50 to 0.59: FSS bar reading to guess the planet types, centred horizontal overlay, automatic
  FSS, "Signals" filter.
- 0.40 to 0.49: fuel alert, real chances of a system being undiscovered, automatic targeting in
  the galaxy map, "UNDISCOVERED SYSTEM" banner, biology in undiscovered systems.
- 0.30 to 0.39: surface radar for biology samples, species and planet values, jump-by-jump route
  with Spansh, detours to systems to discover, neutron highway.
- 0.1 to 0.29: search for undiscovered and partial systems (EDSM, Spansh, EDAstro), category
  filters, overlay, global shortcuts, data kept in `donnees/`.
