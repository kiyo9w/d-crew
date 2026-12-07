# Design system

Branch `ui-ux-design-system`: UI/UX, design system and Japanese copy. Tokens and components live in `server/rshift/static/rshift.css`; there is no build step.

## Rules

- **Quiet chrome, rich content.** The grid, the numbers and the next action carry the colour. No resting shadows.
- **Colour means one thing.** Teal `--accent`: brand, selection, the one primary action per view. Red `--bad`: problems only. Amber `--amber`: not finished yet. Blue `--blue`: more than needed (and Saturdays).
- **Semantic tokens only.** `--canvas --surface --ink(-2,-3) --hairline(-2,-strong) --accent(-ink,-soft,-wash)`. The old names (`--teal`, `--line`, `--warn`) are aliases; don't use them in new code.
- **Type:** 14px manager, 16px staff (inputs ≥16px on touch); numbers use `tabular-nums`.
- **Buttons:** one `.btn.primary` per view; everything else outlined. Labels name the outcome (保存, 希望を出す).
- **States:** empty states say what's missing and the first action; errors say what failed and how to recover.
- **Copy:** です/ます in body text, noun phrases on buttons, one term per concept (シフト希望, 必要人時, 確定).

## What changed

| Area | Change |
|---|---|
| Name | The app calls itself D-Crew: top bar, login, password and maintenance pages, page titles and the mark's SVG title (owner decision 2026-12-07, PARITY M-10). R-Shift remains only where the docs describe the product this rebuild comes from, and in existing code comments. |
| Shell | Icon rail gains labels; each area shows its pages as tabs (`AREA_TABS` in `routes_mgr.py`), so no screen is reachable only from HOME. |
| Manager HOME | Leads with next month's cycle (希望の受付 → 自動作成 → 確認・調整 → 確定), who hasn't submitted, and the next 7 days of required vs scheduled person-hours. |
| Staff home | Leads with the next shift and next month's request status and deadline. |

## Not done yet

- Monthly grid: primary action by state, explanatory empty state, 過不足 as bars.
- Daily timeline: fill width, clearer need/have rows.
- Staff request form: sticky summary (出勤 n日・休み n日), unsaved-changes warning.
- Full Japanese copy pass; files page layout (cramped template table, pre-existing).

## Checks

`scripts/verify.sh <run-id>` (pytest + UI walk at 1440×900 and 390×844) must stay green.
