# Cold walk: store manager (tokyo01, then hq01)

Independent critic, 2026-12-08. Headless Chromium at 1440×900 and 390×844, Japanese with English and Vietnamese spot checks. Server: a seeded copy of commit 7ab8c34 plus the rename, clock frozen at 2026-12-04 12:00. Screenshots and scripts were in /tmp/dcrew/scout1/.

References the critic read: When I Work help (publishing the schedule, OpenShifts), Deputy (publishing shifts via search excerpts, open-shift broadcast post), Airシフト FAQ (提出期限・リマインド; 人数が足りないところに勤務を依頼する).

## Findings

1. **Blocker: January can be published before the deadline, with no check.** On 12/4, one click on 「確定してスタッフに通知」 at `/mgr/monthly?month=2027-01` published and notified, with no dialog.
   - The banner said 締切12/16, 6 of 22 had not submitted and 8 days were short.
   - HOME had told staff 「締切までスタッフは何度でも直せます」, and after publishing the 未申請 list disappeared from HOME.
   - Fix: a confirm sheet before publishing (未申請6人・不足8日・通知24人) with a 「通知せずに確定」 option. Deputy offers "Mark as published (team members not notified)"; When I Work can notify only the people whose shifts changed.
2. **Major: the shortage link is a dead end.** The HOME item 「12/6（日）は7人時足りません 確認する」 opens the task-paint grid `/mgr/daily?date=2026-12-06`.
   - That page never mentions 7人時 or where the gap is, and offers no way to add a person, post a vacancy or ask another store for help.
   - Its red digits also flag unassigned tasks: every cell on 12/7 was red.
   - Fix: a fix panel listing the short time slots and candidates, reusing the `/mgr/help` filter (勤務予定がなく、休み希望も出していない) for the store's own staff first. Airシフト links the shortage straight to 勤務を依頼する.
3. **Major: changing a confirmed shift notifies the person silently, with no "ask first" option.** Changing 伊藤 翔 on 12/6 from 公 to C kept the popover text 「手で修正したセルは固定され…」 and never said 伊藤 would be notified.
   - Airシフト separates 「勤務を依頼する」 (staff answer 引き受ける or お断りする) from 「勤務を確定として通知する」.
   - Fix: in a confirmed month, offer both choices and name the person who will be notified.
4. **Major: 欠員募集 pushes to everyone.** Posting at `/mgr/vacancy` sent 「…24件のプッシュ通知を送信しました」.
   - The 24 included 4 staff already working 17:00–21:00 on 12/6, and 山口, who had requested that day off.
   - The page is buried as a tab under 月間シフト, and its grey placeholder times look like filled values.
   - Fix: notify only staff who are free that day and have no day-off request, and show 「対象n人」 before sending. When I Work does the same.
5. **Major: rule-violation counts sit under the wrong headers.** At `/mgr/rules`, headers are left-aligned and counts right-aligned, so the R05 「1」 reads as R06 and the 合計 count reads as R01.
   - Fix: add `class="num"` to the `<th>` cells in `server/rshift/templates/mgr/rules.html:6`; the rule exists at `rshift.css:140`.
   - `/mgr/analysis` has the same misalignment.
6. **Major: the 人員配置チェック heatmap makes the worst days look calmest.** 50〜79 is pale peach, 80〜89 saturated orange and 100〜 solid blue, so 51.9% looks calmer than 81.5%. Hovering a row turns its numbers white on white.
   - Fix: draw ≥100 in a neutral colour and make the colour stronger as the shortfall grows.
7. **Major: on a phone, every edit loses your place.** After each save, `rshift.js:42` calls `location.reload()`, which sends the grid back to day 1. At 390px, the name, 時間 and 休日 columns leave room for about 2 days.
   - Fix: update in place or restore the scroll position. On phones, hide 時間/休日 and open the grid at today's column.
8. **Major: the HQ home shows one store.** hq01 sees only Tokyo's 要対応. Yokohama's 「0/10人が申請済み」 appears only after switching the store selector.
   - Fix: one row per store with the same 要対応 counts.
9. **Major: solver output reaches the manager's screen.** The banner reads 「（FEASIBLE・10.29秒）…作成 744件」, and the `kpi=` URL parameter carries every employee's name and workload share.
   - Fix: say 「必要人時の92%、不足8日」 and list the short days. Pass the result through the session, not the URL.
10. **Minor: phone controls that need a mouse or sit off-screen.** The phone banner says 「⚠ にカーソルを合わせると…」, which needs hover. The bottom bar hides 店舗間ヘルプ, 分析, ファイル and 検索 off to the right.
    - Fix: name the case in the banner (田中 凛 12/1 R05), and move 店舗間ヘルプ ahead of 作成設定 and マスタ.
11. **Minor: red means three things in the calendar header.** 閑散 days (1/5–1/7) and イベント days are drawn in Sunday red, while 1/1 元日 and 1/11 成人の日 are plain black.
    - The cause is `monthly.html:40`: the event class overrides the weekday colour, and there is no holiday class.
    - Fix: red for holidays, neutral tags for 閑散/繁忙.
12. **Minor: no way to spot or remind staff who haven't submitted.** In the grid overlay, staff who never submitted look the same as staff who submitted no requests, and there is no 催促 next to 未申請6人. Airシフト sends 提出リマインド automatically.
    - Fix: a 未提出 badge on those rows and a remind action.

## Keep

- **HOME 要対応:** dated, written in a manager's words, each with a verb button, and it updates live (12/6 went from −7 to −2 after a fix; 募集中 appeared after posting).
- **1月のシフト stepper:** shows 16/22, the deadline and the names still missing.
- **Draft and confirmed banners**, for example 「下書きです。スタッフにはまだ見えません…」.
- **Cell popover:** patterns with times, leave types, custom times and an instant 過不足 update.
- **過不足 row** with its tooltip.
- **店舗間ヘルプ candidate filter.**
- **English and Vietnamese** on HOME and the grid: complete and natural, and the legend decodes 公/有/希.

## Verified non-issues

- 希 means 「希望：休み」.
- 「December 2026」 in the month picker comes from the browser locale.
- 「29:00」 is the Japanese way to write 5:00 the next morning.
- The phone home has no sideways overflow, uses 44px targets and puts 要対応 first.
- Pages load in about 0.5 s; auto-create takes about 11 s and reports a result.

Not exercised: whether staff actually receive pushes and requests, accepting a vacancy applicant, touch drag-painting, printing, and Deputy's help pages directly (they returned 403).
