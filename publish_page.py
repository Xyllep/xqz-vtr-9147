#!/usr/bin/env python3
"""Публикация защищённой страницы с VPN-ссылкой + QR в docs/ (для GitHub Pages)."""
import json, hashlib, html, os, datetime, pathlib

pwd = os.environ["PAGE_PASSWORD"]
acc = json.load(open("combined_account.json" if os.path.exists("combined_account.json") else "mutabor_account.json"))
link = acc["subscription_url"]
pwd_hash = hashlib.sha256(pwd.encode()).hexdigest()

page = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>VPN</title>
<script src="https://cdn.jsdelivr.net/npm/qrcode@1.5.3/build/qrcode.min.js"></script>
<style>
body{{font-family:Arial,sans-serif;background:#0d0b14;color:#eee;display:flex;justify-content:center;padding:20px}}
.card{{max-width:520px;width:100%;background:#181428;border-radius:16px;padding:26px;text-align:center;border:1px solid rgba(139,92,246,.2)}}
input{{width:100%;padding:12px;font-size:16px;border-radius:10px;border:1px solid #444;background:#13101e;color:#eee;box-sizing:border-box}}
button{{margin-top:12px;padding:12px 22px;font-size:16px;border-radius:10px;border:0;background:#a855f7;color:#fff;cursor:pointer}}
.link{{font-size:17px;background:#13101e;padding:14px;border-radius:10px;word-break:break-all;margin:14px 0}}
#qr{{background:#fff;padding:10px;border-radius:10px;display:inline-block}}
.err{{color:#ff7b7b}}
</style></head><body><div class="card">
<div id="login"><h2>🔐 Введите пароль</h2>
<input type="password" id="p" placeholder="пароль" onkeydown="if(event.key=='Enter')go()">
<br><button onclick="go()">Открыть</button><p id="e" class="err"></p></div>
<div id="content" style="display:none">
<h2>✅ Ваша Mutabor VPN-подписка</h2>
<div class="link" id="l"></div>
<button onclick="navigator.clipboard.writeText(document.getElementById('l').textContent);this.textContent='Скопировано ✅'">Копировать ссылку</button>
<div style="margin-top:16px"><div id="qr"></div><p>Наведите камеру Happ на QR</p></div>
<h3>Как подключить в Happ</h3>
<p style="text-align:left">📱 Телефон: откройте Happ → «+» → «Добавить подписку» → вставьте ссылку или отсканируйте QR.<br>💻 ПК: скопируйте ссылку → Happ → Add subscription.</p>
<p style="color:#888;font-size:12px">Обновлено: {datetime.datetime.now(datetime.timezone.utc).strftime('%d.%m.%Y %H:%M')} UTC · группа серверов: {acc.get('server_group','')}<br>Ссылка меняется — просто заходите сюда снова.</p>
</div></div>
<script>
const H='{pwd_hash}', LINK='{html.escape(link, quote=True)}';
async function go(){{
  const h=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(document.getElementById('p').value));
  if([...new Uint8Array(h)].map(b=>b.toString(16).padStart(2,'0')).join('')===H){{
    document.getElementById('login').style.display='none';
    document.getElementById('content').style.display='block';
    document.getElementById('l').textContent=LINK;
    new QRCode(document.getElementById('qr'),{{text:LINK,width:220,height:220}});
  }} else document.getElementById('e').textContent='Неверный пароль';
}}
</script></body></html>"""

pathlib.Path("docs").mkdir(exist_ok=True)
pathlib.Path("docs/index.html").write_text(page, encoding="utf-8")
print("[page] docs/index.html обновлён")
