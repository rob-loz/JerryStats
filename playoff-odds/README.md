# Handover: Dock Round the Clock playoff odds

Fantasy football (Sleeper) playoff odds and strength-of-schedule page for my league, rebuilt each week from Sleeper's data. This file has everything a new chat needs to carry on: league details, method, all scores to date, the update script and the weekly routine.

**Files that go with this handover**
- `README.md`: this file
- `odds.py`: the simulation and page-update script (in this folder)
- `index.html`: the current page, also live in my GitHub Pages repo at `playoff-odds/index.html`

**Status:** up to date after week 11 of 15 (checked against Sleeper's season totals on 25 Nov 2026). Next step: add week 12.

## Starter prompt for the new chat

> I'm continuing a project from another Claude account. Read README.md, odds.py and index.html in the playoff-odds folder. Each week I'll give you the Sleeper matchups link for the latest round. Add the scores to odds.py, run it against index.html, check the totals against the rosters endpoint, and give me the updated index.html and a short summary of who moved.

## League

- Sleeper league ID: `1394925469593255936`
- 10 teams. Regular season is weeks 1 to 15. The top 4 make the playoffs, starting week 16.
- Standings are ordered by wins, then points for (Sleeper's default).
- I'm Rob, and my team is the **Tusken Raiders**. I don't want my team highlighted on the page.

| roster_id | Team | Owner |
|---|---|---|
| 1 | Trey's Team of Tegrity | Morbs |
| 2 | Shacksonville Shaguars | Joel |
| 3 | Tusken Raiders | Rob |
| 4 | Ya Ball Zach Ertz | Jarrad |
| 5 | Fitzycent199 | Cam |
| 6 | MurderMurderGATTACA | Jum |
| 7 | Purf Silly Turtles | Kenneth |
| 8 | Bogan Bucs | Adam |
| 9 | deanoss4 | Dean |
| 10 | Seconded Slingers | Dan |

## Data source (Sleeper API only)

All data comes from Sleeper's public API, with no other sources:

- Weekly scores and pairings: `https://api.sleeper.app/v1/league/1394925469593255936/matchups/<week>`. Each entry has `roster_id`, `matchup_id` (the two teams sharing one played each other) and `points`.
- Season totals for checking: `https://api.sleeper.app/v1/league/1394925469593255936/rosters` (`settings.fpts` + `fpts_decimal`, `fpts_against`, and `metadata.record` such as "WLWLL").
- League settings: `https://api.sleeper.app/v1/league/1394925469593255936` (`playoff_week_start` = 16).

Things to watch out for:
- **Stale copies.** Web fetch tools can return an old cached copy saved part-way through a round, with tiny or zero scores. Adding a dummy query such as `?v=2` (then `?v=3` and so on) forces a fresh copy, and Sleeper ignores it.
- **Check before trusting.** After adding a week, check that each team's summed weekly points match `fpts.fpts_decimal` from rosters and that results match `metadata.record`. Every week so far matches exactly.
- **Timing.** The scoreboard has final scores after Monday night's NFL game (Tuesday morning, Sydney time). The rosters totals update a little later.
- In the old account Claude could only open links I pasted. A new account may be able to fetch them directly.

## Method

- **Team rating:** points per game pulled toward the league average. After n games, a team's own average counts for n/(n+10) of the rating. K = 10 comes from this season's data: weekly scores swing about 25 points, far more than the real gaps between teams.
- **Simulation:** each remaining week, every team's score is drawn from Normal(rating, 25). Winners are decided by those scores, and the final order is by wins, then points for. The season is replayed 50,000 times (seed 100 + week, so the history stays stable when re-run).
- **Outputs:** top 4 chance (1st to 4th), bottom 4 chance (7th to 10th), chance of each finishing position, projected wins and win chance for each remaining game.
- **Played SoS:** points scored against per game, where rank 1 means the toughest. **Remaining SoS:** average rating of the remaining opponents, where rank 1 means the hardest.
- **History:** the whole simulation is repeated as at the end of each week, using only the results known then. This drives the trend charts.
- We switched from an earlier method (which blended in season max points) because Sleeper only gives max points as a season total. This method keeps every week consistent.

## The page (index.html)

One self-contained file with the data built in. It loads d3 7.8.5 from cdnjs for the trend charts. Sections, top to bottom:
1. Title, "After week N of 15", most likely top 4 and bottom 4, and the biggest mover this week.
2. **Playoff odds and strength of schedule** table: team, owner, W-L, Pts / gm, against / gm, played SoS rank, remaining SoS and rank, Top 4 (with bar), Top 4 vs last week, Bottom 4 (with bar) and projected wins. A line under 4th marks the playoff cut.
3. **Path to the playoffs:** two tables, one for making the top 4 and one for avoiding the bottom 4. For each team: the chance of the outcome if it wins 0, 1, 2 or all of its remaining games (read from the same 50,000 simulated seasons, so it already allows for the other games), a short "What it takes" verdict, and the single remaining game that moves its chance the most. Clinched, eliminated, safe and stuck-in-the-bottom-4 are exact, checked against every possible set of remaining results rather than simulated. `odds.py` builds this data (the `path` block in `window.__DATA`) each week.
4. **How the odds have moved:** a small chart per team with top 4 (green) and bottom 4 (red) lines by week. Buttons switch between Both, Top 4 and Bottom 4. Tap or hover shows that week's record and both chances.
5. **Chance of each finishing position** heatmap (1st to 10th).
6. **Remaining fixtures and win chances:** opponent and win chance per week.
7. A collapsible "How the odds are worked out" section.

Design decisions I asked for (keep these):
- No highlighting of the Tusken Raiders anywhere.
- On mobile, the team-name column stays fixed while tables scroll sideways, and long names wrap.
- Pts / gm cells are shaded by rank: dark green for the best, through amber, to dark red for the worst, with white text.
- The 1st to 10th headers and the Week columns' headers are centred.
- Each trend chart shows both current values as "Top 4: X%" and "Bottom 4: Y%" (with colons), plus "After wk N · W-L".
- It works in light and dark mode.

## Weekly update routine

1. Fetch `matchups/<new week>` (add `?v=2` if the scores look partial).
2. In `odds.py`, add the week to `WEEKS` as `(roster_id, matchup_id, points)` for all 10 teams, and delete that week from `FUTURE`.
3. Run `python3 odds.py index.html` (needs numpy). This prints the summary, writes the JSON files and updates the page in place: the data, "After week N", the fixtures columns and the method text.
4. Fetch `rosters` (with `?v=N` if needed) and check the totals and records match.
5. Upload the new `index.html` over `playoff-odds/index.html` in the GitHub repo. GitHub Pages republishes it within a minute or two.

After week 15 there are no fixtures left, so the script skips the page update. The playoffs aren't modelled yet.

## Current snapshot (after week 11)

| Team | W-L | Top 4 | vs wk 10 | Bottom 4 |
|---|---|---|---|---|
| Purf Silly Turtles | 11-0 | >99.9% | 0 | 0% |
| Shacksonville Shaguars | 6-5 | 79% | −8.3 | 4% |
| deanoss4 | 6-5 | 66% | +15.5 | 7% |
| Trey's Team of Tegrity | 6-5 | 65% | +18.0 | 7% |
| Seconded Slingers | 6-5 | 51% | −3.2 | 12% |
| MurderMurderGATTACA | 4-7 | 19% | +7.9 | 53% |
| Bogan Bucs | 5-6 | 13% | −12.2 | 53% |
| Fitzycent199 | 3-8 | 3% | −5.5 | 87% |
| Ya Ball Zach Ertz | 4-7 | 2% | −5.8 | 86% |
| Tusken Raiders | 4-7 | 2% | −6.2 | 90% |

Remaining fixtures (roster_ids): week 12 2v3, 8v10, 4v7, 6v9, 1v5 · week 13 2v8, 3v4, 6v10, 1v7, 5v9 · week 14 2v4, 6v8, 1v3, 5v10, 7v9 · week 15 1v4, 2v6, 5v8, 3v9, 7v10.

## Not carried over

The interactive dashboard version of the page lives in my old account and won't move with me. The GitHub page is the copy to keep using.
