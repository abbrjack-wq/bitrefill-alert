#!/usr/bin/env python3
"""Controlla il prezzo della Amazon.it Gift Card da 200 EUR su Bitrefill
e manda una notifica (ntfy e/o mail) quando scende sotto la soglia."""
import json, os, re, smtplib, sys, urllib.request
from email.message import EmailMessage

URL = "https://www.bitrefill.com/it/it/gift-cards/amazon_it-italy/"
THRESHOLD = float(os.environ.get("THRESHOLD", "205"))   # notifica se prezzo < soglia
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
STATE_FILE = "state.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
                  "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Accept-Language": "it-IT,it;q=0.9",
}

def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def to_float(s):
    s = s.strip()
    if "," in s and "." in s:           # 1.234,56 oppure 1,234.56
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    else:
        s = s.replace(",", ".")
    return float(s)

def clean_text(html):
    html = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html)
    text = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", text)

def find_price(html):
    """Ritorna (prezzo, valuta) del pacchetto da 200 EUR, oppure None."""
    text = clean_text(html)
    # 1) "200 EUR" seguito da simbolo+prezzo, es. "200 EUR $229.14" o "200 EUR EUR 208.59"
    m = re.search(r"\b200\s*EUR\s*([$\u20ac])\s?(\d{1,4}(?:[.,]\d{2}))", text)
    if m:
        return to_float(m.group(2)), ("USD" if m.group(1) == "$" else "EUR")
    # 2) "200 EUR 229,14 USD" (elenco dei pacchetti)
    m = re.search(r"\b200\s*EUR\s*(\d{1,4}(?:[.,]\d{2}))\s*(USD|EUR)\b", text)
    if m:
        return to_float(m.group(1)), m.group(2)
    # 3) dati JSON incorporati (Next.js)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if m:
        try:
            data = json.loads(m.group(1))
        except ValueError:
            data = None
        found = []
        def walk(o):
            if isinstance(o, dict):
                val = o.get("value") or o.get("packageValue")
                price = o.get("price") or o.get("eurPrice") or o.get("priceEur")
                if val in (200, "200") and isinstance(price, (int, float, str)):
                    try: found.append(float(price))
                    except ValueError: pass
                for v in o.values(): walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        walk(data)
        if found:
            return min(found), "EUR"
    return None

def debug_dump(html):
    text = clean_text(html)
    print(f"[debug] html={len(html)} caratteri, testo={len(text)} caratteri")
    print("[debug] __NEXT_DATA__ presente:", "__NEXT_DATA__" in html)
    print("[debug] 'noscript/JavaScript':", "JavaScript" in text)
    for kw in ("200 EUR", "229", "208", "USD", "\u20ac"):
        for m in list(re.finditer(re.escape(kw), text))[:2]:
            a, b = max(0, m.start()-80), m.end()+80
            print(f"[debug] ...{kw}...: {text[a:b]}")
    print("[debug] inizio testo:", text[:800])

def notify(title, msg):
    if NTFY_TOPIC:
        req = urllib.request.Request(
            f"https://ntfy.sh/{NTFY_TOPIC}", data=msg.encode("utf-8"),
            headers={"Title": title, "Click": URL, "Priority": "high", "Tags": "moneybag"})
        urllib.request.urlopen(req, timeout=30)
    if os.environ.get("SMTP_USER") and os.environ.get("MAIL_TO"):
        m = EmailMessage()
        m["Subject"], m["From"], m["To"] = title, os.environ["SMTP_USER"], os.environ["MAIL_TO"]
        m.set_content(f"{msg}\n{URL}")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
            s.send_message(m)

def main():
    html = fetch(URL)
    res = find_price(html)
    if res is None:
        print("Prezzo non trovato nella pagina.", file=sys.stderr)
        debug_dump(html)
        sys.exit(1)
    price, cur = res
    print(f"Prezzo attuale: {price:.2f} {cur} (soglia {THRESHOLD:.2f})")

    try:
        last = json.load(open(STATE_FILE)).get("last_notified")
    except Exception:
        last = None

    if os.environ.get("TEST_NOTIFY"):
        notify("Test Bitrefill", f"Notifica di prova. Prezzo attuale: {price:.2f} {cur}")
        return
    if price < THRESHOLD and price != last:
        notify("Prezzo sceso! Amazon.it 200 EUR",
               f"Ora costa {price:.2f} {cur} (soglia {THRESHOLD:.2f}).")
        json.dump({"last_notified": price}, open(STATE_FILE, "w"))
    elif price >= THRESHOLD and last is not None:
        json.dump({"last_notified": None}, open(STATE_FILE, "w"))  # rimette in allerta

if __name__ == "__main__":
    main()
