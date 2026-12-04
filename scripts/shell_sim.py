#!/usr/bin/env python3
"""Replay the Android shell's network sequence against a KumiShift server (PARITY E-9).

The sequence mirrors docs/01-staff-app.md §1–3 (static reading of the shipped APK):
  QR JSON {name,url} → URL rule → GET get_transactionid → POST login_app → WebView load of
  {portal}?transactionid=…&is_app=1 → navigation watcher (「不正なページ」 finishes, ?transactionid= / ?relogin= re-login).

Usage against a running server:
  scripts/shell_sim.py --qr '{"name":"…","url":"http://demo.localhost:8077/"}' --login s0001 --password … [--connect http://127.0.0.1:8077]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import httpx

# The shipped rule only admits `.jp` hosts with two or more labels before the TLD.
PROD_URL_RE = re.compile(r"^(http://|https://)(.+)\.(.+)\.(jp)([/|]?)")
# Local equivalent for <tenant>.localhost[:port] (same shape, local TLD); used only when --local.
LOCAL_URL_RE = re.compile(r"^(http://|https://)(.+)\.(localhost)(:\d+)?([/|]?)")
NOT_APP_SITE = "このサイトは、スマホアプリに対応していません。"
RELOGIN_TOAST = "通信が途絶えたため再度ログインします"
INVALID_MARK = "不正なページ"
APP = {"os": "Android15", "varsion": "1.0.21a", "version": "1.0.21a", "build": "25"}


@dataclass
class Shell:
    client: httpx.Client
    login_id: str
    password: str
    device_token: str = "sim-device-token"
    server: str = ""
    name: str = ""
    log: list = field(default_factory=list)
    html: str = ""
    url: str = ""

    def step(self, what, **kw):
        self.log.append({"step": what, **kw})

    # 1. QR → URL rule
    def scan(self, payload: str, local: bool = True) -> bool:
        try:
            j = json.loads(payload)
            url, self.name = j["url"], j.get("name", "")
        except (ValueError, KeyError, TypeError):
            url = payload.strip()  # raw-URL fallback
        rule = LOCAL_URL_RE if local else PROD_URL_RE
        ok = bool(rule.match(url))
        self.step("scan", url=url, name=self.name, accepted=ok)
        if ok:
            self.server = url if url.endswith("/") else url + "/"
        return ok

    def _path(self, p: str) -> str:
        return urlsplit(self.server).path.rstrip("/") + "/" + p.lstrip("/")

    # 2. login
    def login(self) -> dict:
        r = self.client.get(self._path("frontparts/login_check.php"), params={"mode": "get_transactionid"})
        tid = r.json()["transactionid"]
        self.step("get_transactionid", status=r.status_code, tid_len=len(tid))
        r = self.client.post(self._path("frontparts/login_check.php"), data={
            "transactionid": tid, "mode": "login_app", "login_id": self.login_id, "login_pass": self.password,
            "device_token": self.device_token, **APP})
        try:
            res = r.json()
        except ValueError:
            self.step("login_app", error=NOT_APP_SITE)
            return {"result_code": None, "result_message": NOT_APP_SITE}
        self.step("login_app", result_code=res.get("result_code"))
        if res.get("result_code") == "0":
            self.load(f"staffpage/?transactionid={tid}&is_app=1", initial=True)
        return res

    # 3. WebView: follow redirects ourselves so the shell's URL watcher sees each hop
    def load(self, path: str, initial: bool = False, _depth: int = 0) -> str:
        url = self._path(path) if not path.startswith("/") else path
        for hop in range(10):
            if not (initial and hop == 0) and ("?transactionid=" in url or "?relogin=" in url):
                self.step("relogin", url=url, toast=RELOGIN_TOAST)
                if _depth:
                    raise RuntimeError("relogin loop")
                res = self.login()  # auto-login with stored credentials
                if res.get("result_code") != "0":
                    return ""
                return self.load(path, _depth=1)  # back to the page the user was opening
            r = self.client.get(url, follow_redirects=False)
            if r.is_redirect:
                url = r.headers["location"]
                continue
            self.html, self.url = r.text, url
            if INVALID_MARK in r.text:
                self.step("finish", reason="invalid page", url=url, status=r.status_code)
                return ""
            self.step("page", url=url, status=r.status_code)
            return r.text
        raise RuntimeError("redirect loop")

    def tap(self, href: str) -> str:
        if href.startswith("native://"):
            self.step("native", action=href.split("//", 1)[1])
            if href == "native://logout":
                self.client.cookies.clear()
            return ""
        return self.load(href)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--qr", required=True, help="QR payload JSON {name,url} or a raw URL")
    ap.add_argument("--login", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--connect", help="actual address to connect to (Host header comes from the QR URL)")
    a = ap.parse_args(argv)
    sh = Shell(httpx.Client(), a.login, a.password)
    if not sh.scan(a.qr):
        print(json.dumps(sh.log, ensure_ascii=False, indent=1))
        return 2
    parts = urlsplit(sh.server)
    base = a.connect or f"{parts.scheme}://{parts.netloc}"
    sh.client = httpx.Client(base_url=base, headers={"host": parts.netloc})
    res = sh.login()
    print(json.dumps({"result": res, "final_url": sh.url, "log": sh.log}, ensure_ascii=False, indent=1))
    return 0 if res.get("result_code") == "0" and sh.html else 1


if __name__ == "__main__":
    sys.exit(main())
