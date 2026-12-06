#!/usr/bin/env python3
"""ADB driver: create a Google account on the emulator, skipping phone where possible.
Screenshots every step into probe/. Credentials printed at the end."""
import os, re, subprocess, time, random, string, json

ADB = os.environ.get("ADB", "adb")
OUT = "probe"
os.makedirs(OUT, exist_ok=True)

def sh(cmd, timeout=30):
    return subprocess.run([ADB]+cmd.split(), capture_output=True, text=True, timeout=timeout)

def dump():
    sh("shell uiautomator dump /sdcard/ui.xml", 25)
    r = sh("shell cat /sdcard/ui.xml", 25)
    return r.stdout or ""

def nodes(xml):
    out = []
    for m in re.finditer(r'<node[^>]*/>|<node[^>]*>', xml):
        tag = m.group(0)
        def a(k):
            mm = re.search(k + r'="([^"]*)"', tag)
            return mm.group(1) if mm else ""
        if a("text") or a("resource-id") or a("bounds"):
            out.append({"text": a("text"), "rid": a("resource-id"),
                        "desc": a("content-desc"), "clickable": a("clickable")=="true",
                        "bounds": a("bounds")})
    return out

def center(bounds):
    m = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
    if not m: return None
    x1,y1,x2,y2 = map(int, m.groups())
    return ((x1+x2)//2, (y1+y2)//2)

def tap(x, y):
    sh(f"shell input tap {x} {y}", 15)

def tap_text(txt, exact=False):
    xml = dump()
    for n in nodes(xml):
        t = n["text"].strip().lower()
        if (t == txt.lower()) if exact else (txt.lower() in t):
            c = center(n["bounds"])
            if c:
                print(f"tap '{n['text'][:40]}' at {c}", flush=True)
                tap(*c)
                time.sleep(3)
                return True
    print(f"NOT FOUND: {txt}", flush=True)
    return False

def shot(name):
    sh(f"shell screencap -p /sdcard/{name}.png", 25)
    sh(f"pull /sdcard/{name}.png {OUT}/{name}.png", 30)

def type_text(t):
    sh(f"shell input text '{t}'", 20)

def rand(n=10):
    return "".join(random.choices(string.ascii_lowercase+string.digits, k=n))

def wait_for(txts, timeout=40):
    """Wait until one of txts appears; returns matched text or None."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        xml = dump()
        for n in nodes(xml):
            for t in txts:
                if t.lower() in n["text"].lower():
                    return t
        time.sleep(3)
    return None

user = rand(9)
pw = "Vx" + rand(8) + "7z"
first, last = "Alex", "Berg"
day, mon, year = str(random.randint(1,28)), ["January","February","March","April","May","June","July","August","September","October","November","December"][random.randint(0,11)], str(random.randint(1985,1999))

creds = {"email": None, "password": pw, "first": first, "last": last, "user": user}

print("=== open Add account ===", flush=True)
sh("shell am start -a android.settings.ADD_ACCOUNT_SETTINGS", 20)
time.sleep(6)
shot("step1_add_account")
tap_text("Google", exact=True)
time.sleep(10)
shot("step2_signin_page")

print("=== create account ===", flush=True)
tap_text("Create account")
time.sleep(5)
shot("step3_create_type")
tap_text("For my personal use")
time.sleep(5)
shot("step4_name")
tap_text("First name", exact=True)
type_text(first)
# last name field
xml = dump()
bounds = [center(n["bounds"]) for n in nodes(xml) if "Last name" in n["text"]]
if bounds:
    tap(*bounds[0])
type_text(last)
shot("step5_name_filled")
tap_text("Next")
time.sleep(6)
shot("step6_birthday")
# birthday fields: day / month / year spinners
xml = dump()
print(json.dumps(nodes(xml), ensure_ascii=False)[:1500], flush=True)
# month select
tap_text("Month", exact=True)
time.sleep(2)
shot("step7_month_list")
tap_text(mon)
time.sleep(2)
tap_text("Day", exact=True)
time.sleep(2)
shot("step8_day_list")
tap_text(day, exact=True)
time.sleep(2)
tap_text("Year", exact=True)
type_text(year)
shot("step9_bday_filled")
tap_text("Next")
time.sleep(6)
shot("step10_gender")
tap_text("Gender", exact=True)
time.sleep(2)
tap_text("Male", exact=True)
time.sleep(2)
tap_text("Next")
time.sleep(8)
shot("step11_phone_or_email")

# Сохраняем экран: если тут появляется "Skip"/phone — пишем что видим, продолжаем по ситуации
if tap_text("Skip", exact=True):
    print("PHONE SKIPPED", flush=True)
    time.sleep(5)
tap_text("Yes, I'm in")
time.sleep(6)
shot("step12_email_choice")
# выбрать gmail или свой адрес
if not tap_text("Create a Gmail address", exact=True):
    tap_text("Use your existing email")
    time.sleep(4)
    tap_text("Email")
    type_text(f"{user}@gmail.com")
    tap_text("Next")
time.sleep(6)
shot("step13_email")
tap_text("Next")
time.sleep(6)
shot("step14_password")
tap_text("Password", exact=True)
type_text(pw)
tap_text("Next")
time.sleep(6)
shot("step15_confirm")
tap_text("Password", exact=True)
type_text(pw)
tap_text("Next")
time.sleep(8)
shot("step16_agree")
tap_text("I agree")
time.sleep(12)
shot("step17_done")
tap_text("Next")
time.sleep(6)
tap_text("I agree")
time.sleep(8)
shot("step18_final")

creds["email"] = f"{user}@gmail.com"
open(f"{OUT}/credentials.json","w").write(json.dumps(creds, indent=1))
print("CREDS:", json.dumps(creds), flush=True)
print("DONE", flush=True)
