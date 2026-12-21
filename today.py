import json, re, random, sys, urllib.request, urllib.parse, datetime
from zoneinfo import ZoneInfo

MONTHS = ["januar","februar","mars","april","mai","juni","juli","august","september","oktober","november","desember"]

def clean(t):
    t = re.sub(r"<ref[^>]*/>", "", t)
    t = re.sub(r"<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"'{2,}", "", t)
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", t).strip()

def sections(w):
    out, cur = {"_intro": []}, "_intro"
    for line in w.splitlines():
        m = re.match(r"^(=+)\s*(.*?)\s*=+\s*$", line)
        if m:
            cur = m.group(2); out[cur] = []; continue
        out[cur].append(line)
    return out

def bullets(lines):
    res = []
    for l in lines:
        if not l.startswith("*"): continue
        t = clean(l.lstrip("* "))
        m = re.match(r"^(\d{1,4})\s*[–-]\s*(.+)$", t)
        if m: res.append({"year": m.group(1), "text": m.group(2)})
        elif t: res.append({"year": "", "text": t})
    return res

def parse(w, seed):
    rnd = random.Random(seed)
    s = sections(w)
    special = [b["text"] for b in bullets(s.get("_intro", []))]
    special = [re.sub(r"^Dagen er\s+", "", x) for x in special]
    for b in bullets(s.get("Helligdager", [])):
        if "minnedag" not in b["text"].lower(): special.append(b["text"])
    names = ""
    for l in s.get("Navnedag", []):
        l = l.strip()
        if l and not l.lower().startswith("navnedagen"):
            names = clean(l).rstrip("."); break
    world = [b for b in bullets(s.get("Historie", [])) if b["year"]]
    norsk = [b for b in bullets(s.get("Norsk historie", [])) if b["year"]]
    events = []
    if norsk: e = rnd.choice(norsk); e["norsk"] = True; events.append(e)
    if world: events.append(rnd.choice(world))
    if len(events) < 2 and len(world) > 1:
        events.append(rnd.choice([x for x in world if x not in events]))
    born_all = [b for b in bullets(s.get("Fødsler", [])) if b["year"]]
    born_no = [b for b in born_all if "norsk" in b["text"].lower()]
    born = rnd.choice(born_no or born_all) if born_all else None
    if born: born["text"] = re.sub(r"\s*\((d|f)\.\s*\d+\)\s*$", "", born["text"])
    events.sort(key=lambda e: int(e["year"]))
    return {"special": special[:2], "names": names, "events": events, "born": born}

if __name__ == "__main__":
    if len(sys.argv) > 1:
        w = open(sys.argv[1], encoding="utf-8").read(); day = "2026-12-21"
    else:
        now = datetime.datetime.now(ZoneInfo("Europe/Oslo"))
        day = now.strftime("%Y-%m-%d")
        title = "%d._%s" % (now.day, MONTHS[now.month - 1])
        url = "https://no.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "parse", "page": title, "prop": "wikitext", "format": "json", "formatversion": "2"})
        req = urllib.request.Request(url, headers={"User-Agent": "Tavla (github.com/stian-gt22/Tavla)"})
        w = json.load(urllib.request.urlopen(req, timeout=20))["parse"]["wikitext"]
    data = parse(w, day)
    data["date"] = day
    data["source"] = "Wikipedia"
    json.dump(data, open("today.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(json.dumps(data, ensure_ascii=False, indent=1))
