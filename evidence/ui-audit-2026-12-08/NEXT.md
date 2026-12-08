# UI pass 3: where it stopped (2026-12-08)

Branch `ui-ux-design-system`, local only (not pushed, no PR yet):

- `4d047d0` Call the app D-Crew on every screen (focused tests: 55 passed on its own tree)
- `7ab8c34` Turn HOME into a decision queue and tighten the staff forms (this tree passed `scripts/verify.sh` twice: runs uiux-7 and uiux-8, kept untracked under `evidence/verify/`)
- `216c121` Show time ranges with an en dash in English and Vietnamese (focused tests: 55 passed)

Still to do, in order:

1. Read the three cold-walk reports in this folder (manager desktop/phone, staff phone, design-rule and language consistency) and pick the round-3 fixes. Keep what they list under "Keep".
2. Staff request form: シフトボード / Airシフト let staff tap a date on a month calendar, see 未提出 vs 提出済み, then send. Candidate: a month calendar above the list that shows each day's state and jumps to that day's row; the list stays the form.
3. After the fixes: `scripts/verify.sh <id>` twice in a row on an idle machine (the solver tests are time-limited), then commit the run folders of that final pair.
4. PR into `main`: before = `main` (captured at /tmp/dcrew/pr/before, 89 shots), after = final branch. /tmp/dcrew/pr/prshots.py draws red/green numbered rings; it needs a scenes.py. Upload images as PR attachments (Gitea API `POST /repos/atdev/d-crew/issues/{n}/assets`; the git credential for git.verycute.me works for the API). Body follows agent-standards/core/branch-and-pr.md. Leave merging to the owner (shared branch).
5. Remove `evidence/ui-pass-2/` and the intermediate verify runs once the PR carries the final evidence.

## Round 3 priorities from the three reports

Fix the data and privacy bugs first, then the flows, then the polish.

1. **Data and privacy bugs**
   - Staff time input: `1530` is saved as 1530:00, and `abc` gives a 500 error. Use stepped time pickers, or parse HH:MM and check the range in `timeutil.parse_hm` (staff 1, 3).
   - Login ID: normalize it (NFKC, trim, lowercase) and set `autocapitalize="none"` (staff 2).
   - Staff pages: send `Cache-Control: no-store` and reload on `pageshow`, so Back after logout doesn't show the previous person's screens (staff 4).
   - Auto-create result: stop putting employee names in the `kpi=` URL parameter, and say the result in plain words (manager 9).
2. **Manager flows**
   - Ask for confirmation before confirming and notifying while requests are still open (manager 1).
   - Make the shortage item open a fix panel with the short slots and candidates (manager 2).
   - In a confirmed month, offer "ask first" or "notify" when editing a cell (manager 3).
   - Send vacancy pushes only to staff who are free that day (manager 4).
   - Show every store on the HQ home (manager 8).
3. **Staff flows**
   - Put logout at the top of 設定 (staff 5).
   - Save the notification choice as soon as it changes (staff 6).
   - Make the success message say what was sent (staff 7).
   - Land on ホーム after login (staff 8).
   - Make each whole row on シフト the link (staff 12, consistency 8).
4. **Accessibility**
   - Pick the text colour on task chips, heatmap cells and bands by contrast (consistency 1).
   - Set `--ink-3` to #65737a (consistency 2).
   - Give manager controls 40px targets on touch screens (consistency 7).
   - Add `scroll-padding` so focus isn't hidden under sticky bars (consistency 6).
   - Name the ‹ › controls (consistency 9).
   - Use U+00A0 in every `{n} unit` string (consistency 3).
5. **Copy and visual consistency**
   - The 設定 title reads "Set" (consistency 4, staff 9).
   - Unify terms (consistency 16).
   - Fix the Vietnamese 「Chỉ sửa…」 line (staff 13).
   - Rework the heatmap colour scale (manager 6).
   - Fix the header colours: holidays red, 閑散/繁忙 neutral (manager 11).
   - Right-align the `/mgr/rules` and `/mgr/analysis` headers (manager 5).
   - Make `.stat.neg` actually turn red (consistency 12).
   - Remove the old tokens `--teal` and `--warn` (consistency 13).
   - Use one month stepper everywhere (consistency 11).
   - Keep one primary button per view (consistency 5).
   - Change help.html:9 and daily.html:26 to use the catalog dash.
