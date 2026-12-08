# Consistency audit: design rules, three languages, CSS

Independent critic, 2026-12-08. 234 headless page views:
- 31 manager pages at 1440 and at 320 with a touch pointer.
- 8 staff pages at 390 and 320.
- Each in ja, en and vi.

Evidence was in /tmp/dcrew/scout3/. The server was a copy of the tree before commit 216c121, so finding 10 is mostly fixed already. Two places still separate times with a hyphen: help.html:9 and daily.html:26.

## Blocker

None found.

## Major

1. **White text fails contrast on task, heatmap and band colours.** Seen on /staffpage/work, /mgr/daily, /mgr/shortage and the 人員配置チェック modal.
   - Task chips: 接客 2.25:1, 休憩 2.52, 品出し 2.54, レジ 4.08.
   - Heatmap h3: 2.28. Bands b2: 2.22, b3: 2.26.
   - Fix: pick the text colour by contrast (ink text scores 6.2–7.0 on these colours), and darken the blues and reds.
2. **`--ink-3` text is 3.76:1 on white and 3.47:1 on the canvas.** That is 3,331 text runs across 78 en page views: `.muted` hints, HOME's "Deadline 12/16 (12 days left)", `.cell.off`, need-row numbers and staff nav labels.
   - Fix: `--ink-3:#65737a` (4.52:1), or use `--ink-2` for `.muted` on manager pages as the staff pages do.
3. **Numbers and units still split across lines.** Each catalog has 6 U+00A0 joins and over 50 (en) or 70 (vi) plain spaces.
   - Staff HOME (390, en) breaks "12 / days left". The vi monthly status at 320 breaks "16/22 / người".
   - Fix: U+00A0 in every `{n} unit` string.
4. **The staff Settings page is titled "Set" (vi "Đặt").** settings.html:2 uses `_("設定")` without `_ctx="nav"`.
5. **Some views have several primary buttons.**
   - /mgr/help shows 7 visible 登録 primaries; /mgr/models shows 2.
   - vacancy.html:15 renders a primary 採用 for every applicant.
   - Fix: row actions become `.btn.sm`.
6. **Focus hides under sticky bars.**
   - /staffpage/request (390, en): at least 12 of 70 Tab stops sit under `.req-submit` or `.sp-nav`.
   - /mgr/monthly: focused cells slide under the sticky name column.
   - Fix: `scroll-padding`.
7. **Manager controls stay small on touch screens.** Sizes at 320 with a touch pointer:
   - Language select 28px (`.ctxsw select{height:28px}` wins).
   - `.stepper a` 30, `.tool` 30, `.seg a` 28, `.tabs a` 30, logout 19.
   - `.btn.sm` is 36 because css:475 sets 36 where the rule asks for 40.
8. **Staff shift rows have a 25.6px tap target.** On /staffpage/shift the row is 48px tall, but only the time text is a link (shift.html:11). Fix: make `.sp-row` the link.
9. **The ‹ › controls have no accessible name** on /staffpage/work (work.html:4) and in the skill-check drill (rshift.js:111). Fix: `aria-label` 前日/翌日.
10. **Time ranges in en/vi used the Japanese 〜.** Fixed in 216c121, except help.html:9 and daily.html:26, which use "-".

## Minor

11. **Months are stepped three ways:**
    - `.stepper` on monthly, daily and diagnosis.
    - Boxed ‹ › buttons plus a month input on shortage and labor-cost.
    - "‹ Prev. month" buttons on drivers.
12. **`.stat.neg` never turns red.** `.stat{color:var(--ink)}` (css:132) overrides `.neg` (css:39), so the shortage total "189.0" shows in ink.
13. **Old tokens remain.**
    - `var(--teal)` in diagnosis.html:8, analysis.html:8 and register_variance.html:17.
    - `var(--warn)` in diagnosis.html:8 and rshift.js:116. That token is red, while `.pill.warn` is amber.
    - Unused classes: `.pill.bad`, `.is-disabled`, `.more`, `.tip`.
14. **Colours drift from their meaning.**
    - Blue `.pos` marks under plan (actual.html:9, 20) and under budget (labor_cost.html:11).
    - Amber pills mark 常時必須 and busy days (engine.html:37, 93).
    - Orange `--b2` acts as a sixth status colour.
15. **/mgr/daily has no status line,** and 作業自動割当 stays primary after tasks are assigned (daily.html:12).
16. **One concept goes by two names.**
    - "Hours by Task" and "Person-hours by Task".
    - "Labor Rules" and "Labor Rule Compliance".
    - 有休 is "Paid leave" in one place and 有給 is "Paid" in another.
    - "HOME" is left untranslated (home.html:2).
    - Open shifts read like hiring: "Vacancy Recruitment / Apply / Hire".
    - The seed message uses the retired term 提出 (seed.py:367).
17. **Text is clipped.** `.emp-sub` cuts off the home store "(横浜)" in every language (171–233px of text in a 159px box). At 320, the active rail item is off screen in 49 page views.
18. **Some pages break the visual pattern.** Tables sit bare instead of in `.scroll` cards on /mgr/vacancy, /mgr/messages and /mgr/registers. The staff `.sp-row` is reused on /mgr/favorites and /mgr/search.

## Verified non-issues

- No page scrolls sideways.
- Status pills pass contrast (5.12–5.18:1).
- Every Tab stop shows a 2px ink outline.
- Staff headers show the signed-in name, and logout appears only in Settings.
- Staff choices use `.choice` rows.
- Monthly status lines are correct, and no primary button shows while requests are open.
- The catalogs are complete (855 keys).

## Not checked

Screen readers, real phone keyboards, draft or applicant states (none in the seed), and the 360px shift editor at 320px.
