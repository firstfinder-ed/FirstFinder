# FirstFinder changes

English · [Français](CHANGELOG.fr.md)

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
