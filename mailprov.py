#!/usr/bin/env python3
"""Multi-provider disposable email with automatic fallback.

Провайдеры (в порядке приоритета):
  1. mail.tm        — регистрация ящика, JWT, /messages (домены euploading.com)
  2. tempmail.plus  — без регистрации: любой адрес @mailto.plus, чтение по API
  3. guerrillamail  — API с сессией, домены guerrillamailblock.com

API: Mailbox(provider).email ; mailbox.code(timeout=150) -> '123456'
     create_mailbox() перебирает провайдеров до первого живого.
"""
import json, random, string, re, time, urllib.request, urllib.error

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

def _req(url, data=None, headers=None, method=None, timeout=25, as_json=True):
    h = {"User-Agent": UA, "Accept": "application/json"}
    if data is not None and not isinstance(data, bytes):
        data = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    last = None
    for i in range(3):
        try:
            with urllib.request.urlopen(r, timeout=timeout) as resp:
                b = resp.read().decode(errors="replace")
                return json.loads(b) if as_json else b
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (i + 1)); last = e; continue
            raise
        except Exception as e:
            last = e; time.sleep(3)
    raise last

def _rand(n=10):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=n))

class MailTM:
    name = "mail.tm"
    API = "https://api.mail.tm"
    def __init__(self):
        d = _req(f"{self.API}/domains")
        doms = d["hydra:member"] if isinstance(d, dict) else d
        self.email = f"{_rand()}@{doms[0]['domain']}"
        self.pw = "Mx" + _rand(12) + "!1"
        _req(f"{self.API}/accounts", {"address": self.email, "password": self.pw})
        self.tok = _req(f"{self.API}/token", {"address": self.email, "password": self.pw})["token"]
    def _msgs(self):
        d = _req(f"{self.API}/messages", headers={"Authorization": "Bearer " + self.tok})
        return d["hydra:member"] if isinstance(d, dict) else d
    def code(self, timeout=150, interval=4):
        end = time.time() + timeout
        while time.time() < end:
            try:
                for m in self._msgs():
                    full = _req(f"{self.API}/messages/{m['id']}", headers={"Authorization": "Bearer " + self.tok})
                    txt = (full.get("text") or "") + " " + str(full.get("subject") or "")
                    mm = re.search(r"\b(\d{6})\b", txt)
                    if mm:
                        return mm.group(1)
            except Exception:
                pass
            time.sleep(interval)
        raise TimeoutError("mail.tm: код не пришёл")

class TempMailPlus:
    name = "tempmail.plus"
    API = "https://tempmail.plus/api"
    def __init__(self):
        self.email = f"{_rand()}@mailto.plus"
        # проверяем, что inbox доступен
        _req(f"{self.API}/mails?email={urllib.request.quote(self.email)}&limit=1")
    def code(self, timeout=150, interval=4):
        end = time.time() + timeout
        seen = set()
        while time.time() < end:
            try:
                d = _req(f"{self.API}/mails?email={urllib.request.quote(self.email)}&limit=20")
                for m in (d.get("mail_list") or []):
                    mid = m.get("mail_id")
                    if mid in seen:
                        continue
                    seen.add(mid)
                    try:
                        full = _req(f"{self.API}/mails/{mid}?email={urllib.request.quote(self.email)}")
                        dm = full.get("mail") or full
                        txt = " ".join(str(dm.get(k) or "") for k in ("subject", "text", "html"))
                        mm = re.search(r"\b(\d{6})\b", txt)
                        if mm:
                            return mm.group(1)
                    except Exception:
                        pass
            except Exception:
                pass
            time.sleep(interval)
        raise TimeoutError("tempmail.plus: код не пришёл")

class GuerrillaMail:
    name = "guerrillamail"
    API = "https://api.guerrillamail.com/ajax.php"
    def __init__(self):
        d = _req(f"{self.API}?f=get_email_address&lang=en", headers={"Cookie": ""})
        self.email = d["email_addr"]
        self.sid = d["sid_token"]
        self.seq = 0
    def code(self, timeout=150, interval=5):
        end = time.time() + timeout
        while time.time() < end:
            try:
                d = _req(f"{self.API}?f=check_email&seq={self.seq}&sid_token={self.sid}")
                lst = d.get("list") or []
                for m in lst:
                    self.seq = max(self.seq, int(m.get("mail_id", 0)))
                    body = _req(f"{self.API}?f=fetch_email&email_id={m['mail_id']}&sid_token={self.sid}", timeout=30)
                    txt = " ".join(str(body.get(k) or "") for k in ("mail_subject", "mail_body"))
                    mm = re.search(r"\b(\d{6})\b", txt)
                    if mm:
                        return mm.group(1)
            except Exception:
                pass
            time.sleep(interval)
        raise TimeoutError("guerrillamail: код не пришёл")

PROVIDERS = [MailTM, TempMailPlus, GuerrillaMail]

def create_mailbox(order=None):
    """Перебирает провайдеров, возвращает первый живой Mailbox."""
    last = None
    for P in (order or PROVIDERS):
        try:
            mb = P()
            print(f"[mail] {mb.name}: {mb.email}")
            return mb
        except Exception as e:
            print(f"[mail] {P.name} недоступен: {type(e).__name__} {str(e)[:80]}")
            last = e
    raise RuntimeError(f"все почтовые провайдеры недоступны: {last}")
