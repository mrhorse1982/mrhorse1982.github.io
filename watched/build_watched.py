#!/usr/bin/env python3
"""Build watched/data.json for the Wrestling Watched page.

Sources
- WWE Raw, SmackDown and premium live events: the MIT-licensed
  warner-wvez/wrestling-dashboard dataset (https://github.com/warner-wvez/wrestling-dashboard).
  Pass the path to a local clone as the first argument.
- Anything else (AEW Dynamite / Collision / Rampage, newer WWE shows): extra.json in this
  folder, a list of events in the same compact format as data.json (see EXTRA FORMAT below).

Usage: python3 build_watched.py /path/to/wrestling-dashboard
"""
import json, re, sys, glob, os, collections, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
START = "2023-01-01"
NXT_PLE = re.compile(r"^(NXT\b|Vengeance Day|Stand & Deliver|Battleground|Heatwave|No Mercy|Halloween Havoc|Deadline|The Great American Bash)")
MAIN_ROSTER_ALWAYS = {"Evolution"}
ALIASES = {"Rollins": "Seth Rollins", "#DIY Tommaso Ciampa": "Tommaso Ciampa", "Veer": "Veer Mahaan"}

def clean(txt):
    if not txt: return ""
    txt = re.sub(r"\[\[([^\]|]*)\|([^\]]*)\]\]", r"\2", txt)
    txt = re.sub(r"\[\[([^\]]*)\]\]", r"\1", txt)
    return re.sub(r"\s+", " ", txt).strip()

def base_name(n):
    n = clean(n)
    n = re.sub(r'^"[^"]+"\s+', "", n)          # "The Demon" Finn Bálor -> Finn Bálor
    n = re.sub(r'\s+"[^"]+"\s+', " ", n)       # Seth "Freakin" Rollins -> Seth Rollins
    n = re.sub(r"\s*\((wrestler|professional wrestler)\)$", "", n).strip()
    return ALIASES.get(n, n)

def load_wwe(src):
    html = open(os.path.join(src, "index.html"), encoding="utf-8").read()
    dec = json.JSONDecoder(); events = {}
    for m in re.finditer(r'\{"id":\d+,"air_date":', html):
        try:
            o, _ = dec.raw_decode(html, m.start()); events[o["id"]] = o
        except Exception:
            pass
    matches = {}
    for f in glob.glob(os.path.join(src, "shards", "matches-*.json")):
        matches.update(json.load(open(f, encoding="utf-8")))
    out = []
    for e in events.values():
        d = e.get("air_date") or ""
        if d < START or e["show_type"] not in ("Raw", "SmackDown", "PPV"): continue
        if e["show_type"] == "PPV":
            nm = e.get("ppv_name") or e.get("title") or ""
            if NXT_PLE.match(nm) and nm not in MAIN_ROSTER_ALWAYS: continue
            show, title = "WWE PLE", nm
        else:
            show = "Raw" if e["show_type"] == "Raw" else "SmackDown"
            title = f"{show} #{e['episode_number']}" if e.get("episode_number") else show
        ms = []
        for m in sorted(matches.get(str(e["id"]), []), key=lambda x: x.get("match_order") or 0):
            teams = []
            for t in m.get("teams") or []:
                ppl = [base_name(p) for p in (t.get("participants") or []) if p]
                if not ppl: continue
                teams.append({"n": ppl, "w": bool(t.get("was_winner")), "c": bool(t.get("was_champion_entering")),
                              "tn": clean(t.get("team_name")) if len(ppl) > 1 else ""})
            ms.append({"type": clean(m.get("match_type")), "title": clean(m.get("title_at_stake")),
                       "nc": m.get("result_method") != "defeated", "dur": m.get("duration_seconds"),
                       "desc": clean(m.get("raw_description")), "teams": teams})
        out.append({"id": f"wwe{e['id']}", "date": d, "show": show, "title": title,
                    "city": clean(e.get("city")), "venue": clean(e.get("venue")), "matches": ms, "src": "wrestling-dashboard"})
    return out

def unify_names(events):
    """Merge spelling/case variants (IYO SKY / Iyo Sky) onto the most common form."""
    cnt = collections.Counter(p for e in events for m in e["matches"] for t in m["teams"] for p in t["n"])
    key = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace(".", "").replace(" ", "")
    best = {}
    for n, c in cnt.most_common():
        best.setdefault(key(n), n)
    for e in events:
        for m in e["matches"]:
            for t in m["teams"]:
                t["n"] = [best[key(p)] for p in t["n"]]

def main():
    events = load_wwe(sys.argv[1]) if len(sys.argv) > 1 else []
    extra_path = os.path.join(HERE, "extra.json")
    if os.path.exists(extra_path):
        extra = json.load(open(extra_path, encoding="utf-8"))
        have = {(e["date"], e["show"]) for e in events}
        events += [e for e in extra if (e["date"], e["show"]) not in have]
    if not events and os.path.exists(os.path.join(HERE, "data.json")):
        sys.exit("No source given; data.json left unchanged.")
    unify_names(events)
    events.sort(key=lambda e: (e["date"], ["WWE PLE", "Raw", "SmackDown", "Dynamite", "Collision", "Rampage"].index(e["show"]) if e["show"] in ["WWE PLE","Raw","SmackDown","Dynamite","Collision","Rampage"] else 9))
    live, met = set(), set()
    lp = os.path.join(HERE, "..", "wrestling", "index.html")
    if os.path.exists(lp):
        txt = open(lp, encoding="utf-8").read()
        for arr in re.findall(r"\b[wl]:\[([^\]]*)\]", txt): live.update(re.findall(r'"([^"]+)"', arr))
        i, j = txt.find("const MEETS"), txt.find("const HOF")
        if i >= 0 and j > i: met.update(re.findall(r'\{n:"([^"]+)"', txt[i:j]))
    json.dump({"built": __import__("datetime").date.today().isoformat(), "events": events, "live": sorted(live), "met": sorted(met)},
              open(os.path.join(HERE, "data.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    c = collections.Counter(e["show"] for e in events)
    print(len(events), "events,", sum(len(e["matches"]) for e in events), "matches", dict(c))

if __name__ == "__main__":
    main()
