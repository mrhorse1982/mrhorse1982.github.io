#!/usr/bin/env python3
"""Build watched/data.json for the Wrestling Watched page.

Sources
- WWE Raw, SmackDown and premium live events: the MIT-licensed
  warner-wvez/wrestling-dashboard dataset (https://github.com/warner-wvez/wrestling-dashboard).
  Pass the path to a local clone as the first argument.
- Anything else (AEW Dynamite / Collision / Rampage, newer WWE shows): extra.json in this
  folder, a list of events in the same compact format as data.json (see EXTRA FORMAT below).

- people.json: wrestlers who have died (dagger, dates and the In Memoriam tab).
- rumbles_history.txt: the Royal Rumbles before 2023, for the Royal Rumbles tab and wrestler pages. Never counted as matches watched.
- aew/: every Dynamite, Collision and Rampage, a file per show per year.
- rumbles.txt: every Royal Rumble entrant, with times and eliminations (the source only has the last two).
- finishes.txt: how a match was won (pinfall, submission...), for results that don't say.
- titles.json: hand-kept title history (see its _readme) used for the title pages.

Usage: python3 build_watched.py [/path/to/wrestling-dashboard]
Without a path, the WWE shows already in data.json are reused, which is all that is needed
after adding files to results/. Any "CHECK" lines printed mean a champion walked into a match
who isn't the champion in the title history: a change was missed, or a result is wrong.
"""
import json, re, sys, glob, os, collections, unicodedata
from import_results import parse_aew, parse_match

HERE = os.path.dirname(os.path.abspath(__file__))
START = "2023-01-01"
NXT_PLE = re.compile(r"^(NXT\b|Vengeance Day|Stand & Deliver|Battleground|Heatwave|No Mercy|Halloween Havoc|Deadline|The Great American Bash)")
MAIN_ROSTER_ALWAYS = {"Evolution"}
ALIASES = {"Rollins": "Seth Rollins", "#DIY Tommaso Ciampa": "Tommaso Ciampa", "Veer": "Veer Mahaan", "Brutus": "Brutus Creed",
           "Bravo": "Bravo Americano", "Alan": "Akam"}
# One page per person: name used on the night -> the wrestler's page. The match keeps the name used.
RENAMES = {
    "Butch": "Pete Dunne", "Rayo Americano": "Pete Dunne", "Bravo Americano": "Tyler Bate",
    "Bruto Americano": "Brutus Creed", "Julio Americano": "Julius Creed", '"Original" El Grande Americano': "Chad Gable",
    "Nattie": "Natalya", "Mia Yim": "Michin", "Ron Killings": "R-Truth", "Humberto": "Berto",
    "Riddick Moss": "Madcap Moss", "Zack Ryder": "Matt Cardona",
    # seen in both companies under different names
    "Cody": "Cody Rhodes", "Kofi": "Kofi Kingston", "Austin Creed": "Xavier Woods", "Miro": "Rusev", "Malakai Black": "Aleister Black",
    "Mariah May": "Blake Monroe", "Ricky Starks": "Ricky Saints", "Edge": "Adam Copeland", "Cope": "Adam Copeland",
    "Will Hobbs": "Royce Keys", "Powerhouse Hobbs": "Royce Keys", "Big Bill": "Big Cass", "W. Morrissey": "Big Cass", "Big Bill Morrissey": "Big Cass",
    "Penta El Zero Miedo": "Penta", "Pentagón Jr.": "Penta", "Penta Oscuro": "Penta", "Rey Fénix": "Rey Fenix", "Andrade El Idolo": "Andrade",
    "Doc Gallows": "Luke Gallows", "Erick Redbeard": "Erick Rowan", "Lacey Lane": "Kayden Carter", "Nixon Newell": "Tegan Nox",
    "ma.çé": "Mason Madden", "mån.sôör": "Mansoor",
    # AEW only
    "Killswitch": "Luchasaurus", "Jungle Boy": "Jack Perry", "Tay Conti": "Tay Melo", "Anna Jay A.S.": "Anna Jay", "Trent": "Trent Beretta",
    "Matt Lee": "Matt Menard", "Jeff Parker": "Angelo Parker", "Allie": "The Bunny", "Johnny Elite": "Johnny TV", "Santana": "Mike Santana",
    "Billy": "Billy Gunn", "Daddy Ass": "Billy Gunn", "MT Nakazawa": "Michael Nakazawa", "Bulk Bronson": "Bear Bronson", "Stokely": "Stokely Hathaway",
    "Pineapple Pete": "Suge D", "Paul Wight": "Big Show", "Black Taurus": "The Beast Mortos",
}
AMERICANO = "El Grande Americano"
AMERICANO_SWAP = "2025-06-30"  # Chad Gable was injured and Ludwig Kaiser took over the mask on this Raw
# names on the Live Events page that differ from the person's page here
LIVE_NAMES = {"Nick Nemeth": "Dolph Ziggler", "John Morrison": "Johnny TV", "Johnny Nitro": "Johnny TV", "Jack Swagger": "Jake Hager", "Rhino": "Rhyno",
              "Christian": "Christian Cage", "JBL": "John Layfield", "D-Lo Brown": "D'Lo Brown", "Brian Christopher": "Grand Master Sexay",
              "Brian Kendrick": "The Brian Kendrick", "Gregory Helms": "The Hurricane", "Maria": "Maria Kanellis"}
# Source teams that are split or joined wrongly: (date, first winner) -> teams, winners first
TEAM_FIXES = {
    ("2023-01-16", "Bobby Lashley"): (1, [["Bobby Lashley"], ["Seth Rollins"], ["Finn Bálor"], ["Baron Corbin"], ["The Miz"], ["Dolph Ziggler"]]),
    ("2023-03-10", "Drew McIntyre"): (2, [["Drew McIntyre"], ["Sheamus"], ["Karrion Kross"], ["LA Knight"], ["Xavier Woods"]]),
    # 20 women: https://nodq.com/?p=77875
    ("2025-07-13", "Stephanie Vaquer"): (1, [[n] for n in ("Stephanie Vaquer", "Lash Legend", "Nia Jax", "Nikki Bella", "Piper Niven", "Chelsea Green",
        "Alba Fyre", "Giulia", "Tatum Paxley", "Izzi Dame", "Ivy Nile", "Natalya", "Maxxine Dupri", "Kelani Jordan", "Jaida Parker", "Lola Vice",
        "Zelina Vega", "Candice LeRae", "B-Fab", "Michin")]),
    ("2025-08-03", "Dexter Lumis"): (1, [["Dexter Lumis", "Joe Gacy"], ["Andrade", "Rey Fenix"], ["Johnny Gargano", "Tommaso Ciampa"], ["Axiom", "Nathan Frazer"], ["Alex Shelley", "Chris Sabin"], ["Angelo Dawkins", "Montez Ford"]]),
    ("2025-11-29", "Bron Breakker"): (1, [["Bron Breakker", "Bronson Reed", "Logan Paul", "Drew McIntyre", "Brock Lesnar"], ["CM Punk", "Cody Rhodes", "Jey Uso", "Jimmy Uso", "Roman Reigns"]]),
    ("2026-01-26", "Otis"): (1, [["Otis", "Akira Tozawa"], ["Kofi Kingston", "Xavier Woods"], ["Brutus Creed", "Julius Creed"], ["Bravo Americano", "Rayo Americano"]]),
    ("2026-04-19", "Penta"): (1, [["Penta"], ["Je'Von Evans"], ["Dragon Lee"], ["JD McDonagh"], ["Rusev"], ["Rey Mysterio"]]),
    ("2026-05-08", "Jacy Jayne"): (1, [["Jacy Jayne", "Fallon Henley", "Lainey Reid"], ["Rhea Ripley", "Alexa Bliss", "Charlotte Flair"]]),
}

# Results the WWE source has wrong or left out, each checked against two results sites.
# (date, show): [(start of the wrong match's text or None to add one, position, corrected match or None to drop it)]
CORRECTIONS = {
    ("2023-05-29", "Raw"): [("Finn Bálor defeats Shinsuke Nakamura", 0, None)],  # happened a week earlier
    ("2023-11-13", "Raw"): [(None, 5, "M | The Miz | Ivar | PIN")],
    ("2024-08-12", "Raw"): [(None, 1, "M | Odyssey Jones | Vincent Winey | PIN")],
    ("2024-09-02", "Raw"): [("The Wyatt Sicks", 0, "M | Brutus Creed & Julius Creed & Ivy Nile | Otis & Akira Tozawa & Maxxine Dupri | SUB")],
    ("2024-09-09", "Raw"): [("American Made", 0, "M | Erick Rowan & Dexter Lumis & Joe Gacy & Nikki Cross | Chad Gable & Brutus Creed & Julius Creed & Ivy Nile | PIN | Street Fight"),
                            ("Finn Bálor defeats Rey Mysterio via DQ", 4, "M | Rey Mysterio | Finn Bálor | DQ")],
    ("2025-04-04", "SmackDown"): [(None, 1, "M | LA Knight | Tama Tonga | PIN")],
}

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

def secs(t):
    return sum(int(x) * 60 ** i for i, x in enumerate(reversed(t.split(":"))))

def read_rumbles(name):
    out = []
    for line in open(os.path.join(HERE, name), encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"): continue
        if line.startswith("=="):
            date, who, *where = [x.strip() for x in line[2:].split("|")]
            out.append({"date": date, "who": who, "rows": []} | ({"venue": where[0], "city": where[1]} if where else {})); continue
        no, n, order, by, time, elims, *person = line.split("|")
        out[-1]["rows"].append({"no": int(no), "n": n, "out": int(order) if order.isdigit() else order,
                                "by": by.split(";") if by else [], "t": secs(time) if time else 0, "el": int(elims)} | ({"person": person[0]} if person else {}))
    return out

def past_rumbles():
    """The Royal Rumbles from before 2023. They stay out of the events, so no match record or title counts them. The page lists them on each entrant's page.
    Each keeps the names used that night, with "id" pointing at the one name that person's totals go under (the last column in the file)."""
    out = read_rumbles("rumbles_history.txt")
    for r in out:
        r["id"] = {x["n"]: x.pop("person") for x in r["rows"] if x.get("person")}
    return out

def add_rumbles(events):
    """Put all the entrants from rumbles.txt into their Royal Rumble matches; returns the entrant tables."""
    out = read_rumbles("rumbles.txt")
    for i, r in enumerate(out):
        winner = next(x["n"] for x in r["rows"] if x["out"] == "W")
        ev, m = next((e, m) for e in events if e["date"] == r["date"] for m in e["matches"]
                     if m["type"].lower() == "royal rumble match" and m["teams"][0]["n"] == [winner])
        r["ev"], m["rr"] = ev["id"], i
        m.pop("as", None)
        order = sorted((x for x in r["rows"] if x["out"] != "X"), key=lambda x: -99 if x["out"] == "W" else -x["out"])
        m["teams"] = [{"n": [x["n"]], "w": x["out"] == "W", "c": False, "tn": ""} for x in order]
    return out

def join_names(events):
    """Swap each name used on the night for the person's page name, noting the name used in m["as"]."""
    for e in events:
        for m in e["matches"]:
            was = m.pop("as", {})
            slots = [(t, i) for t in m["teams"] for i in range(len(t["n"]))]
            names = [was.get(t["n"][i], t["n"][i]) for t, i in slots]
            if not any(n.startswith('"Original"') for n in names):
                # the source's text says which Americano is the "Original" one; names come in the same order
                seen = iter(re.findall(r'("Original" )?El Grande Americano', m["desc"]))
                names = [next(seen, "") + n if n == AMERICANO else n for n in names]
            used = {}
            for (t, i), n in zip(slots, names):
                who = ("Chad Gable" if e["date"] < AMERICANO_SWAP else "Ludwig Kaiser") if n == AMERICANO else RENAMES.get(n, n)
                t["n"][i] = who
                if who != n: used[who] = n
            if used: m["as"] = used

def fix_teams(events):
    """Join tag partners the source lists as separate entrants, and apply TEAM_FIXES."""
    for e in events:
        for m in e["matches"]:
            ts = m["teams"]
            if not ts: continue
            kind = m["type"].lower()
            fix = TEAM_FIXES.get((e["date"], ts[0]["n"][0]))
            if fix and {p for t in ts for p in t["n"]} <= {p for t in fix[1] for p in t}:
                champs = {p for t in ts if t["c"] for p in t["n"]}
                m["teams"] = [{"n": n, "w": i < fix[0], "c": bool(set(n) & champs), "tn": ""} for i, n in enumerate(fix[1])]
            elif "wargames" in kind and len(ts) > 2:
                m["teams"] = [{"n": [p for t in ts if t["w"] == w for p in t["n"]], "w": w, "c": False, "tn": ""} for w in (True, False)]
            elif "tag team match" in kind and any(len(t["n"]) == 1 for t in ts) and any(len(t["n"]) == 2 for t in ts):
                out = []; half = None
                for t in ts:
                    if len(t["n"]) > 1: out.append(t)
                    elif half is None: half = t
                    else:
                        out.append({"n": half["n"] + t["n"], "w": half["w"], "c": half["c"] or t["c"], "tn": ""}); half = None
                m["teams"] = out + ([half] if half else [])

def finish(m):
    """How the match ended, only where the source says so; "" when it doesn't."""
    d, w = m["desc"], (m.get("fin_src") or "")
    if m["nc"]:
        return "Double count-out" if re.search(r"double count", d, re.I) else "Draw" if re.search(r"\bdraw\b", d, re.I) else "No contest"
    if w: return w
    for pat, label in ((r"technical submission", "Technical submission"), (r"\bby submission", "Submission"), (r"\bby pinfall", "Pinfall"),
                       (r"count-?\s?out", "Count-out"), (r"disqualification|(?<!No )\bDQ\b", "DQ"),
                       (r"(referee'?s?|match) (stoppage|decision)", "Referee's stoppage"), (r"escaping the cage", "Escaped the cage"),
                       (r"by retrieving", "Took down the belts"), (r"touching the four corners", "Touched all four corners")):
        if re.search(pat, d, re.I): return label
    last = re.search(r"by last eliminating (.+)$", d)
    return f"Last eliminated {base_name(last.group(1))}" if last else ""

def correct(events):
    for e in events:
        for old, at, line in CORRECTIONS.get((e["date"], e["show"]), []):
            ms, new = e["matches"], parse_match(line, "CORRECTIONS") if line else None
            # also drops the copy a previous build put in data.json
            ms[:] = [m for m in ms if not (old and m["desc"].startswith(old)) and not (new and m["desc"] == new["desc"])]
            if new: ms.insert(at, new)

def add_finishes(events):
    """Fill in how matches were won from finishes.txt, where the result itself doesn't say."""
    rows = {}
    for line in open(os.path.join(HERE, "finishes.txt"), encoding="utf-8"):
        if line.strip() and not line.startswith("#"):
            date, show, names, how = [x.strip() for x in line.split(" | ")]
            rows[(date, show, *names.split(" > "))] = how
    for e in events:
        for m in e["matches"]:
            if len(m["teams"]) < 2: continue
            if m["nc"]:
                for a, b in (m["teams"][:2], m["teams"][1::-1]):
                    if (e["date"], e["show"], a["n"][0], b["n"][0]) in rows: a["w"], m["nc"] = True, False
            win, lose = [t for t in m["teams"] if t["w"]], [t for t in m["teams"] if not t["w"]]
            if not (win and lose): continue
            was = m.get("as", {})  # finishes.txt may use the name used that night
            a, b = win[0]["n"][0], lose[0]["n"][0]
            key = next((k for k in ((e["date"], e["show"], x, y) for x in (was.get(a, a), a) for y in (was.get(b, b), b)) if k in rows), None)
            if key and (not finish(m) or m.get("fin_src") == rows[key]): m["fin_src"] = rows.pop(key)
    for r in rows: print("CHECK finishes.txt: no match found for", *r)

def belts_for(title, titles):
    """Championship ids a match was for. Qualifiers, contender and tournament matches return []."""
    t = title.replace("’", "'").replace("Womens", "Women's")
    t = re.sub(r'^("[^"]*"\s*)+', "", t).strip()
    t = re.sub(r"^vacant / | / .*$| vs\. .*$| Tournament - Final$", "", t)
    ids, best = [], 0
    for d in titles:
        for name in d["match"]:
            if (t == name or (t.startswith(name + " ") and "Tournament" not in t)) and len(name) >= best:
                ids = ids + [d["id"]] if len(name) == best else [d["id"]]
                best = len(name)
    return ids

def build_titles(events):
    """Mark every title match with its outcome and work out each title's reigns."""
    conf = json.load(open(os.path.join(HERE, "titles.json"), encoding="utf-8"))
    defs = conf["titles"]
    for e in events:
        for m in e["matches"]:
            m["belts"], m["out"], m["fin"] = belts_for(m["title"], defs), "", finish(m)
            if m["fin"] in ("DQ", "Count-out"):
                m["dq"] = True
    out = []
    for d in defs:
        reigns = []
        def new(champs, date, **kw):
            if reigns and not reigns[-1].get("to"): reigns[-1]["to"] = date
            reigns.append({"champs": champs, "from": date, "def": 0, "segs": [{"n": champs, "from": date, "def": 0}], **kw})
        if d.get("start"):
            new(d["start"]["champs"], d["start"]["date"], where=d["start"]["where"])
        todo = sorted(d.get("events", []), key=lambda x: x["date"])
        def off_show(x):
            if x["how"] == "partner":
                reigns[-1]["segs"].append({"n": x["champs"], "from": x["date"], "def": 0, "note": x["note"]}); reigns[-1]["champs"] = x["champs"]
            elif x["how"] == "vacated":
                reigns[-1]["to"] = x["date"]
                reigns.append({"champs": [], "from": x["date"], "to": "", "where": x["where"], "note": x.get("note", "")})
            else:
                new(x["champs"], x["date"], where=x["where"], beat=x.get("beat", []), note=x.get("note", ""))
        for i, e in enumerate(events):
            while todo and (todo[0]["date"] < e["date"] or (todo[0]["date"] == e["date"] and (todo[0]["how"] == "partner" or todo[0].get("before")))):
                off_show(todo.pop(0))
            for k, m in enumerate(e["matches"]):
                if d["id"] not in m["belts"]: continue
                cur = reigns[-1]["champs"] if reigns else []
                win = [t for t in m["teams"] if t["w"]]
                split = conf["split"].get(e["date"], {}).get(d["id"]) if len(win) > 1 else None
                if split: win = [t for t in win if set(t["n"]) == set(split)]
                if d.get("trophy"):
                    new(win[0]["n"], e["date"], ev=e["id"], beat=[p for t in m["teams"] if not t["w"] for p in t["n"]])
                    m["out"] = "new"; continue
                # the champion's side: whoever holds the title now, else whoever the result marks as champion
                side = next((t for t in m["teams"] if cur and set(t["n"]) & set(cur)), None)
                marked = [t for t in m["teams"] if t["c"]]
                if not side and marked:
                    side = marked[0]
                    if d.get("guest"): new(side["n"], e["date"], ev=e["id"], seenAs=True)
                    else: print("CHECK", e["date"], e["show"], d["name"], "champion in match:", side["n"], "title history says:", cur or "vacant")
                elif cur and not side and not m["title"].startswith("Interim"):
                    print("CHECK", e["date"], e["show"], d["name"], "no champion in match; title history says:", cur)
                for t in m["teams"]: t["c"] = t is side or (len(m["belts"]) > 1 and t["c"])
                if m["nc"]: m["out"] = "nc"
                elif win and win[0] is side: m["out"] = "ret"
                elif m.get("dq"): m["out"] = "retdq"
                else:
                    beat = side["n"] if side else [p for t in m["teams"] if not t["w"] for p in t["n"]] if len(m["teams"]) == 2 else []
                    new(win[0]["n"], e["date"], ev=e["id"], beat=beat, note=d.get("notes", {}).get(e["date"], ""))
                    m["out"] = "new"; continue
                if reigns and reigns[-1]["champs"]:
                    reigns[-1]["def"] += 1; reigns[-1]["segs"][-1]["def"] += 1
        while todo: off_show(todo.pop(0))
        # a vacancy ends when the next reign starts
        for a, b in zip(reigns, reigns[1:]):
            if not a.get("to"): a["to"] = b["from"]
        out.append({k: d[k] for k in ("id", "co", "name", "about", "tag", "trophy", "guest") if k in d} | {"reigns": reigns})
    return out

def main():
    path = os.path.join(HERE, "data.json")
    if len(sys.argv) > 1:
        events = load_wwe(sys.argv[1])
    else:
        events = [e for e in json.load(open(path, encoding="utf-8"))["events"] if e["id"].startswith("wwe")]
        for e in events:
            for m in e["matches"]: m.pop("fin_src", None)  # put back from finishes.txt and CORRECTIONS
    folder = os.path.join(HERE, "aew")
    events += [e for f in sorted(os.listdir(folder)) if f.endswith(".txt") for e in parse_aew(os.path.join(folder, f))]
    extra_path = os.path.join(HERE, "extra.json")
    if os.path.exists(extra_path):
        extra = json.load(open(extra_path, encoding="utf-8"))
        have = {(e["date"], e["show"]) for e in events}
        events += [e for e in extra if (e["date"], e["show"]) not in have]
    for e in events:
        for m in e["matches"]:
            for t in m["teams"]: t["n"] = [ALIASES.get(p, p) for p in t["n"]]
    correct(events)
    rumbles = add_rumbles(events)
    unify_names(events)
    join_names(events)
    fix_teams(events)
    events.sort(key=lambda e: (e["date"], ["WWE PLE", "Raw", "SmackDown", "Dynamite", "Collision", "Rampage"].index(e["show"]) if e["show"] in ["WWE PLE","Raw","SmackDown","Dynamite","Collision","Rampage"] else 9))
    add_finishes(events)
    titles = build_titles(events)
    for i, r in enumerate(rumbles):  # point the entrant tables at each person's page
        used = next(m for e in events if e["id"] == r["ev"] for m in e["matches"] if m.get("rr") == i).get("as", {})
        who = {v: k for k, v in used.items()}
        for x in r["rows"]:
            x["n"], x["by"] = who.get(x["n"], x["n"]), [who.get(b, b) for b in x["by"]]
    live, met = set(), set()
    lp = os.path.join(HERE, "..", "wrestling", "index.html")
    if os.path.exists(lp):
        txt = open(lp, encoding="utf-8").read()
        for arr in re.findall(r"\b[wl]:\[([^\]]*)\]", txt): live.update(re.findall(r'"([^"]+)"', arr))
        i, j = txt.find("const MEETS"), txt.find("const HOF")
        if i >= 0 and j > i: met.update(re.findall(r'\{n:"([^"]+)"', txt[i:j]))
    people = json.load(open(os.path.join(HERE, "people.json"), encoding="utf-8"))
    json.dump({"built": __import__("datetime").date.today().isoformat(), "events": events, "titles": titles, "rumbles": rumbles, "past": past_rumbles(), "died": people["died"], "seenLive": people["seen_live"], "live": sorted({LIVE_NAMES.get(n) or RENAMES.get(n, n) for n in live}), "met": sorted({LIVE_NAMES.get(n, n) for n in met})},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    c = collections.Counter(e["show"] for e in events)
    print(len(events), "events,", sum(len(e["matches"]) for e in events), "matches", dict(c))

if __name__ == "__main__":
    main()
