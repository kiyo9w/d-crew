# Design system

Branch `ui-ux-design-system`: UI/UX, design system and Japanese copy. Tokens and components live in `server/rshift/static/rshift.css`; there is no build step.

## Rules

- **Quiet chrome, rich content.** The grid, the numbers and the next action carry the colour. No resting shadows, no coloured strips on card edges, no decorative pills.
- **Colour means one thing.**
  - Ink `--ink`: the primary button, focus rings and the current selection (rail item, area tab, today marker, the chosen option row).
  - Teal `--accent`: the brand mark and scheduled work in data (work cells, assigned bars, timeline spans).
  - Green `--ok`: done. Amber `--amber`: not finished yet (unconfirmed month, unsent changes). Red `--bad`: problems (shortage, rule violations). Blue `--blue`: more than needed.
  - Saturday blue and Sunday red day labels follow the Japanese calendar convention and always appear next to the weekday, so colour is never the only signal. Charts that already use red and blue for shortage and surplus, such as the HOME week chart, keep their day labels neutral.
- **Contrast.** Status text meets 4.5:1 on its soft background (`--ok` #18723f, `--amber` #8f5b00, `--bad` #b8352f).
- **Semantic tokens only.** `--canvas --surface --ink(-2,-3) --hairline(-2,-strong) --accent(-ink,-soft,-wash)`. Use `--bad` for problems, not the former `--warn` alias.
- **Type and touch.** 14px manager, 16px staff, `tabular-nums` for numbers. Staff tap targets are at least 44px. Radio buttons and checkboxes are exempt from the 44px rule because their whole label row is the target. Manager controls grow to 40px on coarse pointers, with 16px inputs.
- **Japanese line breaks.** `word-break: auto-phrase` and `text-wrap: pretty` are on. When the phrase model still splits a word (下｜書き), reword the sentence rather than forcing breaks with markup.
- **Numbers and units in English and Vietnamese.** Catalog strings join a number to its unit with a no-break space (U+00A0), so "17 ngày" or "6 h" never splits across two lines.
- **Buttons.** One `.btn.primary` per view, chosen by state, and none when the right move is to wait: next month's シフト自動作成 stays secondary while requests are still open. Labels name the outcome: 確定してスタッフに通知, 申請する.
- **Status line.** Scheduling pages say under the title what is true now and what comes next: requests still open (with the count and the deadline), no shifts yet, draft, or confirmed.
- **Decision queue.** 要対応 on HOME lists only what needs the manager now. Each row is one sentence with a verb button (確認する, 読む): short-staffed days in the next 7 days, an unconfirmed month, rule violations, open vacancies and unread messages. When nothing is pending it says so instead of listing zeros.
- **Navigation.** Month and day stepping uses ‹ › buttons with 前月/翌月 or 前日/翌日 as the accessible name (`.stepper` on manager pages).
- **Copy.** です/ます in body text, noun phrases on buttons, one term per concept: 申請 for sending requests (提出 is retired), シフト希望, 必要人時, 確定. Name the things that changed instead of counting them: 「6日(水)、7日(木)」 rather than 「2日を変更しました」, which also reads as "the 2nd".
- **Shared phones.** The staff header shows the signed-in name on every page, and the home card says whose next shift it is. Logout is the first action in 設定. Private staff pages must not be restored from cache after logout.
- **Choices on phones.** Two or three exclusive options are full-width rows (`.choice`) with the selected row outlined in ink, not bare radio buttons.

## What changed

| Area | Change |
|---|---|
| Name | The app calls itself D-Crew: top bar, login, password and maintenance pages, page titles and the mark's SVG title (owner decision 2026-12-07, PARITY M-10). R-Shift remains only where the docs describe the product this rebuild comes from, and in existing code comments. |
| Shell | Icon rail gains labels; each area shows its pages as tabs (`AREA_TABS` in `routes_mgr.py`), so no screen is reachable only from HOME. |
| Manager HOME | 要対応 comes first. A short day opens the staffing gaps and available candidates. HQ can see the queue across stores without switching context. The next-month cycle and its request progress stay on HOME. |
| Monthly grid | Before early publishing, managers see the deadline and counts for missing requests, short days and notification recipients. They can publish with or without notifying staff. Auto-create reports coverage and short days without putting employee details in the URL. In a confirmed month, managers can ask staff first without changing the roster, or save the change and notify them. |
| Vacancy | The recipient count includes only staff who have notifications on and no scheduled work or day-off request on the selected date. Filling a vacancy does not publish the month. |
| Staff sign-in | Browser login opens ホーム and accepts the same staff ID with uppercase letters or full-width characters. Native app ticket landing is unchanged. |
| Staff home | Date and store, a card that says whose next shift it is, request status, and upcoming shifts with weekdays. Off days are muted. |
| Staff request | Weekday defaults stay prefilled. Compact times such as `1530` become `15:30`; impossible times stop submission and the form retains edits. The receipt tells staff which month they sent and how many work and off days it includes. |
| Staff settings | Logout is visible first. Notification choices save on change. The password fields stack with full-width inputs. |
| Staff shift and work | Each work-day row opens the tasks for that day. The work day shows a proportional timeline above the task list. |
| Narrow screens | The manager topbar drops the wordmark at 320px. The HOME cycle wraps to two columns and request time fields move under the date. Controls grow on touch screens; sticky bars leave room for keyboard focus. |
| Steppers and dates | Steppers use the same previous and next controls, with accessible names. Monthly headers distinguish Japanese public holidays from neutral event and demand labels. |
| Daily and heatmaps | The timeline fills the page width and scrolls inside its card on a phone. Task labels use a legible foreground; stronger heatmap colour marks a larger shortfall. |
| English and Vietnamese | Time ranges use an en dash and number–unit pairs stay together. Settings, task hours, compliance and vacancy labels use consistent terms. |

The calendar uses the [Cabinet Office’s published holiday list](https://www8.cao.go.jp/chosei/shukujitsu/syukujitsu.csv), currently covering 1955–2027. Refresh the bundled dates when the office publishes the next year’s list, normally in February.

[When I Work](https://help.wheniwork.com/articles/publishing-the-schedule-computer/) separates releasing a schedule from deciding who to notify, and [limits open-shift notifications to eligible staff](https://help.wheniwork.com/articles/publishing-openshifts/). D-Crew uses those decisions without adding a publishing wizard. [Airシフト](https://faq.airshift.jp/hc/ja/articles/20082260407065) saves each date before submitting the period. D-Crew keeps the prefilled list and one Submit action: the audit walk completed the common request edit in five taps.

## Not done yet

- Daily timeline: the need rows are still a strip of numbers. A ▲▼ mark or a small bar per slot would make shortages easier to scan.
- HOME week chart: showing shortage and surplus as bars below and above a zero line would read faster than paired bars.
- Vocabulary: スタッフ and 従業員 both name the same people; pick one per audience.
- Manager pages on a phone: the rail becomes a bottom bar of six items, and which six belong there needs a decision.
- Files page layout (cramped template table, pre-existing).
- The header comment in `rshift.css` predates the ink/teal split and still calls teal the selection colour. It stays until someone asks to remove it, per the repository's comment rule.
- `sloplint` leftovers: pre-existing spacing off the 4px scale.

## Checks

- `scripts/verify.sh <run-id>` (pytest + UI walk at 1440×900 and 390×844) must stay green in two consecutive runs.
- `tests/test_i18n.py` covers every new string in en and vi.
- Before merging layout changes, load the changed pages at 320px in ja, en and vi and confirm nothing scrolls sideways.
