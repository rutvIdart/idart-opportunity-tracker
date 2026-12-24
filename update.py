"""Daily updater: checks organizer pages, pulls date/fee/eligibility clues,
discovers new opportunities via news feeds, writes docs/data.json."""
import json, re, datetime as dt, urllib.parse, xml.etree.ElementTree as ET
import requests
from bs4 import BeautifulSoup

UA = {"User-Agent": "Mozilla/5.0 (iDART opportunity tracker)"}
NOW = dt.datetime.now(dt.timezone.utc)
MONTHS = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DATE_RE = re.compile(rf"\b{MONTHS}\.?\s+\d{{1,2}}(?:\s*[-–]\s*\d{{1,2}})?,?\s+20\d\d\b|\b\d{{1,2}}(?:\s*[-–]\s*\d{{1,2}})?\s+{MONTHS}\.?,?\s+20\d\d\b", re.I)
TOPICS = {
  "deadline": ["deadline", "close", "closing", "due", "submit by", "last date", "extended"],
  "opening": ["open", "launch", "accepting"],
  "event_date": ["event", "conference", "ceremony", "show", "summit", "takes place", "held"],
  "fee": ["fee", "cost", "price", "$", "€", "£", "usd", "pricing"],
  "eligibility": ["eligib", "who can enter", "open to", "must be", "qualif"],
  "requirements": ["submission", "entry form", "requirement", "word", "supporting", "nominate", "how to enter"],
}

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if 25 < len(s.strip()) < 400]

def extract(text):
    out = {}
    sents = sentences(text)
    for key, words in TOPICS.items():
        hits = []
        for s in sents:
            low = s.lower()
            if any(w in low for w in words) and (key not in ("deadline","opening","event_date") or DATE_RE.search(s)):
                if s not in hits: hits.append(s)
            if len(hits) == 3: break
        out[key] = hits
    out["all_dates"] = sorted(set(m.group(0) for m in DATE_RE.finditer(text)))[:12]
    return out

def check(op, previous):
    rec = dict(op)
    try:
        r = requests.get(op["url"], headers=UA, timeout=25)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        for t in soup(["script", "style", "noscript"]): t.decompose()
        text = soup.get_text("\n", strip=True)
        rec.update(status="ok", error=None, checked_at=NOW.isoformat(), details=extract(text))
        old = previous.get(op["id"], {}).get("details", {})
        rec["changed"] = bool(old) and old.get("all_dates") != rec["details"]["all_dates"]
        rec["last_success"] = NOW.isoformat()
    except Exception as e:
        prev = previous.get(op["id"], {})
        rec.update(status="failed", error=str(e)[:200], checked_at=NOW.isoformat(),
                   details=prev.get("details", {}), last_success=prev.get("last_success"), changed=False)
    return rec

def discover(queries, known_urls):
    found, seen = [], set()
    for q in queries:
        url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(q + " when:30d") + "&hl=en&gl=US&ceid=US:en"
        try:
            r = requests.get(url, headers=UA, timeout=25); r.raise_for_status()
            for item in ET.fromstring(r.content).iter("item"):
                title = (item.findtext("title") or "").strip()
                link = item.findtext("link") or ""
                if title.lower() in seen or link in known_urls: continue
                seen.add(title.lower())
                found.append({"title": title, "link": link, "published": item.findtext("pubDate"),
                              "source": (item.find("source").text if item.find("source") is not None else ""), "query": q})
        except Exception as e:
            found.append({"title": f"Discovery search failed: {q}", "link": "", "error": str(e)[:150], "query": q})
    return found[:60]

def main():
    cfg = json.load(open("sources.json"))
    try: prev = {o["id"]: o for o in json.load(open("docs/data.json"))["opportunities"]}
    except Exception: prev = {}
    ops = [check(o, prev) for o in cfg["opportunities"]]
    leads = discover(cfg["discovery_queries"], {o["url"] for o in cfg["opportunities"]})
    failed = sum(o["status"] == "failed" for o in ops)
    data = {"updated_at": NOW.isoformat(), "checked": len(ops), "failed": failed,
            "opportunities": ops, "new_leads": leads}
    json.dump(data, open("docs/data.json", "w"), indent=1, ensure_ascii=False)
    print(f"checked={len(ops)} failed={failed} leads={len(leads)}")

if __name__ == "__main__":
    main()
