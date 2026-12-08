You're picking up D-Crew's UI/UX work where the last session stopped. D-Crew is a shift-scheduling web app for Japanese stores: FastAPI + Jinja2 + SQLite, OR-Tools CP-SAT, no build step. Your goal is to land round 3 of the UI pass on the branch `ui-ux-design-system`, then open a PR into `main` with before/after images. The owner already asked for that PR. Push the branch and open the PR when the work is verified, but don't merge it: the branch is shared with another developer.

## Where things stand

- **Repo:** `~/Documents/Projects/reverse-engineer/targets/web/d-crew`. The remote is `https://git.verycute.me/atdev/d-crew` (public Gitea), and you have push rights.
- **Local commits:** three sit on top of `75e2797`, a teammate's i18n commit. None are pushed.
  - `4d047d0` renames the app to D-Crew on every screen. `scripts/verify.sh` now fails if "R-Shift" appears in templates, catalogs or static files.
  - `7ab8c34` is UI pass 2. That tree passed `scripts/verify.sh` twice in a row.
  - `216c121` uses an en dash for time ranges in English and Vietnamese, via the catalog key `〜`.
- **Untracked:** `evidence/ui-pass-2/` and `evidence/verify/run-uiux-7`, `run-uiux-8`. These are older evidence. Leave them out of the PR and delete them at the end.
- **Audit:** three independent critics walked the app cold on 2026-12-08: a manager on desktop and phone, a part-timer on a shared phone, and a check of design rules, the three languages and the CSS. Their reports and a ranked fix list are in `evidence/ui-audit-2026-12-08/`. Start with `NEXT.md`.

## Read first

- `AGENTS.md`: never add comments to code, and leave existing comments alone unless asked.
- `README.md`.
- `docs/DESIGN.md`, "Rules" section.
- `docs/I18N.md`.
- `evidence/ui-audit-2026-12-08/NEXT.md` and the three `REPORT-*.md` files.
- `~/Documents/Projects/agent-standards/core/branch-and-pr.md`, for the PR shape.

## What to do

1. **Fix the data and privacy bugs first.** All four are confirmed by the critics.
   - Staff time entry: `1530` is saved as 1530:00, and `abc` returns a 500 error (`timeutil.parse_hm`). Use stepped time choices with recent ranges as shortcuts, or at least parse HH:MM, check the range and show the form again with the error.
   - Login ID: normalize it (NFKC, trim, lowercase) and add `autocapitalize="none"`.
   - Staff pages: send `Cache-Control: no-store` and reload on `pageshow`, so Back after logout doesn't show the previous person's screens.
   - Auto-create result: stop putting employee names in the `kpi=` URL, and state the result in plain words.
2. **Fix the rest of `NEXT.md` → "Round 3 priorities", in order.**
   - Manager flow: a confirm step before confirming and notifying while requests are open, and a shortage item that leads to a fix.
   - Staff flow: logout at the top of 設定.
   - Accessibility: contrast and touch sizes.
   - Copy and visual consistency.
   - Skip the month-calendar idea in step 2 of `NEXT.md`. The staff critic found the list form fast (5 taps), so the time entry is the real problem.
3. **Commit in small steps with plain sentence subjects**, like the existing history. End each message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
4. **Verify.**
   - Run the focused tests after each change (`cd tests && ../.venv/bin/python -m pytest -q test_i18n.py test_staff.py test_contract.py`).
   - Look at the changed pages in headless Playwright at 1440, 390 and 320, in ja, en and vi, with no sideways overflow and no console errors.
   - Finally run `scripts/verify.sh <id>` twice in a row and get PASS both times. Check `uptime` first, because the solver tests have a time limit and fail when the machine is busy.
   - Commit those two run folders. Update `docs/DESIGN.md`: the "What changed" table and the "Not done yet" list.
5. **Make the before/after images.**
   - Before is `main`: `git archive origin/main | tar -x -C /tmp/...`.
   - After is the final branch.
   - Seed each one and serve it on its own port with `RSHIFT_NOW=2026-12-04T12:00:00`.
   - Capture the same scenes on both:
     - Manager: HOME, the monthly grid for 2027-01, daily, manager on a phone, and login.
     - Staff: home, request, shift and settings.
   - Crop tightly. Draw red numbered rings on Before and green rings with the same numbers on After.
   - `/tmp/dcrew/pr/prshots.py` does this if `/tmp` still has it. It needs a `scenes.py` with the scene list.
6. **Open the PR.**
   - Push `ui-ux-design-system`.
   - Use the Gitea API at `https://git.verycute.me/api/v1`. Authenticate with git's stored credential for git.verycute.me (`git credential fill`), and never print it.
   - Create the PR: `POST /repos/atdev/d-crew/pulls` with head `ui-ux-design-system` and base `main`.
   - Upload each image: `POST /repos/atdev/d-crew/issues/{n}/assets`, multipart field `attachment`.
   - Put the returned URLs into the body: `PATCH /repos/atdev/d-crew/pulls/{n}`.
   - Body, per the standard:
     - A plain title and a one-line opener.
     - A `| Before | After |` table.
     - A `<details>` block with the numbered notes, the check command and its result.
   - Afterwards, read the PR back to confirm the images render and the head commit is your last one.

## Running the app

- **Seed:** `cd server && RSHIFT_DB=/tmp/x.sqlite RSHIFT_NOW=2026-12-04T12:00:00 ../.venv/bin/python -c "from rshift import seed; seed.demo()"`
- **Serve:** `RSHIFT_DB=/tmp/x.sqlite RSHIFT_NOW=... ../.venv/bin/python -m uvicorn rshift.app:app --port 8077`
- **Address:** open `http://demo.localhost:8077/`.
- **Logins:** the password for every account is `demo1234`.
  - `tokyo01` is a manager. `hq01` sees all stores.
  - Staff are `s0001`–`s0040`; `s0003` has already sent requests.
  - The form fields are `login_id` and `login_pass`.
- **Restart** the server after any Python or catalog change.
- **Catalogs** (`server/rshift/locales/{en,vi}.json`) use Japanese source strings as keys. Write them with `json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True)+"\n"`. Join a number to its unit with U+00A0.
- **zsh:** `rm -f name*` with no match aborts a `&&` chain, so name files explicitly.
- **Browser:** headless only, in a fresh profile. Never open a visible browser window.
