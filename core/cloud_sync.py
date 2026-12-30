"""Zero-dependency Firebase Auth + Firestore Cloud Sync for Keyboard Master TR Desktop App.

Uses:
- Browser OAuth bridge (`https://sunq2744.github.io/TurkishTyping/desktop_auth.html`) + local 127.0.0.1 callback
- Official Firebase Secure Token REST API (`securetoken.googleapis.com`)
- Official Cloud Firestore REST API (`firestore.googleapis.com/v1`)
"""

from __future__ import annotations

import datetime
import http.server
import json
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from typing import Any, Callable, Dict, List, Optional

FIREBASE_PROJECT_ID = "keyboard-master-tr"
FIREBASE_API_KEY = "AIzaSyAR_neFwXn7QVYWjoecDpGJjqyaO3W_j3I"
AUTH_BRIDGE_URL = "https://sunq2744.github.io/TurkishTyping/desktop_auth.html"
FIRESTORE_BASE = (
    f"https://firestore.googleapis.com/v1/projects/{FIREBASE_PROJECT_ID}"
    "/databases/(default)/documents"
)


def _to_fs_value(val: Any) -> Dict[str, Any]:
    """Convert Python value to Firestore REST API Value object."""
    if val is None:
        return {"nullValue": None}
    if isinstance(val, bool):
        return {"booleanValue": val}
    if isinstance(val, int):
        return {"integerValue": str(val)}
    if isinstance(val, float):
        return {"doubleValue": val}
    if isinstance(val, str):
        return {"stringValue": val}
    if isinstance(val, list):
        return {"arrayValue": {"values": [_to_fs_value(v) for v in val]}}
    if isinstance(val, dict):
        return {"mapValue": {"fields": {str(k): _to_fs_value(v) for k, v in val.items()}}}
    return {"stringValue": str(val)}


def _from_fs_value(obj: Dict[str, Any]) -> Any:
    """Convert Firestore REST API Value object back to Python value."""
    if "nullValue" in obj:
        return None
    if "booleanValue" in obj:
        return bool(obj["booleanValue"])
    if "integerValue" in obj:
        return int(obj["integerValue"])
    if "doubleValue" in obj:
        return float(obj["doubleValue"])
    if "stringValue" in obj:
        return str(obj["stringValue"])
    if "arrayValue" in obj:
        return [_from_fs_value(v) for v in obj["arrayValue"].get("values", [])]
    if "mapValue" in obj:
        return {k: _from_fs_value(v) for k, v in obj["mapValue"].get("fields", {}).items()}
    return None


def _from_fs_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    return {k: _from_fs_value(v) for k, v in doc.get("fields", {}).items()}


def _http_json(
    url: str,
    method: str = "GET",
    body: Optional[Dict[str, Any]] = None,
    token: Optional[str] = None,
    timeout: float = 8.0,
) -> Dict[str, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


class DesktopCloudClient:
    """Manages Google Sign-In, Cloud Backup/Restore, Live Hall of Fame, Notices & Feedback."""

    def __init__(self, auth_state: Optional[Dict[str, Any]] = None) -> None:
        self._auth: Dict[str, Any] = dict(auth_state or {})
        self._lock = threading.Lock()

    @property
    def is_signed_in(self) -> bool:
        return bool(self._auth.get("uid") and self._auth.get("refreshToken"))

    @property
    def uid(self) -> str:
        return str(self._auth.get("uid", ""))

    @property
    def email(self) -> str:
        return str(self._auth.get("email", ""))

    @property
    def display_name(self) -> str:
        return str(self._auth.get("displayName", "") or self.email or "Google User")

    def export_auth_state(self) -> Dict[str, Any]:
        return dict(self._auth)

    def sign_out(self) -> None:
        with self._lock:
            self._auth = {}

    def start_google_login(
        self,
        on_success: Callable[[Dict[str, Any]], None],
        on_error: Callable[[str], None],
        timeout_sec: float = 180.0,
    ) -> None:
        """Open browser to Firebase OAuth bridge and receive tokens on localhost."""
        nonce = secrets.token_urlsafe(16)
        result_box: Dict[str, Any] = {}
        done_evt = threading.Event()

        class CallbackHandler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                pass

            def _cors(self) -> None:
                self.send_header("Access-Control-Allow-Origin", "https://sunq2744.github.io")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Allow-Private-Network", "true")

            def do_OPTIONS(self) -> None:  # noqa: N802
                self.send_response(204)
                self._cors()
                self.end_headers()

            def do_GET(self) -> None:  # noqa: N802
                parsed = urllib.parse.urlparse(self.path)
                if parsed.path != "/callback":
                    self.send_response(404)
                    self.end_headers()
                    return
                qs = urllib.parse.parse_qs(parsed.query)
                payload = {k: (v[0] if v else "") for k, v in qs.items()}
                if payload.get("state") != nonce or not payload.get("uid"):
                    result_box["error"] = "Invalid state or uid"
                    self.send_response(400)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write("<h2>Login failed: invalid state.</h2>".encode("utf-8"))
                    done_evt.set()
                    return
                result_box["data"] = payload
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                html = (
                    "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Keyboard Master TR</title>"
                    "<style>body{font-family:Segoe UI,sans-serif;background:#0c1018;color:#f1f5f9;"
                    "display:flex;align-items:center;justify-content:center;height:100vh;margin:0;}"
                    ".c{background:#151b29;border:1px solid #22c55e;border-radius:14px;padding:28px 34px;text-align:center;}"
                    "</style></head><body><div class='c'><h2 style='color:#22c55e;margin:0 0 8px;'>"
                    "✅ Google Giriş Başarılı / 로그인 완료!</h2>"
                    "<p style='color:#94a3b8;margin:0;'>Masaüstü uygulamasına dönebilirsiniz. Bu sekmeyi kapatabilirsiniz.</p>"
                    "</div></body></html>"
                )
                self.wfile.write(html.encode("utf-8"))
                done_evt.set()

            def do_POST(self) -> None:  # noqa: N802
                if self.path != "/callback":
                    self.send_response(404)
                    self.end_headers()
                    return
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(min(length, 65536))
                try:
                    payload = json.loads(raw.decode("utf-8"))
                    if payload.get("state") != nonce or not payload.get("uid"):
                        raise ValueError("Invalid state or uid")
                    result_box["data"] = payload
                    self.send_response(200)
                    self._cors()
                    self.end_headers()
                    self.wfile.write(b'{"ok":true}')
                    done_evt.set()
                except Exception as exc:
                    result_box["error"] = str(exc)
                    self.send_response(400)
                    self._cors()
                    self.end_headers()
                    done_evt.set()

        def worker() -> None:
            server = http.server.HTTPServer(("127.0.0.1", 0), CallbackHandler)
            server.timeout = 1.0
            port = server.server_address[1]
            url = f"{AUTH_BRIDGE_URL}?port={port}&state={urllib.parse.quote(nonce)}"
            webbrowser.open(url)
            deadline = time.time() + timeout_sec
            try:
                while not done_evt.is_set() and time.time() < deadline:
                    server.handle_request()
            finally:
                server.server_close()

            if "data" in result_box:
                d = result_box["data"]
                with self._lock:
                    self._auth = {
                        "uid": d.get("uid", ""),
                        "email": d.get("email", ""),
                        "displayName": d.get("displayName", ""),
                        "idToken": d.get("idToken", ""),
                        "refreshToken": d.get("refreshToken", ""),
                        "expiresAt": time.time() + 3300,
                    }
                on_success(self.export_auth_state())
            else:
                on_error(result_box.get("error", "Login timed out"))

        threading.Thread(target=worker, daemon=True).start()

    def _get_valid_id_token(self) -> Optional[str]:
        if not self.is_signed_in:
            return None
        with self._lock:
            tok = self._auth.get("idToken")
            exp = float(self._auth.get("expiresAt", 0))
            refresh = self._auth.get("refreshToken")
        if tok and time.time() < exp - 120:
            return str(tok)
        if not refresh:
            return None
        url = f"https://securetoken.googleapis.com/v1/token?key={FIREBASE_API_KEY}"
        form = urllib.parse.urlencode(
            {"grant_type": "refresh_token", "refresh_token": refresh}
        ).encode("utf-8")
        req = urllib.request.Request(
            url, data=form, headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        with self._lock:
            self._auth["idToken"] = data["id_token"]
            self._auth["refreshToken"] = data.get("refresh_token", refresh)
            self._auth["expiresAt"] = time.time() + int(data.get("expires_in", 3600))
            return str(self._auth["idToken"])

    def save_user_backup(self, state_dict: Dict[str, Any]) -> bool:
        token = self._get_valid_id_token()
        if not token or not self.uid:
            return False
        url = f"{FIRESTORE_BASE}/users/{urllib.parse.quote(self.uid)}"
        payload = {
            "fields": {
                "state": _to_fs_value(state_dict),
                "updatedAt": _to_fs_value(int(time.time() * 1000)),
            }
        }
        _http_json(url, method="PATCH", body=payload, token=token)
        return True

    def load_user_backup(self) -> Optional[Dict[str, Any]]:
        token = self._get_valid_id_token()
        if not token or not self.uid:
            return None
        url = f"{FIRESTORE_BASE}/users/{urllib.parse.quote(self.uid)}"
        try:
            doc = _http_json(url, method="GET", token=token)
            return _from_fs_doc(doc)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise

    def submit_hall_of_fame(
        self,
        nickname: str,
        tier: str,
        cpm: float,
        acc: float,
        badges: int = 0,
        golds: int = 0,
        force: bool = False,
    ) -> bool:
        token = self._get_valid_id_token()
        if not token or not self.uid:
            return False
        cpm_int = int(round(cpm))
        acc_f = round(float(acc), 1)
        if cpm_int <= 0 or cpm_int > 800 or acc_f < 0 or acc_f > 100:
            return False
        valid_tiers = {"starter", "beginner", "intermediate", "advanced", "master"}
        safe_tier = tier if tier in valid_tiers else "starter"
        url = f"{FIRESTORE_BASE}/hall_of_fame/{urllib.parse.quote(self.uid)}"

        if not force:
            try:
                prev = _from_fs_doc(_http_json(url, method="GET", token=token))
                if int(prev.get("cpm", 0)) > cpm_int:
                    return False
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise

        today = datetime.date.today().isoformat()
        payload = {
            "fields": {
                "nickname": _to_fs_value((nickname.strip() or "Guest")[:32]),
                "tier": _to_fs_value(safe_tier),
                "cpm": _to_fs_value(cpm_int),
                "wpm": _to_fs_value(round(cpm_int / 5.0, 1)),
                "acc": _to_fs_value(acc_f),
                "badges": _to_fs_value(min(20, max(0, int(badges)))),
                "golds": _to_fs_value(max(0, int(golds))),
                "date": _to_fs_value(today),
                "updatedAt": _to_fs_value(int(time.time() * 1000)),
            }
        }
        _http_json(url, method="PATCH", body=payload, token=token)
        return True

    def fetch_live_banner(self) -> str:
        """Fetch public customBanner or latest pinned announcement from Firestore."""
        try:
            s_doc = _http_json(f"{FIRESTORE_BASE}/site_settings/global", timeout=4.0)
            s_data = _from_fs_doc(s_doc)
            if s_data.get("customBanner"):
                return str(s_data["customBanner"])
        except Exception:
            pass
        try:
            res = _http_json(f"{FIRESTORE_BASE}/announcements?pageSize=10", timeout=4.0)
            for d in res.get("documents", []):
                row = _from_fs_doc(d)
                if row.get("pinned") and row.get("title"):
                    body = f" — {row['body']}" if row.get("body") else ""
                    return f"📢 {row['title']}{body}"
        except Exception:
            pass
        return ""

    def submit_feedback(self, fb_type: str, title: str, message: str, contact: str = "") -> bool:
        """Submit bug report or suggestion directly to Firestore feedback inbox."""
        safe_type = fb_type if fb_type in {"bug", "suggestion", "other"} else "other"
        msg = message.strip()[:2000]
        if len(msg) < 2:
            return False
        payload = {
            "fields": {
                "type": _to_fs_value(safe_type),
                "title": _to_fs_value(title.strip()[:150]),
                "message": _to_fs_value(msg),
                "contact": _to_fs_value(contact.strip()[:120]),
                "source": _to_fs_value("desktop_app"),
                "status": _to_fs_value("open"),
                "createdAt": _to_fs_value(int(time.time() * 1000)),
            }
        }
        _http_json(f"{FIRESTORE_BASE}/feedback", method="POST", body=payload, timeout=8.0)
        return True
