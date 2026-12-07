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
- **Semantic tokens only.** `--canvas --surface --ink(-2,-3) --hairline(-2,-strong) --accent(-ink,-soft,-wash)`. The old names (`--teal`, `--line`, `--warn`) are aliases; don't use them in new code.
- **Type and touch.** 14px manager, 16px staff, `tabular-nums` for numbers. Staff tap targets are at least 44px. Radio buttons and checkboxes are exempt from the 44px rule because their whole label row is the target. Manager controls grow to 40px on coarse pointers, with 16px inputs.
- **Japanese line breaks.** `word-break: auto-phrase` and `text-wrap: pretty` are on. When the phrase model still splits a word (下｜書き), reword the sentence rather than forcing breaks with markup.
- **Numbers and units in English and Vietnamese.** Catalog strings join a number to its unit with a no-break space (U+00A0), so "17 ngày" or "6 h" never splits across two lines.
- **Buttons.** One `.btn.primary` per view, chosen by state, and none when the right move is to wait: next month's シフト自動作成 stays secondary while requests are still open. Labels name the outcome: 確定してスタッフに通知, 申請する.
- **Status line.** Scheduling pages say under the title what is true now and what comes next: requests still open (with the count and the deadline), no shifts yet, draft, or confirmed.
- **Decision queue.** 要対応 on HOME lists only what needs the manager now. Each row is one sentence with a verb button (確認する, 読む): short-staffed days in the next 7 days, an unconfirmed month, rule violations, open vacancies and unread messages. When nothing is pending it says so instead of listing zeros.
- **Navigation.** Month and day stepping uses ‹ › buttons with 前月/翌月 or 前日/翌日 as the accessible name (`.stepper` on manager pages).
- **Copy.** です/ます in body text, noun phrases on buttons, one term per concept: 申請 for sending requests (提出 is retired), シフト希望, 必要人時, 確定. Name the things that changed instead of counting them: 「6日(水)、7日(木)」 rather than 「2日を変更しました」, which also reads as "the 2nd".
- **Shared phones.** The staff header shows the signed-in name on every page, and the home card says whose next shift it is. Logout lives only in 設定, out of reach of gloved taps.
- **Choices on phones.** Two or three exclusive options are full-width rows (`.choice`) with the selected row outlined in ink, not bare radio buttons.

## What changed

| Area | Change |
|---|---|
| Name | The app calls itself D-Crew: top bar, login, password and maintenance pages, page titles and the mark's SVG title (owner decision 2026-12-07, PARITY M-10). R-Shift remains only where the docs describe the product this rebuild comes from, and in existing code comments. |
| Shell | Icon rail gains labels; each area shows its pages as tabs (`AREA_TABS` in `routes_mgr.py`), so no screen is reachable only from HOME. |
| Manager HOME | 要対応 comes first as a decision queue. Next month's cycle (希望の受付 → 自動作成 → 確認・調整 → 確定) follows, with who hasn't sent requests and a link that opens the monthly grid with requests shown. The week chart compares required and scheduled person-hours, with weekday and headcount on two lines so the bars line up in every language. The stage pill and the column of 完了 pills are gone; a finished tutorial folds to one ✓ line. |
| Monthly grid | Status line under the title. The primary action follows the state: シフト自動作成 once requests close, 確定してスタッフに通知 when a draft exists. Re-running auto-create keeps hand-edited cells. The 過不足 row has a small bar per day, today is marked, event days show the full label (イベント instead of the clipped-looking イベ), and in English and Vietnamese the legend explains the holiday codes (公, 有, 希…) used in the cells. |
| Staff header | Page title with the signed-in name underneath; logout moved to 設定. `verify_ui.py` S-6b now expects one `native://logout` link instead of two. |
| Staff home | Date and store line, then a card that says whose next shift it is (高橋 蓮さんの次のシフト), request status, and upcoming shifts with weekdays. Off days are muted and tappable rows end in ›. |
| Staff request | If requests were already sent, the intro says when (12/4 12:00に申請済みです) and that changes need another 申請する. The submit bar keeps a live count (出勤 n日・休み n日（うち有休 n日）) and names the days changed but not sent yet. Changed days are outlined in amber, and leaving the page with unsent changes asks first. Because nothing is saved until 申請する, `test_staff.py` S-2 looks for 保存されません instead of 下書き. |
| Staff settings | The notification choice is two full-width rows; the password fields stack with full-width inputs. |
| Staff shift and work | Month total (出勤 n日・合計 n時間) with today highlighted and ‹ › month buttons. The work day shows a proportional timeline above the task list. |
| Narrow screens | At 320px the manager topbar drops the wordmark and shortens help to "?", the HOME cycle becomes 2×2, legend notes wrap, and the request form's time inputs move under the date. No manager or staff page overflows horizontally in ja, en or vi. |
| Steppers | Monthly, daily and diagnosis share `.stepper`; ◀ ▶ « » are gone from shortage, labor cost and drivers. |
| Daily | The timeline fills the page width on desktop and still scrolls inside its card on a phone. The rows under the chart are labelled 必要人数, because the number is the required headcount and the colour shows short or over. The extra レジ稼働計画 button is gone; the page is still one tab away. The drag hint says 割当, the same word as the 作業自動割当 button. |
| English and Vietnamese | VI: 日別シフト Lịch ngày, 閑散 Ít khách, 繁忙 Đông khách, 公休 Nghỉ theo lịch, and employment types without a repeated "Nhân viên". EN: 自動作成 Automatic scheduling, and headcounts read "12 people" instead of "12 ppl". |

## Not done yet

- Daily timeline: the need rows are still a strip of numbers. A ▲▼ mark or a small bar per slot would make shortages easier to scan.
- Staff request form: a calendar with one row per week would be shorter than 31 cards.
- HOME week chart: showing shortage and surplus as bars below and above a zero line would read faster than paired bars.
- Vocabulary: スタッフ and 従業員 both name the same people; pick one per audience.
- English shows 〜 between times where an en dash is normal.
- Manager pages on a phone: the rail becomes a bottom bar of six items, and which six belong there needs a decision.
- Files page layout (cramped template table, pre-existing).
- The header comment in `rshift.css` predates the ink/teal split and still calls teal the selection colour. It stays until someone asks to remove it, per the repository's comment rule.
- `sloplint` leftovers, all pre-existing: spacing off the 4px scale, and skill-band and heatmap colours below 4.5:1.

## Checks

- `scripts/verify.sh <run-id>` (pytest + UI walk at 1440×900 and 390×844) must stay green in two consecutive runs.
- `tests/test_i18n.py` covers every new string in en and vi.
- Before merging layout changes, load the changed pages at 320px in ja, en and vi and confirm nothing scrolls sideways.
