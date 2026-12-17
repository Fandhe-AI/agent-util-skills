#!/usr/bin/env python3
"""secure-fill: ログイン情報・カードを暗号化して保管し、CDP でブラウザのフォームへ入力する。

- 値は引数・環境変数で受け取らない（隠し入力か stdin だけ）。標準出力・標準エラー・例外にも出さない。
- fill はページの origin を保存した origin と完全一致で確かめ、各欄の入力直前にも確かめ直す。送信はしない。
- 依存: cryptography（AES-GCM・scrypt）、websockets（CDP）。どちらも使う処理の中で import する。
- 終了コード: 0 成功 / 1 失敗・拒否・入力 0 件 / 2 使い方の誤り / 130 中断
- 守れること・守れないこと: ../references/threat-model.md
"""
import argparse
import base64
import getpass
import warnings
import hashlib
import hmac
import ipaddress
import json
import os
import platform
import re
import secrets
import shutil
import sqlite3
import struct
import subprocess
import sys
import time
import urllib.parse
import urllib.request

DB_ENV = "SECURE_FILL_DB"
DEFAULT_DB = os.path.join("~", ".local", "share", "secure-fill", "vault.db")
DEFAULT_SERVICE = "secure-fill"
SCHEMA_VERSION = "1"
LABEL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._@-]{0,63}")
SERVICE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
CHECK_AAD = b"secure-fill/check/v1"
CHECK_PLAIN = b"secure-fill"
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**17, 8, 1
CDP_TIMEOUT = 15.0
TEXT_TYPES = {"", "text", "email", "tel", "search", "url", "number"}

# 推定に使うセレクタ（先に一致したものを優先）。セレクタは DOM.querySelectorAll にだけ渡す。
SELECTORS = {
    "identifier": [
        'input[autocomplete~="username"]', 'input[autocomplete~="email"]', 'input[type="email"]',
        'input[name*="user" i]', 'input[name*="login" i]', 'input[name*="email" i]',
        'input[id*="user" i]', 'input[id*="login" i]', 'input[id*="email" i]',
    ],
    "password": ['input[autocomplete~="current-password"]', 'input[type="password"]'],
    "totp": [
        'input[autocomplete~="one-time-code"]', 'input[name*="totp" i]', 'input[name*="otp" i]',
        'input[id*="totp" i]', 'input[id*="otp" i]',
    ],
    "number": [
        'input[autocomplete~="cc-number"]', 'input[name*="cardnumber" i]', 'input[name*="card-number" i]',
        'input[name*="card_number" i]', 'input[id*="cardnumber" i]', 'input[id*="card-number" i]',
    ],
    "exp": ['input[autocomplete~="cc-exp"]'],
    "exp_month": ['input[autocomplete~="cc-exp-month"]'],
    "exp_year": ['input[autocomplete~="cc-exp-year"]'],
    "cvc": [
        'input[autocomplete~="cc-csc"]', 'input[name*="cvc" i]', 'input[name*="cvv" i]',
        'input[name*="csc" i]', 'input[id*="cvc" i]', 'input[id*="cvv" i]',
    ],
    "name": ['input[autocomplete~="cc-name"]', 'input[name*="cardholder" i]', 'input[id*="cardholder" i]'],
}


class SecureFillError(Exception):
    """利用者へそのまま出してよいエラー。メッセージに値を含めないこと。"""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------- 入力検証（純粋関数）

def validate_label(label):
    if not LABEL_RE.fullmatch(label or ""):
        raise SecureFillError("ラベルは英数字で始まる 1〜64 文字（英数字 . _ @ -）にする", 2)
    return label


def validate_service(service):
    if not SERVICE_RE.fullmatch(service or ""):
        raise SecureFillError("--keychain-service は英数字で始まる 1〜64 文字（英数字 . _ -）にする", 2)
    return service


def is_loopback_host(host):
    host = (host or "").strip("[]").lower()
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def normalize_origin(url):
    """URL から origin（scheme://host[:port]）を作る。https か、loopback の http だけを許す。"""
    try:
        parts = urllib.parse.urlsplit((url or "").strip())
        port = parts.port
    except ValueError:
        raise SecureFillError("origin の形式が正しくない", 2) from None
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    if not host or parts.username or parts.password:
        raise SecureFillError("origin の形式が正しくない（ホストが無い・認証情報を含む）", 2)
    if not host.isascii():
        # ブラウザの securityOrigin は Punycode。ここで変換すると IDNA の版の違い（ß→ss など）で
        # 別のドメインを保存しうるため、変換せず拒否する
        raise SecureFillError("国際化ドメインは Punycode（xn--…）で指定する（ブラウザの location.origin の値を使う）", 2)
    try:
        # IPv6 はブラウザの origin と同じ圧縮表記にそろえる（[0:0:0:0:0:0:0:1] → [::1]）
        host = ipaddress.ip_address(host).compressed
    except ValueError:
        pass
    if scheme == "https":
        default = 443
    elif scheme == "http" and is_loopback_host(host):
        default = 80
    else:
        raise SecureFillError("origin は https か、loopback（localhost・127.0.0.1・::1）の http に限る", 2)
    shown = f"[{host}]" if ":" in host else host
    if port is not None and port != default:
        return f"{scheme}://{shown}:{port}"
    return f"{scheme}://{shown}"


def card_digits(number):
    digits = re.sub(r"[\s-]", "", number or "")
    if not digits.isdigit() or not 12 <= len(digits) <= 19 or not luhn_ok(digits):
        raise SecureFillError("カード番号の形式が正しくない（12〜19 桁・チェックディジット）", 2)
    return digits


def luhn_ok(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def parse_exp(exp):
    """MM/YY か MM/YYYY を (MM, YYYY) にする。"""
    m = re.fullmatch(r"\s*(\d{1,2})\s*/\s*(\d{2}|\d{4})\s*", exp or "")
    if not m or not 1 <= int(m.group(1)) <= 12:
        raise SecureFillError("有効期限は MM/YY か MM/YYYY で入力する", 2)
    year = m.group(2)
    return f"{int(m.group(1)):02d}", year if len(year) == 4 else "20" + year


def validate_cvc(cvc):
    if not re.fullmatch(r"\d{3,4}", cvc or ""):
        raise SecureFillError("CVC は 3〜4 桁の数字にする", 2)
    return cvc


def normalize_totp_secret(secret):
    s = re.sub(r"[\s-]", "", secret or "").upper()
    try:
        if not s or len(base64.b32decode(s + "=" * (-len(s) % 8))) < 10:
            raise ValueError
    except (ValueError, base64.binascii.Error):
        raise SecureFillError("TOTP の secret は Base32 で入力する", 2) from None
    return s


def totp(secret_b32, at=None, digits=6, period=30):
    """RFC 6238（HMAC-SHA1）の TOTP を返す。"""
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8))
    counter = int((time.time() if at is None else at) // period)
    mac = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    code = (struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(code).zfill(digits)


# ---------------------------------------------------------------- 値の受け取り

def hidden_input(prompt):
    """端末で隠し入力する。エコーを止められなければ（getpass が通常入力へ戻る前に）中止する。"""
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass(prompt)
        except getpass.GetPassWarning:
            raise SecureFillError("端末のエコーを止められないため、隠し入力を中止した", 2) from None


class SecretInput:
    """値を tty の隠し入力か、stdin の 1 行ずつで受け取る。"""

    def __init__(self):
        self.interactive = sys.stdin.isatty()

    def read(self, prompt, optional=False):
        if self.interactive:
            value = hidden_input(prompt)
        else:
            line = sys.stdin.readline()
            if not line and not optional:
                raise SecureFillError("stdin の行が足りない", 2)
            value = line.rstrip("\r\n")
        if not value and not optional:
            raise SecureFillError("空の値は登録できない", 2)
        return value


# ---------------------------------------------------------------- 保管庫

def db_path(arg):
    return os.path.abspath(os.path.expanduser(arg or os.environ.get(DB_ENV) or DEFAULT_DB))


def open_db(path, create):
    """DB を開く。新規作成はディレクトリ 0700・ファイル 0600。他人の所有なら拒否する。"""
    directory = os.path.dirname(path)
    if not os.path.exists(path):
        if not create:
            return None
        if not os.path.isdir(directory):
            os.makedirs(directory, mode=0o700)
            os.chmod(directory, 0o700)  # 既存のディレクトリの権限は変えない
        os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    st = os.stat(path)
    if st.st_uid != os.getuid():
        raise SecureFillError("DB の所有者が自分ではない")
    if st.st_mode & 0o077:
        os.chmod(path, 0o600)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA secure_delete=ON")
    conn.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL)")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS entries (label TEXT PRIMARY KEY, kind TEXT NOT NULL,"
        " origin TEXT, identifier TEXT, last4 TEXT, has_totp INTEGER NOT NULL DEFAULT 0,"
        " nonce BLOB NOT NULL, ct BLOB NOT NULL, created_at TEXT NOT NULL)"
    )
    conn.commit()
    return conn


def get_meta(conn):
    return dict(conn.execute("SELECT k, v FROM meta").fetchall())


def detect_mode():
    if platform.system() == "Darwin" and shutil.which("security"):
        return "keychain"
    if platform.system() == "Linux" and shutil.which("secret-tool"):
        return "secret-tool"
    return "passphrase"


def store_os_key(mode, service, account, key_hex):
    if mode == "keychain":
        # 鍵を argv に出さないため、security -i の stdin でコマンドを渡す（service・account は検証済み）
        line = f"add-generic-password -U -s {service} -a {account} -l secure-fill -w {key_hex}\n"
        res = subprocess.run(["security", "-i"], input=line, capture_output=True, text=True)
    else:
        res = subprocess.run(
            ["secret-tool", "store", "--label=secure-fill", "service", service, "account", account],
            input=key_hex, capture_output=True, text=True,
        )
    if res.returncode != 0:
        raise SecureFillError(f"鍵を {mode} に保存できない")


def load_os_key(mode, service, account):
    if mode == "keychain":
        cmd = ["security", "find-generic-password", "-s", service, "-a", account, "-w"]
    else:
        cmd = ["secret-tool", "lookup", "service", service, "account", account]
    res = subprocess.run(cmd, capture_output=True, text=True)
    try:
        key = bytes.fromhex(res.stdout.strip()) if res.returncode == 0 else b""
    except ValueError:
        key = b""
    if len(key) != 32:
        raise SecureFillError(f"鍵を {mode} から読めない（service={service}）")
    return key


def read_passphrase(args, confirm):
    if args.passphrase_stdin:
        if sys.stdin.isatty():
            raise SecureFillError("--passphrase-stdin はパイプ用（端末では付けずに隠し入力を使う）", 2)
        line = sys.stdin.readline().rstrip("\r\n")
        if len(line) < 8:
            raise SecureFillError("stdin の 1 行目に 8 文字以上のパスフレーズが要る", 2)
        return line
    try:
        os.close(os.open("/dev/tty", os.O_RDWR))
    except OSError:
        raise SecureFillError("パスフレーズの入力に端末が要る（--passphrase-stdin を使う）", 2) from None
    first = hidden_input("保管庫のパスフレーズ: ")
    if confirm and hidden_input("もう一度: ") != first:
        raise SecureFillError("パスフレーズが一致しない", 2)
    if len(first) < 8:
        raise SecureFillError("パスフレーズは 8 文字以上にする", 2)
    return first


def derive_key(passphrase, salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P):
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    return Scrypt(salt=salt, length=32, n=n, r=r, p=p).derive(passphrase.encode())


def aesgcm(key):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    return AESGCM(key)


def init_key(conn, args):
    """初回だけ鍵を作り、方式を meta に記録する。以後は記録した方式だけを使う。"""
    mode = detect_mode() if args.key_mode == "auto" else args.key_mode
    service = validate_service(args.keychain_service or DEFAULT_SERVICE)
    meta = {"schema": SCHEMA_VERSION, "key_mode": mode}
    if mode == "passphrase":
        salt = secrets.token_bytes(16)
        key = derive_key(read_passphrase(args, confirm=True), salt)
        meta.update(kdf="scrypt", kdf_salt=salt.hex(), kdf_n=str(SCRYPT_N), kdf_r=str(SCRYPT_R), kdf_p=str(SCRYPT_P))
    else:
        key = secrets.token_bytes(32)
        account = "vault-" + secrets.token_hex(8)
        store_os_key(mode, service, account, key.hex())
        meta.update(key_service=service, key_account=account)
    nonce = secrets.token_bytes(12)
    meta.update(check_nonce=nonce.hex(), check_ct=aesgcm(key).encrypt(nonce, CHECK_PLAIN, CHECK_AAD).hex())
    conn.executemany("INSERT INTO meta (k, v) VALUES (?, ?)", meta.items())
    conn.commit()
    return key


def load_key(conn, args):
    meta = get_meta(conn)
    mode = meta.get("key_mode")
    if not mode:
        raise SecureFillError("保管庫が未初期化（先に add で登録する）")
    if args.key_mode not in ("auto", mode):
        raise SecureFillError(f"この保管庫の鍵の方式は {mode}（--key-mode と食い違う）", 2)
    if mode == "passphrase":
        key = derive_key(read_passphrase(args, confirm=False), bytes.fromhex(meta["kdf_salt"]),
                         int(meta["kdf_n"]), int(meta["kdf_r"]), int(meta["kdf_p"]))
    elif mode in ("keychain", "secret-tool"):
        key = load_os_key(mode, meta["key_service"], meta["key_account"])
    else:
        raise SecureFillError("鍵の方式が不明")
    from cryptography.exceptions import InvalidTag
    try:
        aesgcm(key).decrypt(bytes.fromhex(meta["check_nonce"]), bytes.fromhex(meta["check_ct"]), CHECK_AAD)
    except InvalidTag:
        raise SecureFillError("鍵が違う（パスフレーズの誤り・鍵の差し替え）") from None
    return key


def entry_aad(label, kind, origin, identifier):
    # origin・identifier を AAD に含め、DB の平文の列を書き換えると復号できなくする
    return json.dumps(["v1", label, kind, origin or "", identifier or ""], separators=(",", ":")).encode()


def get_entry(conn, label):
    row = conn.execute(
        "SELECT label, kind, origin, identifier, last4, has_totp, nonce, ct FROM entries WHERE label = ?",
        (label,),
    ).fetchone()
    if not row:
        raise SecureFillError("そのラベルは登録されていない")
    keys = ("label", "kind", "origin", "identifier", "last4", "has_totp", "nonce", "ct")
    return dict(zip(keys, row))


def decrypt_entry(key, entry):
    from cryptography.exceptions import InvalidTag
    aad = entry_aad(entry["label"], entry["kind"], entry["origin"], entry["identifier"])
    try:
        return json.loads(aesgcm(key).decrypt(entry["nonce"], entry["ct"], aad))
    except InvalidTag:
        raise SecureFillError("登録を復号できない（鍵の誤り・DB の改ざん）") from None


# ---------------------------------------------------------------- サブコマンド: add / list / rm

def cmd_add(args):
    label = validate_label(args.label)
    if not args.origin:
        raise SecureFillError("--origin が要る（入力してよい origin を登録に結び付ける）", 2)
    origin = normalize_origin(args.origin)
    if args.kind == "login":
        if not args.identifier:
            raise SecureFillError("login には --identifier が要る", 2)
    path = db_path(args.db)
    conn = open_db(path, create=True)
    try:
        exists = conn.execute("SELECT 1 FROM entries WHERE label = ?", (label,)).fetchone()
        if exists and not args.replace:
            raise SecureFillError("同じラベルが登録済み（置き換えるなら --replace）", 2)
        key = load_key(conn, args) if get_meta(conn).get("key_mode") else init_key(conn, args)
        src = SecretInput()
        identifier, last4, has_totp = None, None, 0
        if args.kind == "login":
            identifier = args.identifier
            data = {"password": src.read("パスワード: ")}
            if args.totp:
                data["totp"] = normalize_totp_secret(src.read("TOTP の secret（Base32）: "))
                has_totp = 1
        else:
            number = card_digits(src.read("カード番号: "))
            month, year = parse_exp(src.read("有効期限（MM/YY）: "))
            data = {
                "number": number, "exp_month": month, "exp_year": year,
                "cvc": validate_cvc(src.read("CVC: ")), "name": src.read("名義（任意）: ", optional=True),
            }
            last4 = number[-4:]
        nonce = secrets.token_bytes(12)
        ct = aesgcm(key).encrypt(nonce, json.dumps(data).encode(), entry_aad(label, args.kind, origin, identifier))
        conn.execute(
            "INSERT OR REPLACE INTO entries (label, kind, origin, identifier, last4, has_totp, nonce, ct, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (label, args.kind, origin, identifier, last4, has_totp, nonce, ct,
             time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
        )
        conn.commit()
    finally:
        conn.close()
    emit({"added": label, "kind": args.kind, "origin": origin})


def cmd_list(args):
    conn = open_db(db_path(args.db), create=False)
    entries = []
    if conn:
        try:
            rows = conn.execute(
                "SELECT label, kind, origin, identifier, last4, has_totp, created_at FROM entries ORDER BY label"
            ).fetchall()
        finally:
            conn.close()
        for label, kind, origin, identifier, last4, has_totp, created in rows:
            item = {"label": label, "kind": kind, "origin": origin, "created_at": created}
            if kind == "login":
                item.update(identifier=identifier, totp=bool(has_totp))
            else:
                item["last4"] = last4
            entries.append(item)
    emit({"entries": entries})


def cmd_rm(args):
    label = validate_label(args.label)
    conn = open_db(db_path(args.db), create=False)
    if not conn:
        raise SecureFillError("そのラベルは登録されていない")
    try:
        if conn.execute("DELETE FROM entries WHERE label = ?", (label,)).rowcount == 0:
            raise SecureFillError("そのラベルは登録されていない")
        conn.commit()
    finally:
        conn.close()
    emit({"removed": label})


# ---------------------------------------------------------------- CDP

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class CDP:
    """CDP の最小クライアント。エラーは method と code だけを出す（応答本文は出さない）。"""

    def __init__(self, ws_url):
        from websockets.sync.client import connect
        try:
            self._conn = connect(ws_url, open_timeout=CDP_TIMEOUT, close_timeout=2, max_size=256 * 2**20)
            self.ws = self._conn.__enter__()
        except Exception as exc:  # noqa: BLE001 - 接続先の詳細は出さない
            raise SecureFillError(f"CDP に接続できない（{type(exc).__name__}）") from None
        self.next_id = 0

    def send(self, method, params=None, session=None):
        self.next_id += 1
        msg = {"id": self.next_id, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.ws.send(json.dumps(msg))
        deadline = time.monotonic() + CDP_TIMEOUT
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise SecureFillError(f"CDP の応答が無い（{method}）")
            try:
                data = json.loads(self.ws.recv(timeout=remaining))
            except TimeoutError:
                raise SecureFillError(f"CDP の応答が無い（{method}）") from None
            if data.get("id") != self.next_id:
                continue
            if "error" in data:
                raise CDPError(method, data["error"].get("code"))
            return data.get("result", {})

    def close(self):
        try:
            self._conn.__exit__(None, None, None)
        except Exception:  # noqa: BLE001
            pass


class CDPError(SecureFillError):
    def __init__(self, method, code):
        super().__init__(f"CDP がエラーを返した（{method}・code {code}）")
        self.method = method


def check_cdp_host(url, allow_remote):
    """loopback 以外は --allow-remote-cdp と暗号化（https / wss）の両方を要る。"""
    parts = urllib.parse.urlsplit(url)
    if is_loopback_host(parts.hostname):
        return
    if not allow_remote:
        raise SecureFillError("--cdp は loopback に限る（SSH のトンネルなら loopback のまま使う。別ホストは --allow-remote-cdp）", 2)
    if parts.scheme not in ("https", "wss"):
        raise SecureFillError("loopback 以外の CDP は https / wss に限る（値が平文で流れるため）", 2)


def resolve_cdp(endpoint, allow_remote):
    """--cdp から (WebSocket URL, ページ直結か) を返す。"""
    parts = urllib.parse.urlsplit(endpoint or "")
    if parts.scheme not in ("http", "https", "ws", "wss") or not parts.hostname:
        raise SecureFillError("--cdp は http(s)://host:port か ws(s):// の URL にする", 2)
    check_cdp_host(endpoint, allow_remote)
    if parts.scheme in ("ws", "wss"):
        return endpoint, "/devtools/page/" in parts.path
    base = f"{parts.scheme}://{parts.netloc}"
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(base + "/json/version", timeout=CDP_TIMEOUT) as res:
            info = json.loads(res.read(1 << 20))
    except Exception as exc:  # noqa: BLE001
        raise SecureFillError(f"CDP のエンドポイントを読めない（{type(exc).__name__}）") from None
    ws_url = info.get("webSocketDebuggerUrl") or ""
    if not ws_url.startswith(("ws://", "wss://")):
        raise SecureFillError("CDP のエンドポイントに webSocketDebuggerUrl が無い")
    check_cdp_host(ws_url, allow_remote)
    ws_parts = urllib.parse.urlsplit(ws_url)
    if is_loopback_host(parts.hostname):
        if not is_loopback_host(ws_parts.hostname):
            raise SecureFillError("loopback の CDP が別ホストの WebSocket を返した。接続しない")
    elif (ws_parts.hostname, ws_parts.port) != (parts.hostname, parts.port):
        raise SecureFillError("CDP の WebSocket の宛先が --cdp と違う。接続しない")
    return ws_url, False


def page_origin_or_none(url):
    try:
        return normalize_origin(url)
    except SecureFillError:
        return None


def choose_target(cdp, wanted, stored_origin):
    pages = [t for t in cdp.send("Target.getTargets").get("targetInfos", []) if t.get("type") == "page"]
    if wanted:
        hits = [t for t in pages if t.get("targetId") == wanted] or [
            t for t in pages if (t.get("url") or "").startswith(wanted)
        ]
    elif stored_origin:
        hits = [t for t in pages if page_origin_or_none(t.get("url")) == stored_origin]
    else:
        hits = pages
    if len(hits) != 1:
        raise SecureFillError(f"対象のタブを 1 つに絞れない（候補 {len(hits)} 件。--target で指定する）")
    attached = cdp.send("Target.attachToTarget", {"targetId": hits[0]["targetId"], "flatten": True})
    return attached["sessionId"]


class Page:
    def __init__(self, cdp, session):
        self.cdp, self.session = cdp, session

    def send(self, method, params=None):
        return self.cdp.send(method, params, self.session)

    def main_frame(self):
        """ブラウザ側の main frame の origin と loaderId（ページの JS からは偽れない）。

        securityOrigin だけを正とする。opaque origin（sandbox 付きのページ等。"null"）は None になり、
        url へは戻らない（url は opaque なページでも元の URL を示すため）。
        """
        frame = self.send("Page.getFrameTree")["frameTree"]["frame"]
        origin = page_origin_or_none(frame.get("securityOrigin") or "")
        return origin, frame.get("loaderId")


def node_info(page, node_id):
    node = page.send("DOM.describeNode", {"nodeId": node_id})["node"]
    attrs = node.get("attributes", [])
    return node.get("nodeName", "").upper(), {attrs[i].lower(): attrs[i + 1] for i in range(0, len(attrs) - 1, 2)}


def fillable(page, node_id, field):
    name, attrs = node_info(page, node_id)
    if name not in ("INPUT", "TEXTAREA") or "disabled" in attrs or "readonly" in attrs:
        return False
    itype = attrs.get("type", "").lower() if name == "INPUT" else ""
    if field == "password":
        if itype != "password" or "new-password" in attrs.get("autocomplete", "").lower():
            return False
    elif itype not in TEXT_TYPES:
        return False
    try:
        quad = page.send("DOM.getBoxModel", {"nodeId": node_id})["model"]
        if not (quad.get("width", 0) > 0 and quad.get("height", 0) > 0):
            return False
        obj = page.send("DOM.resolveNode", {"nodeId": node_id}).get("object", {}).get("objectId")
        if not obj:
            return False
        res = page.send("Runtime.callFunctionOn", {
            "objectId": obj, "functionDeclaration": VISIBLE_JS, "returnByValue": True})
    except CDPError:
        return False
    return res.get("result", {}).get("value") is True


# 大きさのある欄でも、見えない欄（honeypot・閉じたダイアログの複製フォーム）には入れない。
# 祖先の hidden・inert・aria-hidden と、CSS の visibility・opacity（祖先を含む）を確かめる。
VISIBLE_JS = """function() {
  if (this.closest('[hidden],[inert],[aria-hidden="true"]')) return false;
  if (typeof this.checkVisibility === 'function' &&
      !this.checkVisibility({checkOpacity: true, checkVisibilityCSS: true})) return false;
  // checkVisibility の有無にかかわらず自分でも確かめる。visibility は継承されるので欄自身の計算値だけを見る
  // （親が hidden でも子が visible なら見える）。display と opacity は祖先まで辿る
  if (getComputedStyle(this).visibility !== 'visible') return false;
  for (let el = this; el; el = el.parentElement) {
    const s = getComputedStyle(el);
    if (s.display === 'none' || parseFloat(s.opacity) === 0) return false;
  }
  return true;
}"""


def find_field(page, root, field, selector):
    """欄を探す。指定のセレクタで見つかった欄が入力に向かなければエラー（パスワードは type=password だけ）。"""
    for sel in [selector] if selector else SELECTORS[field]:
        try:
            ids = page.send("DOM.querySelectorAll", {"nodeId": root, "selector": sel})["nodeIds"]
        except CDPError:
            if selector:
                raise SecureFillError(f"--selector-{field.replace('_', '-')} のセレクタが正しくない", 2) from None
            continue
        for node_id in ids:
            if fillable(page, node_id, field):
                return node_id
        if selector and ids:
            raise SecureFillError(f"--selector-{field.replace('_', '-')} の欄には入力できない（種類・状態・非表示）")
    return None


# 検証済みのノードの中で、origin の確認と値の設定を 1 回の実行で行う（focus の移動や iframe に左右されない）。
# 値と origin は arguments で渡し、関数の文字列には埋め込まない。戻り値: 設定後の長さ、-2 は確認の不一致。
SET_VALUE_JS = """function(v, want) {
  if (!this.isConnected || window.top !== window || location.origin !== want) return -2;
  const proto = this instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  const desc = Object.getOwnPropertyDescriptor(proto, 'value');
  if (!(this instanceof proto.constructor) || !desc || !desc.set) return -2;
  this.focus();
  desc.set.call(this, v);
  this.dispatchEvent(new Event('input', {bubbles: true}));
  this.dispatchEvent(new Event('change', {bubbles: true}));
  return typeof this.value === 'string' ? this.value.length : -1;
}"""


def insert(page, node_id, text, expected):
    """入力の直前に main frame の origin・loaderId を CDP で確かめ、検証済みのノードの中で値を設定する。

    - 前提: node_id は main frame の文書から探した欄。ページが読み込み直されると objectId が無効になり失敗する
    - エラー: 確認の不一致・ノードの消失は SecureFillError（値は入れない）
    """
    if page.main_frame() != expected:
        raise SecureFillError("入力の直前にページが変わった（origin か読み込みが違う）。中止した")
    try:
        obj = page.send("DOM.resolveNode", {"nodeId": node_id})["object"]["objectId"]
        res = page.send("Runtime.callFunctionOn", {
            "objectId": obj, "functionDeclaration": SET_VALUE_JS, "returnByValue": True,
            "arguments": [{"value": text}, {"value": expected[0]}],
        })
    except CDPError:
        raise SecureFillError("入力の直前に欄かページが変わった。中止した") from None
    if "exceptionDetails" in res:
        raise SecureFillError("欄に値を設定できなかった。中止した")
    length = res.get("result", {}).get("value")
    if length == -2:
        raise SecureFillError("入力先の欄の origin が期待と一致しない。中止した")
    return isinstance(length, int) and length > 0


def confirm_card(label, last4, origin):
    try:
        tty = open("/dev/tty", "r+b", buffering=0)
    except OSError:
        raise SecureFillError("カードの入力には端末での確認が要る（/dev/tty が無いため拒否した）") from None
    with tty:
        tty.write(f"カード {label}（下 4 桁 {last4}）を {origin} に入力します。よろしいですか [y/N]: ".encode())
        answer = tty.readline(64).decode(errors="replace").strip().lower()
    if answer not in ("y", "yes"):
        raise SecureFillError("カードの入力を取りやめた")


def cmd_fill(args):
    label = validate_label(args.label)
    conn = open_db(db_path(args.db), create=False)
    if not conn:
        raise SecureFillError("保管庫が無い（先に add で登録する）")
    try:
        entry = get_entry(conn, label)
        if args.totp and not entry["has_totp"]:
            raise SecureFillError("この登録には TOTP の secret が無い", 2)
        wanted = entry["origin"]
        if not wanted:
            raise SecureFillError("origin の無い登録は使えない（--origin を付けて --replace で登録し直す）", 2)
        ws_url, direct = resolve_cdp(args.cdp, args.allow_remote_cdp)
        if direct and args.target:
            raise SecureFillError("タブの ws://…/devtools/page/<id> を渡したときは --target を使えない（どちらか一方にする）", 2)
        cdp = CDP(ws_url)
        try:
            session = None if direct else choose_target(cdp, args.target, wanted)
            page = Page(cdp, session)
            expected = page.main_frame()
            origin = expected[0]
            if origin != wanted:
                raise SecureFillError(f"ページの origin（{origin}）が期待する origin と一致しない。入力しない")
            root = page.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"]
            plan = plan_fields(page, root, entry, args)
            check_plan(entry["kind"], plan)
            if entry["kind"] == "card":
                confirm_card(label, entry["last4"], origin)
            data = decrypt_entry(load_key(conn, args), entry)
            filled_fields, failed = [], False
            for field, node_id in plan:
                value = field_value(field, data, entry, page, node_id)
                if not value:
                    continue  # 登録の無い任意の値（カードの名義）は欄に触れない
                if insert(page, node_id, value, expected):
                    filled_fields.append(field)
                else:
                    failed = True
                    break  # 1 欄でも入らなければ残りの欄には入れない
            data.clear()
        finally:
            cdp.close()
    finally:
        conn.close()
    emit({"filled": len(filled_fields), "origin": origin, "identifier_filled": "identifier" in filled_fields})
    return fill_exit_code(entry["kind"], filled_fields, failed)


def check_plan(kind, plan):
    """入力の前（カードの確認・復号の前）に止める条件。欄が 1 つも無い・カードで番号の欄が無いときはエラー。"""
    if not plan:
        raise SecureFillError("入力できる欄が見つからない")
    if kind == "card" and not any(field == "number" for field, _ in plan):
        raise SecureFillError("カード番号の欄が見つからない（ほかの欄にも入れない）")


def fill_exit_code(kind, filled_fields, failed):
    """fill の終了コード。見つけた欄に入らなかった・1 欄も入らない・カードの番号が入らないときは 1。

    ログインは ID だけ・TOTP だけの段もあるので、ページに無い欄は失敗に数えない。
    """
    if failed or not filled_fields:
        return 1
    if kind == "card" and "number" not in filled_fields:
        return 1
    return 0


def plan_fields(page, root, entry, args):
    if entry["kind"] == "login":
        fields = ["identifier", "password"] + (["totp"] if args.totp else [])
    else:
        fields = ["number", "exp", "cvc", "name"]
    plan = []
    for field in fields:
        node = find_field(page, root, field, getattr(args, "selector_" + field, None))
        if node:
            plan.append((field, node))
        elif field == "exp":
            for part in ("exp_month", "exp_year"):
                node = find_field(page, root, part, getattr(args, "selector_" + part, None))
                if node:
                    plan.append((part, node))
    return plan


def field_value(field, data, entry, page, node_id):
    if field == "identifier":
        return entry["identifier"]
    if field == "totp":
        return totp(data["totp"])
    if field == "exp":
        return f"{data['exp_month']}/{data['exp_year'][2:]}"
    if field == "exp_month":
        return data["exp_month"]
    if field == "exp_year":
        return data["exp_year"][2:] if node_info(page, node_id)[1].get("maxlength") == "2" else data["exp_year"]
    return data[field]


# ---------------------------------------------------------------- CLI

def emit(obj):
    print(json.dumps(obj, ensure_ascii=False))


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--db", help=f"保管庫の DB（既定は ${DB_ENV} か {DEFAULT_DB}）")
    common.add_argument("--key-mode", choices=["auto", "keychain", "secret-tool", "passphrase"], default="auto",
                        help="鍵の置き場所。初回の add で決まり、DB に記録される")
    common.add_argument("--keychain-service", help=f"キーチェーン / Secret Service の service 名（既定 {DEFAULT_SERVICE}。初回だけ有効）")
    common.add_argument("--passphrase-stdin", action="store_true", help="パスフレーズを stdin の 1 行目から読む")

    parser = argparse.ArgumentParser(prog="secure_fill.py", description="値を LLM に見せずにフォームへ入力する保管庫")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="登録する（値は隠し入力か stdin）")
    add_sub = add.add_subparsers(dest="kind", required=True)
    login = add_sub.add_parser("login", parents=[common])
    login.add_argument("label")
    login.add_argument("--origin", required=True)
    login.add_argument("--identifier", required=True)
    login.add_argument("--totp", action="store_true", help="TOTP の secret も登録する")
    login.add_argument("--replace", action="store_true")
    card = add_sub.add_parser("card", parents=[common])
    card.add_argument("label")
    card.add_argument("--origin", required=True)
    card.add_argument("--replace", action="store_true")
    for p in (login, card):
        p.set_defaults(func=cmd_add)
    card.set_defaults(identifier=None, totp=False)

    lst = sub.add_parser("list", parents=[common], help="メタデータだけを出す")
    lst.set_defaults(func=cmd_list)
    rm = sub.add_parser("rm", parents=[common], help="削除する")
    rm.add_argument("label")
    rm.set_defaults(func=cmd_rm)

    fill = sub.add_parser("fill", parents=[common], help="CDP でフォームへ入力する（送信はしない）")
    fill.add_argument("label")
    fill.add_argument("--cdp", required=True, help="http://127.0.0.1:<port> か ws(s):// の URL")
    fill.add_argument("--target", help="タブの id か URL の前方一致")
    fill.add_argument("--totp", action="store_true", help="TOTP を生成して入力する")
    fill.add_argument("--allow-remote-cdp", action="store_true", help="loopback 以外の CDP を許す")
    for name in ("identifier", "password", "totp", "number", "exp", "exp-month", "exp-year", "cvc", "name"):
        flags = [f"--selector-{name}"]
        flags += {"identifier": ["--selector-user"], "password": ["--selector-pass"]}.get(name, [])
        fill.add_argument(*flags, dest="selector_" + name.replace("-", "_"))
    fill.set_defaults(func=cmd_fill)
    return parser


def main(argv=None):
    os.umask(0o077)
    args = build_parser().parse_args(argv)
    try:
        rc = args.func(args)
        return rc or 0
    except SecureFillError as exc:
        print(f"secure-fill: {exc}", file=sys.stderr)
        return exc.code
    except KeyboardInterrupt:
        print("secure-fill: 中断した", file=sys.stderr)
        return 130
    except ImportError as exc:
        print(f"secure-fill: 依存が無い（{exc.name}。scripts/requirements.txt を入れる）", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - 値を含みうるので本文と traceback は出さない
        print(f"secure-fill: 予期しないエラー（{type(exc).__name__}）", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
