# Cold walk: part-timer on a shared phone

Independent critic, 2026-12-08. Headless Chromium in mobile mode at 390×844 and 320×640.
- Users: s0001, s0002 and s0006 (nothing sent yet), and s0003 (already sent).
- Languages: ja, vi and en.
- Screenshots and logs were in /tmp/dcrew/scout2/.

## Findings

1. **Blocker: a typed time is saved wrong, and the app says it worked.** /staffpage/request?month=2027-01, every language.
   - The time boxes open a numeric keypad (`inputmode="numeric"`), so there is no colon for 15:30.
   - Typing `1530` showed 「申請しました。」 and saved 1530:00 (end_min 91800). The box then read `1530:00`.
   - `abc` or `１５：００` returns a bare "Internal Server Error".
   - Fix: pick times in 15- or 30-minute steps, with recent time ranges as shortcuts. At minimum, read 3–4 digits as HH:MM, check the range in `timeutil.parse_hm` (lines 39–40), and show the corrected value before sending.
2. **Blocker (likely on iPhone): login rejects a capitalized ID.** `S0003`, a leading space and the full-width `ｓ０００３` all fail with 「IDまたは、パスワードが間違っています。」, and the ID box is emptied.
   - The field has no `autocapitalize="none"` (login.html:7). iOS capitalizes the first letter, so the worker blames the password.
   - Fix: normalize the ID (NFKC, trim, lowercase), turn off autocapitalize and autocorrect, and keep the typed ID after an error.
3. **Major: a time error is a dead end, and Back makes unsent edits look saved.**
   - An end time before the start, or an empty one, shows an unstyled page reading 「1/20 の時間が正しくありません。」 with no navigation.
   - After Back, the edits return, but the amber outline and 「まだ申請していない変更があります」 are gone.
   - Fix: check times when the person leaves each box and on submit, and mark the day. On a server error, show the form again with their values and the error.
4. **Major: Back after logout shows the previous person's screens.** After ログアウト, Back showed 田中 凛's 設定 and ホーム, including upcoming shifts.
   - Staff pages send no Cache-Control header.
   - Fix: `Cache-Control: no-store` on /staffpage/*, plus a reload when the browser restores the page from its back/forward cache (`pageshow` event).
5. **Major: logout is below the fold on small phones.** On /staffpage/settings at 320×640, ログアウト sits under the password form and behind the bottom nav, so the page looks finished at 変更する.
   - Fix: a full-width ログアウト at the top of 設定, or next to the name in the header.
6. **Major: the notification choice is lost without a warning.** Picking 受け取らない and tapping ホーム without 保存 keeps notifications on. Nothing warns, although the request form does.
   - Fix: save as soon as the choice changes and confirm on the page.
7. **Minor: the success message contradicts itself.** 「申請しました。」 is followed by 「押すまでは保存されません。」 in a plain white box.
   - Fix: one success message that says what was sent (「1月の希望を送りました 出勤29日・休み2日」). Show the not-saved line only after a new edit.
8. **Minor: login opens the 31-day form while requests are open, even after sending.** Job 1 needs an extra tap. Fix: land on ホーム, whose request card already links to the form.
9. **Minor: the Settings page title is mistranslated.** It reads "Set" in English and "Đặt" in Vietnamese (en.json:786, vi.json:786), while the nav says Settings / Cài đặt.
10. **Minor: the language belongs to the phone, not the person.** A one-year cookie keeps Vietnamese for the next person on a shared phone. Fix: store the language on each account.
11. **Minor: 作業 on a day off is a dead end.** It shows 「この日の確定シフトはありません。」, and reaching 12/8 takes four taps on ›. On a work day at 12:00, nothing marks the current task.
    - Fix: link to the next shift and highlight the current task.
12. **Minor: on シフト, only the green time text is tappable** (210×26 px at 390). Make the whole row the link, as on ホーム.
13. **Minor: the Vietnamese 「Chỉ sửa những ngày khác」 reads as "only edit the other days."** Use 「Sửa những ngày bạn muốn đổi, rồi nhấn "Gửi nguyện vọng".」

## Keep

- **ホーム:** 「次のシフト 12/8（火）」 above a large time, and the request card with the deadline and the days left.
- **The request form:**
  - Days come pre-filled from the weekly pattern, and changed days get an amber outline.
  - A sticky list shows the days not sent yet, with live totals and one 申請する button.
  - It's simpler than Airシフト's save-then-submit: job 2 took 5 taps and about 13 keystrokes, job 3 took 3 taps.
- **Small touches that work:** the person's name under every page title, the language menu written in each language, today's row highlighted on シフト, and the 作業 timeline.

## Verified non-issues

- **Layout:** no sideways scrolling at 320 px in ja, vi or en, and the Vietnamese nav labels wrap but stay readable.
- **Saving:** `15` saves as 15:00, sent requests persist, and ホーム then shows 「申請済みです」.
- **Unsent edits:** leaving the form brings up the browser's leave warning (Chromium).
- **Manager messages** stay in Japanese, as written.

## References

- Airシフト FAQ 希望シフトを提出する / 休みの希望を提出する: pick a date, enter the start and end, save, then シフト提出 → 提出する. Submitted days are labelled 提出済み, and there is a 休み toggle.
- shiftboard.jp/help/myshift: 「履歴から追加」 reuses up to 10 past shifts.
- When I Work, Setting Your Availability: an All Day toggle, start and end times, a repeat option and an explicit Save.
- None of these apps makes staff type times freely. Homebase's help page returned 401.

Not exercised: real iOS or Android keyboards, iOS Safari's leave warning, the native app's WebView, push delivery, submitting after the 30-minute session timeout, and clock times other than 12:00.
