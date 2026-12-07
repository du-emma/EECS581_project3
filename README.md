# Grocery Rush

A shopping and delivery game: navigate a grocery store, collect the items on a customer's list, and deliver them before time runs out. Built with Python and pygame.

Each day has eight orders. The clipboard marks the last order; after its results, choose to return to the menu or continue to a new day with eight more orders.

## Running the game

```
pip install -r requirements.txt
python main.py
```

## Grocery database (Sprint 2 / R7)

Aisles and items are stored in a local SQLite file: `data/grocery.db`.

- Edit the hardcoded lists in `data/db.py` (`AISLES` / `ITEMS`)
- Delete `data/grocery.db` (or call `reset_db()`) to rebuild from those lists
- Built-in `sqlite3` — no Docker, MySQL install, or extra packages

```
py -3 -c "from data.items import get_all_items; print(len(get_all_items()), 'items')"
```

## Music and sound effects

`audio.py` watches the game state and plays music/sounds automatically, so screens don't need any audio code. Volume follows the Settings screen.

All audio is synthesized from scratch by `tools/make_sounds.py` (no downloaded files). The generated `.wav` files are committed in `assets/music/` and `assets/sounds/`; only re-run the script (needs `pip install numpy`) if you change a sound.

## Sprint 1 ownership

| Person | Files |
|---|---|
| Arpa | `main.py`, `game_state.py`, `data/avatars.py`, `screens/base_screen.py`, `main_menu.py`, `instructions.py`, `settings_screen.py`, `avatar_select.py`, `components/avatar.py` |
| Megan | `assets/`, `screens/store_page.py`, `components/button.py`, `components/hud_placeholders.py` |
| Ellie | `data/aisles.py`, `screens/aisle_view.py`, `components/store_map.py`, `components/aisle.py`, `components/shelf.py` |
| Serom | `docs/` |

`config.py` is shared — agree on changes as a team.

## Folders

- `screens/` — full pages (main menu, store page, aisle view, ...)
- `components/` — smaller pieces drawn inside screens (buttons, aisles, avatar, ...)
- `data/` — lists of avatars and aisles
- `assets/` — images and fonts

## Screen flow

Main menu → Avatar select → Store page → click an aisle → Aisle view (empty shelves) → back to store

Each file has a comment at the top describing what goes in it and who owns it.

## Workflow

Make a branch for your work (e.g. `git checkout -b ellie-aisles`), push it, and open a pull request into `main`.
