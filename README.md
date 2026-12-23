<p align="center"><img src="docs/images/banner-en.jpg" alt="FirstFinder" width="100%"></p>

<p align="center"><b>English</b> · <a href="README.fr.md">Français</a></p>

FirstFinder is an [EDMarketConnector](https://github.com/EDCD/EDMarketConnector) plugin for
explorers. It looks for the systems that nobody has discovered yet, or only partly, around you and
along your route, and shows in the game what is left to do where you are.

**[Download the latest release](https://github.com/firstfinder-ed/FirstFinder/releases/latest)** · [Installation](#installation) · [Changes](CHANGELOG.md)

FirstFinder is in English and French and follows the language of EDMC. The game pictures are real
screenshots whose cards were redrawn in English with the current version; the windows show example systems.

## In the cockpit

FirstFinder draws its cards over the game, on the left, without any other plugin. Here, after a jump into a known system whose planets have biology:

<img src="docs/images/overlay-exploration.jpg" alt="FirstFinder cards over the cockpit" width="100%">

<table>
<tr>
<td width="292" valign="top"><img src="docs/images/card-system.png" alt="System card" width="292"></td>
<td valign="top">
<b>System</b><br><br>
The star, the bodies by type, then the biology: <b>up to 7.6 M cr</b> to earn here. Each line is a
planet: <code>2 0/1 ≤1.9 M (+map 55 k): Bacterium (2)</code> means planet 2, no species sampled
out of 1, worth up to 1.9 M, plus 55 k for mapping it, two possible Bacterium species.<br><br>
The last line adds up the planet scans still to do and what they pay. By default the card is folded to the essentials: hold <kbd>Ctrl</kbd>, <kbd>Alt</kbd> or
<kbd>Shift</kbd> to unfold every card.
</td>
</tr>
</table>

<table>
<tr>
<td width="360" valign="top"><img src="docs/images/card-to-discover.png" alt="To discover near you" width="360"></td>
<td valign="top">
<b>To discover near you</b><br><br>
Systems within 100 ly. <b>○ Undiscovered</b>: known to the databases but never
claimed, the first discovery can still be yours. <b>◐ Partial</b>: someone came, but here 5 planets
with signals were never mapped.<br><br>
<kbd>Ctrl</kbd>+<kbd>1</kbd> to <kbd>5</kbd> copies a name, ready to paste in the galaxy map.
</td>
</tr>
</table>

<table>
<tr>
<td width="360" valign="top"><img src="docs/images/card-to-discover-2.png" alt="Unknown systems" width="360"></td>
<td valign="top">
<b>★ Unknown</b> systems are names worked out from the galaxy grid that no
database knows: <kbd>Alt</kbd>+<kbd>1</kbd> copies them. The <b>chance of being pristine</b> comes
from your own arrivals and from the density of the sector.<br><br>
The line <b>◇ Probable</b> is a guessed name that may be a black hole or a Wolf-Rayet star, see below.
</td>
</tr>
</table>

<table>
<tr>
<td width="288" valign="top"><img src="docs/images/card-route.png" alt="Route card" width="288"></td>
<td valign="top">
<b>Route</b><br><br>
The next steps to the destination (here Sol), with what to do at each one: <b>NEUTRON</b>, scoop the
cone first, then a boosted jump.<br><br>
<kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>1</kbd> to <kbd>3</kbd> copies a step, <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>J</kbd> targets the next one. The bottom line sums up the trip: 2,721 ly
in 20 jumps.<br><br>
On the neutron highway, FirstFinder watches the tank and adds a stop at a scoopable star before it runs low. If you
target another system yourself, the route waits for you.
</td>
</tr>
</table>

## Black holes and Wolf-Rayet stars

The rarest stars get their own line, always visible, even when the cards are folded.

<table>
<tr>
<td width="360" valign="top"><img src="docs/images/card-black-hole.png" alt="A black hole in the To discover card" width="360"></td>
<td valign="top">
<b>● Black hole</b> and <b>✦ Wolf-Rayet</b>: seen by the game on your route or as your target, then checked in the
databases. A sound plays when nobody has claimed it.<br><br>
<b>◇ Probable</b>: a guessed name whose mass letter (f, g or h) often holds such a star, with its estimated
chance. <kbd>Alt</kbd>+<kbd>2</kbd> on this line hunts: with the galaxy map open, FirstFinder tries the names one after the
other until it finds one, 15 names at most.
</td>
</tr>
</table>

<table>
<tr>
<td width="420" valign="top"><img src="docs/images/banner-verdict.png" alt="Verdict banners" width="420"></td>
<td valign="top">
<b>The best method</b>: in the galaxy map, filter the stars by type and click one. A banner tells you straight away
whether it is still <b>undiscovered</b> or <b>already discovered</b>.
</td>
</tr>
</table>

<p align="center"><img src="docs/images/black-holes.png" alt="Black holes and Wolf-Rayet window" width="660"></p>

The <b>Black holes, Wolf-Rayet</b> button of the Worth a look window lists those you found and those players already
know within 500 ly. Two boxes filter the list, <b>Go</b> plans a fast route, <b>✕</b> removes a star. The search range (100 to 1000 ly) and
the sounds are in Settings > Advanced > To discover.

## Worth a look

In a system with a ringed water world, the <b>Worth a look</b> card ranks what deserves a detour, in three levels.

<img src="docs/images/ringed-world.jpg" alt="Ringed water world" width="100%">

<table>
<tr>
<td width="386" valign="top"><img src="docs/images/card-worth-a-look.png" alt="Worth a look card" width="386"></td>
<td valign="top">
<b>★★★</b> must-see: Guardian and Thargoid sites, Titans, non-human signals, notable stellar
phenomena. Only these play a sound.<br>
<b>★★</b> rare: earth-like, water and ammonia worlds, terraformables, black holes, neutron,
Wolf-Rayet and other exotic stars.<br>
<b>★</b> curiosities: megaships, tourist beacons, high grade emissions, very close orbits, rings
seen from the ground, oxygen atmospheres.<br>
Levels never mix; within a level, the most interesting first, then the closest.<br><br>
Folded, the card is a single line with the best point. The overlay shows 10 points at most: the
<b>Worth a look</b> button in the EDMC window lists them all.<br><br>
The distance in light seconds says how long the trip will take in supercruise. You know where to
fly before you leave the arrival star.
</td>
</tr>
</table>

## Biology, sample by sample

<img src="docs/images/bio-sampling.jpg" alt="Sampling biology on foot" width="100%">

On foot or in the SRV, the <b>Surface</b> radar appears in the top right. It shows where you took each sample and the distance needed before the next one, which depends on the genus.

In the bio lines, each species name is written in the colour of the plant you are looking for on the ground: predicted from the star (or the planet's elements), then the colour noted by the game after your first sample. When several colours are possible, the name stays white, with one small dot per colour.

<table>
<tr>
<td width="50%" valign="top" align="center"><img src="docs/images/radar-red.png" alt="Radar in red"></td>
<td width="50%" valign="top" align="center"><img src="docs/images/radar-green.png" alt="Radar in green"></td>
</tr>
<tr>
<td valign="top"><b>Too close.</b> Recepta Conditivus needs 150 m between two samples. After the first one, the circle stays red: <i>2 m / 150 m, 148 m to go</i>.</td>
<td valign="top"><b>You can sample.</b> Bacterium needs 500 m. Your trail in blue dots leads 1.8 km away from sample ① and the radar says <i>sample!</i>. The dots at the top right count the samples: 1 of 3.</td>
</tr>
</table>

The System card lists the possible species of each planet with their value, so you pick the planet worth landing on before you leave orbit.

## In the EDMC window

<p align="center"><img src="docs/images/edmc-window.png" alt="EDMC window" width="566"></p>

EDMC shows the same lists in text, with the commands.

<b>Destination</b>: type a system, choose the mode (Auto, Fast, Economical, Neutrons) and <b>Calculate</b>. In every mode but Neutrons, the route goes through systems to discover on the way.

<b>Map</b> and <b>Refuel nearby</b> open the windows below. <b>Worth a look</b> lists every point of interest of the current system. <b>Auto jump</b> is one of the experimental options. <b>More ▾</b> holds the route history, the full analysis and the updates.

## Map

Do not know where to go? This window colours the galaxy from barely visited (green) to crowded (red), and suggests three trips. Your <b>current route</b> is drawn in pink, with the steps left and the distance to the end, and the map opens framed on it.

<img src="docs/images/explore-map.png" alt="Map window" width="100%">

<b>1 Near</b>: a system that is probably pristine, a few thousand light years away (here 8,571 ly).<br>
<b>2 Medium</b> and <b>3 Far</b>: trips of about 10,000 and 40,000 ly through barely visited sectors, one way or as a loop.<br>
<b>4 Manual</b>: click anywhere on the map.<br><br>
<b>Previous / Next</b> browses other suggestions, <b>Go</b> fills in the destination and plans the route. Systems that need a permit are reported before you leave.

### Route history

<p align="center"><img src="docs/images/route-history.png" alt="Route history" width="760"></p>

<b>More ▾ > Route history</b> keeps every route. Select one to see it on the map, <b>Replay</b> to follow it again.

## Refuel nearby

<p align="center"><img src="docs/images/sell-nearest.png" alt="Refuel nearby" width="760"></p>

When your hold is full of data: the three closest <b>stations</b> and the three closest <b>fleet carriers</b> that buy it, with a landing pad big enough for your ship. Two boxes choose what you want to sell: exploration data (Universal Cartographics), biology (Vista Genomics) or both in the same place.

The map places you, the stations, the carriers and Sol. <b>Go</b> plans the route. A carrier belongs to a player: it may have moved since the date shown and may charge a fee.

## Installation

1. You need Windows and EDMarketConnector 6 or newer (tested with EDMC 6.1.2).
2. Download `FirstFinder-x.y.z.zip` from the [latest release](https://github.com/firstfinder-ed/FirstFinder/releases/latest).
3. In EDMC: File > Settings > Plugins > "Open" to open the plugins folder.
4. Unzip the archive there. You should get a folder named `FirstFinder` that contains `load.py`
   and the `firstfinder` folder. The folder name must contain no dash and no dot (EDMC rule).
5. Restart EDMC. Settings are in File > Settings > FirstFinder: Simple mode by default, Advanced
   mode to see everything. The full help is in the settings.

**Update**: once a day FirstFinder checks whether a new version is out and says so in the EDMC window;
**More ▾ > Update to version…** installs it, then restart EDMC. From version 1.2.23 or older, update by hand: replace `load.py`, `L10n` and the `firstfinder` folder. Do not touch the `donnees`
subfolder: it keeps your analyses, routes and learned settings.

No other plugin is required. EDMCModernOverlay (or EDMCOverlay) is only used by the optional
"legacy" overlay mode; by default FirstFinder draws its own overlay.


## Settings

<table>
<tr>
<td width="390" valign="top"><img src="docs/images/settings-simple.png" alt="Settings" width="390"></td>
<td valign="top">
File > Settings > FirstFinder. <b>Simple mode</b> keeps the essentials:<br><br>
<b>What you look for</b>: undiscovered systems, unmapped biology, signals on unvisited planets, rings.<br>
<b>In-game display</b>: side by side at the top or stacked on the left, text size. In the galaxy map the cards stay hidden so they do not cover the map icons: hold Ctrl, Alt or Shift to see them, on the left.<br>
<b>Cards shown</b>: each card can be turned off.<br>
<b>Route</b>: how many detours, scoopable stars only, copy the next system on arrival.<br>
<b>Accepted stars</b> (Advanced > Route): the star classes kept for the bubble, guessed boxels (Alt+1), detours and auto jump. A system found with a refused star is skipped and the next name is tried. In brown dwarf zones, tick L, T and Y, or Alt+1 finds nothing.<br>
<b>Sounds</b> and the <b>shortcuts</b> to know.<br><br>
<b>Advanced</b> shows everything else, sorted by topic, and the full help.<br><br>
FirstFinder is free. The <b>♥ Support</b> link at the top of the settings opens its Ko-fi page if you want to help.
</td>
</tr>
</table>

## Experimental options

Settings > Advanced > Experimental groups the features that press game keys for you: auto jump
after each arrival (names are typed in the search field, your clipboard is left alone), chained boxel search in the galaxy map, pasting the next boxel after a
non-scoopable star, automatic discovery scanner, automatic FSS, emergency game close.
Frontier's EULA and moderation guidelines forbid automation in principle: **these options are
off by default and you use them at your own risk.** A shortcut you press yourself can also type a name in the galaxy map (<kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>J</kbd>,
<kbd>Alt</kbd>+<kbd>1</kbd> with the map open). Everything else only reads the game journal,
the screen (FSS bar) and public databases (EDSM, Spansh, EDAstro).

## Data and privacy

All files of the plugin (bubble analyses, known systems, routes) stay in the `donnees` subfolder
of the plugin. FirstFinder sends no personal data: it only asks public services (EDSM, Spansh,
EDAstro) about systems, with request limits to spare their servers, and GitHub once a day for the
latest version number.

## Credits

FirstFinder is written for this project. The following data and ideas come from the community:

| Item | Origin | Licence |
|---|---|---|
| FSD and Guardian booster data (`fsd.json`) | EDCD coriolis-data | MIT |
| Species rules (`bio_rules.json`) | EDMC-BioScan, as distributed by ED Outrider | GPL-2.0-or-later |
| Region map (in `bio_rules.json`) | EliteDangerousRegionMap | MIT |
| Species colours (`bio_colours.json`) | EDMC-ExploData | GPL-2.0-or-later |
| Vista Genomics prices (`bio_prix.json`) | ED Outrider table | GPL-3.0 |
| How biology rules are evaluated (`biorules.py`, rewritten) | ED Outrider, following BioScan | GPL-3.0 |
| Cartographic value formula | EDDiscovery | Apache-2.0 |
| Galaxy sectors, known systems | EDAstro (online service) | — |
| System data, stations | EDSM, Spansh (online services) | — |

Thanks to their authors.

## Licence

FirstFinder is free software under the GNU GPL version 3 (see [LICENSE](LICENSE)).
Changes: [CHANGELOG.md](CHANGELOG.md).

FirstFinder is not affiliated with or endorsed by Frontier Developments.
Elite Dangerous is a trademark of Frontier Developments plc.
