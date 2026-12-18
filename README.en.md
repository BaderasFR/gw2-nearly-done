# The Finisher — Guild Wars 2

[🇫🇷 Français](README.md) · 🇬🇧 English

A free tool for the **Guild Wars 2** community: from your (read-only) API key, it lists **all your in-progress achievements**, ranked by how close they are to done, so you can decide what to finish first.

## What it does

- Analyses every started achievement (not only the ones that give skins).
- Computes a **0–100 priority** (progress, amount left, achievement points, rewards, cost) whose **weighting you can tune** in the report.
- Shows the **next tier**, **AP left** and **rewards** (items, titles, mastery points, coins).
- Lists **missing collection elements** and estimates the **cost to finish** (instant-buy Trading Post price, including skins and minis).
- **All / PvE / PvP / WvW / Hall of Monuments** tabs (Hall of Monuments, with two separate sections as in game: "Monuments: Guild Wars 2" for GW2 → GW3 and "Monuments: Guild Wars" for GW1 → GW2) and filters: search, category, subcategory, minimum progress, maximum cost, with reward, mastery points, repeatables, pinned, hidden.
- **Pinned and hidden** achievements are remembered in your browser.
- **Illustrated rewards**: item icons (border by rarity), titles (the game's official crown, also shown next to the achievement name), mastery points (official icon for each region), coins as in the Dénicheur, and a **hover tooltip** on items (description, bonuses, rarity, type, level, Trading Post price).
- **Wiki links**: the achievement name opens the wiki in your language, and a small **FR ↗** (or EN ↗) link opens the other wiki, handy when the page doesn't exist in your language. For the original Hall of Monuments achievements (GW1 → GW2), the English link goes straight to the wiki's "Title" page, at the title's anchor (for example `Title#Chosen`).
- **Adjustable layout**: number of columns (Auto, 1 to 4), remembered.
- **Self-contained HTML** report (a single file) with built-in **CSV export**, automatic dark/light theme and **French / English** interface, in the same style as [The Dénicheur](https://github.com/BaderasFR/gw2-cheap-unlocks).

## Quick start (Windows)

1. Download `LeFinisseur.exe` from the [Releases](../../releases/latest) page.
2. Create an API key at <https://account.arena.net/applications> with the **`account`** and **`progression`** permissions.
3. Double-click `LeFinisseur.exe`, pick the language, paste the key: the report opens in your browser.

> **Windows SmartScreen / antivirus:** the executable is unsigned, so Windows may show "Windows protected your PC". Click *More info* then *Run anyway*. The full source code is public in this repository, and the executable is built automatically by GitHub Actions from that code.

The first run takes longer (cache building, 1–3 minutes when skin collections need pricing). Later runs are fast.

## 🔐 API key safety

- The key is **read-only** and is **never stored** by the tool nor written into the report.
- **Never** paste it in a public message, chat or video. If it was exposed, delete it on ArenaNet's site and create a new one.
- Input is **visible** so that pasting works in the Windows console: don't show your screen at that moment.
- The HTML report does not contain your key but **reflects your account**: avoid sharing it as is.

## Command line (Python 3.8+, no dependency)

```powershell
python gw2_nearly_done.py                          # interactive mode
python gw2_nearly_done.py --lang en --csv
$env:GW2_API_KEY = "your_key"; python gw2_nearly_done.py --no-open
```

| Option | Effect |
|---|---|
| `--lang fr\|en` | Interface, names and messages language |
| `--key KEY` | API key (otherwise `GW2_API_KEY` variable, otherwise prompt) |
| `--output FILE` | Output HTML file |
| `--csv` | Also write a timestamped CSV |
| `--modes pve` (or `pvp`, `wvw`, `hom`) | Tab shown at start (otherwise "All") |
| `--include-repeatable` | Show repeatables by default |
| `--include-resets` | Include daily, weekly, monthly |
| `--include-uncategorized` | Keep achievements without a category ("?" subcategory, excluded by default) |
| `--include-historical` | Keep the "Historical", "Legacy PvP Seasons" and "Bonus Events" categories (excluded by default) |
| `--wvw-cat NAME` / `--pvp-cat NAME` / `--hom-cat NAME` | Force a category to WvW / PvP / Hall of Monuments (repeatable) |
| `--no-prices` | Don't query the Trading Post (no costs) |
| `--no-skin-prices` | Don't price skins (avoids building the index) |
| `--cost-max-items N` | Price collections with at most N missing elements (100) |
| `--max-bits N` | Missing elements listed per achievement (15) |
| `--refresh` | Rebuild caches |
| `--cache-dir DIR` | Cache files folder |
| `--no-open` | Don't open the browser |
| `--version` | Show the version |

## How the priority is computed

A weighted average, 0 to 100, of five criteria: **progress** (%), **little left to do** (logarithmic scale of the remaining amount), **AP left** (capped at 10), **reward** (item, title or mastery) and **low cost**. Default weights: 60 / 20 / 15 / 5 / 0. Tune them in the "Score weighting" panel; they are remembered.

## Files created (next to the program)

- `gw2_finisseur.html`: the report (overwritten at each run; keep this name to keep your pins).
- `gw2_finisseur_cache_fr.json` / `_en.json`: mostly static data, **14 days** (both languages are used for the wiki links). Prices are always fetched fresh.
- `gw2_finisseur_skins.json`: skin → Trading Post items index, **30 days**.

All of them can be deleted safely.

## Known limitations

- **Estimated cost:** instant-buy Trading Post price, without crafting or inventory. Non-tradable elements (and gem store skins, which the API doesn't link to an item) are not priced.
- **Categories:** the API has no "expansion" field; the first filter (categories) uses the achievement groups returned by the API, which often match expansions, and the second (subcategories) uses their categories.
- **PvE / PvP / WvW / Hall of Monuments:** classification follows the game's categories: PvP = achievements of the "Player vs. Player" category, WvW = those of "World vs. World", Hall of Monuments = the two "Monuments" categories, everything else = PvE. The API's `Pvp` flag is not used because it mixes achievements. If a category is misclassified, use `--wvw-cat`, `--pvp-cat` or `--hom-cat`, or open an issue. The Hall of Monuments only contains the "Monuments: Guild Wars" and "Monuments: Guild Wars 2" categories; Hall of Monuments objectives (Fundamentals, PvP, WvW) stay in the PvE / PvP / WvW tabs like regular achievements. An achievement listed in several categories is placed in its regular category. New Hall of Monuments categories planned for 2027 are picked up automatically: if an achievement has no known category, the index is refreshed (at most every 6 hours). After a game update that changes objectives, run with `--refresh`.
- **"Historical", "Legacy PvP Seasons" and "Bonus Events":** these categories (achievements that can no longer be completed or are temporary) are entirely excluded by default.

## Troubleshooting

- **"API key rejected":** check the `account` and `progression` permissions and copy the whole key.
- **Empty report:** no started achievement matches the filters, or the minimum progress is too high.
- **Missing icons:** they load from the game's servers, so an internet connection is needed.
- **Building the executable (optional):** double-click `build_exe.bat` (Python 3.12 recommended). The official executable is already built by GitHub on each release.

## License

[MIT](LICENSE). Fan project, not affiliated with ArenaNet or NCSOFT. Guild Wars 2 is a trademark of ArenaNet.
