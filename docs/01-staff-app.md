# Staff app: Android shell teardown and server contract

Target: `jp.co.omnetwork.R_ShiftApp`. Static inspection only. The app was installed from Google Play on a local emulator to pull the authentic APK; it was never logged in to any tenant.

## Artifacts

| Copy | Source | versionName / code | Signer cert SHA-256 | Status |
| --- | --- | --- | --- | --- |
| `artifacts/apk/1.0.21/base.apk` (+ `split_config.en/ja/xxhdpi`) | Google Play install (installer `com.android.vending`) | 1.0.21 / 25, target SDK 36 | `82e8a833…7d5b` | CONFIRMED authentic: v2 + v3 signatures, Google Play SourceStamp `3257d599…6bd6d` |
| `artifacts/apk/1.0.19-user-xapk/` | User-supplied ApkPure XAPK | 1.0.19 / 23, target SDK 35 | `82e8a833…7d5b` (same key) | CONFIRMED same signer and SourceStamp as Play, so the splits are vendor-built and unmodified |

Full output: `evidence/apk/signing-verification.txt` and `evidence/apk/badging-1.0.21.txt`. Raw APKs are gitignored.

The XAPK is authentic but older. The 1.0.19 → 1.0.21 diff of the 24 `jp.co.omnetwork.*` classes is small: the version strings change (`1.0.19a` → `1.0.21a`), and lambda listener classes appear in `LoginActivity`, `WebViewActivity`, `CallDialogActivity` and `NotificationSettingActivity` (`$onCreate$1/2`), which is consistent with an edge-to-edge / back-handling refactor for SDK 36. No new URLs, endpoints or strings were found. CONFIRMED (static string diff of `classes.dex`).

## What the app is

A Kotlin WebView shell, about 24 first-party classes. It holds no shift logic: every staff screen is server-rendered HTML from the tenant host. CONFIRMED. REA `inspect_android_package` `ev_a666a1bcf4f9f4da11208331d52543bd3fdd4e3668bf1d8dbed2f0e424f5e18e`.

The manifest grants `INTERNET`, `CAMERA` (QR), `GET_ACCOUNTS`, C2DM `RECEIVE` (FCM), `VIBRATE`, `ACCESS_NETWORK_STATE`, `POST_NOTIFICATIONS` and `WAKE_LOCK`. The launcher activity is `LoginActivity`.

### Constants (`Constants.<clinit>`)

| Name | Value | Meaning |
| --- | --- | --- |
| `SERVER_NAME` | `""` | Not baked in. The tenant URL comes from QR or manual entry. |
| `STAFF_PAGE_URL` | `staffpage/` | Standard staff portal path |
| `SHIFCON_STAFF_PAGE_URL` | `staffpage_app/` | Alternate portal for the PPIH tenant (see below) |
| `LOGIN_URL` | `frontparts/login_check.php` | Login endpoint (PHP) |
| `FORGOT_PASSWORD_URL` | `forgot.php` | Password reset page |
| `ACCESS_LIST_FILE_NAME` | `access_list.dat` | Locally stored list of tenant connections |

## Flows

### 1. Tenant pairing (`AccessRegisterActivity`)

- A zxing QR scan returns JSON `{"name": …, "url": …}`. As a fallback the payload is treated as a raw URL. CONFIRMED.
- URL validation regex: `^(http://|https://)(.+)\.(.+)\.(jp)([/|]?)`. Only `.jp` hosts are accepted. CONFIRMED.
- Connections persist in `access_list.dat`. The developer's Play replies add a rule: the connection URL must end in `rshift.jp` or `rshift.jp/`, and anything after it breaks login. A settings button at the top right of the login screen switches connections. CONFIRMED (vendor reply, `evidence/public-recon/2026-12-04/play-reviews.json`).

### 2. Login (`LoginActivity.login`), REA `ev_e86c330799c17c202d8e78df31a99c3df030c26208f1f1fc7131a854d862a990`

1. `GET {server}frontparts/login_check.php?mode=get_transactionid` returns JSON `{transactionid}`.
2. `POST {server}frontparts/login_check.php` with form fields `transactionid`, `mode=login_app`, `login_id`, `login_pass`, `os=Android<release>`, `device_token` (FCM), `varsion` (sic), `version=1.0.21a` and `build=25`.
3. The response is JSON `{result_code, result_message}`. `"0"` means success; anything else shows `result_message`.
4. If the response is not JSON, the app shows 「このサイトは、スマホアプリに対応していません。」. Developer replies confirm this error almost always means a wrong connection URL, not a tenant capability flag. This CONTRADICTS the earlier INFERRED reading (E-06).
5. On success the credentials are stored encrypted (AES-GCM through Android Keystore; the key material was deliberately not inspected). The app then loads `{server}{staffpage}?transactionid=…&is_app=1` into the WebView.

`Common.getStaffPageUrl` chooses `staffpage_app/` when the server URL contains `shifucon` or `sc-beta`, and `staffpage/` otherwise. PR TIMES #162 says PPIH calls R-Shift "シフコン" (100k+ IDs, 1,240 sites). INFERRED (high): PPIH runs a dedicated tenant (plus a `sc-beta` staging host) with its own staff portal, consistent with the vendor's claim of 300+ customizations.

### 3. WebView (`WebViewActivity.onCreate`), REA `ev_692046666c04ba1cb6bfd9d737f2b60eed3f2815e6923ba4c006bb5a3affc099`

- JavaScript is enabled. A JS interface named `WebViewActivity` exposes `viewSource(html)`. If the page HTML contains 「不正なページ」, the activity finishes (session-invalid page → back to login).
- URLs off the tenant host open in the external browser.
- A URL containing `?transactionid=` or `?relogin=` shows the toast 「通信が途絶えたため再度ログインします」 and finishes, re-running the automatic login with the stored credentials. This is the "input lost on timeout" complaint in the reviews: server session expiry forces a full re-login.
- Custom schemes: `native://logout` clears credentials, `native://autologin` re-logs in, and `tel:` opens the dialer. `staffpage_install/` paths are special-cased.

### 4. Push (`FCMPushReceiverService.sendNotification`)

- The payload has notification `title`, `body` and `sound`, plus `data["url"]`.
- In the foreground the app shows `CallDialogActivity`, an in-app dialog used for vacancy calls (欠員募集). In the background it posts a notification whose tap opens `LoginActivity` with `url`, then deep-links after auto-login.
- `sound == "1"` plays the default sound. `NotificationSettingActivity` provides an on/off toggle.

### 5. Deep links (`Web2AppActivity`)

`r-shift-scheme://host/?Shift` opens the WebView on the shift page, and `?Login` opens login. These are used from emails and SMS.

## Server-side behavior seen through the shell (from vendor Play replies)

All CONFIRMED as vendor statements, from `evidence/public-recon/2026-12-04/play-reviews.json` (35 Play reviews, 33 replies, names stripped).

| Behavior | Detail |
| --- | --- |
| Nightly maintenance | 02:00–04:00, "with each client company's consent", so it is a per-tenant window. Reviews show it has run for years. |
| Request (希望) submission | Pressing 「申請する」 saves into the creator's shift table and overwrites the previous submission while the request period is open. There is **no draft save**; leaving mid-entry loses input. |
| Default request times | Set by the shift creator per weekday (e.g. Mon 9:00–17:00, Tue off). Defaults like `5:00–27:00` appear, so **business-day hours extend past 24:00** (up to `29:00`). |
| Visibility of others' requests | A company-wide setting; it can hide co-workers' requests until the shift is finalized. Changed through HQ by request to the vendor. |
| Confirmed shifts | Staff see a shift only after the creator presses 確定 (finalize). |
| Credentials | The shift creator (store manager) resets staff ID and password. One device holds one login; changing phones means clearing app data and rescanning the QR. |
| IP restriction | 「この端末からはアクセス出来ません」 in a browser means a tenant IP allow-list. The app is exempt (`is_app=1`). |
| Calendar layout | Two-column list that runs down, then wraps up. Not a 7-day grid. |
| Change notifications | A push is sent when a confirmed shift changes, but the push does not say what changed. |
| Outage 2026-10-21/22 | Emergency shutdown for a middleware CVE; both staff and store logins failed. |

## Rebuild implications

The staff plane is the one plane that can be rebuilt with near-exact fidelity:

- The shell contract is fully known: transaction-ID handshake, form fields, JSON result codes, session-expiry markers, push payload and deep links.
- The staff HTML screens are still UNKNOWN beyond the 14 store screenshots, because they are rendered only after login.
