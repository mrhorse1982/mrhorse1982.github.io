#!/usr/bin/env python3
"""Build watched/data.json for the Wrestling Watched section, and the page for each wrestler, title, event, Royal Rumble and show.

Sources
- WWE Raw, SmackDown and premium live events: the MIT-licensed
  warner-wvez/wrestling-dashboard dataset (https://github.com/warner-wvez/wrestling-dashboard).
  Pass the path to a local clone as the first argument.
- Anything else (AEW Dynamite / Collision / Rampage, newer WWE shows): extra.json in this
  folder, a list of events in the same compact format as data.json (see EXTRA FORMAT below).

- people.json: wrestlers who have died (dagger, dates and the In Memoriam tab).
- rumbles_history.txt: the Royal Rumbles from before the watched shows start, for the Royal Rumbles tab and wrestler pages. Never counted as matches watched.
- aew/: every Dynamite, Collision and Rampage, a file per show per year.
- rumbles.txt: every Royal Rumble entrant, with times and eliminations (the source only has the last two).
- finishes.txt: how a match was won (pinfall, submission...), for results that don't say.
- title_247.txt: every WWE 24/7 Championship reign.
- watched.txt: which shows I've watched. A newer show that isn't in there stays off the site, results and all.
- titles.json: hand-kept title history (see its _readme) used for the title pages.

Files the pages share: site.js draws every page from data.json, site.css is the look. index.html is the main page with the tabs.
The folders wrestlers/, titles/, events/, rumbles/ and shows/ are written by this script (PAGE below), so don't edit them by hand,
and commit them along with data.json: a new show or wrestler has no page until its folder is there.

Usage: python3 build_watched.py [/path/to/wrestling-dashboard]
Without a path, the WWE shows already in data.json are reused, which is all that is needed
after adding files to results/. Any "CHECK" lines printed mean a champion walked into a match
who isn't the champion in the title history: a change was missed, or a result is wrong.
"""
import json, re, sys, glob, os, collections, datetime, html, shutil, unicodedata
from import_results import SHOW, parse_aew, parse_match

HERE = os.path.dirname(os.path.abspath(__file__))
START = "2019-10-02"  # the first AEW Dynamite
NXT_PLE = re.compile(r"^(NXT\b|Vengeance Day|Stand & Deliver|Battleground|Heatwave|No Mercy|Halloween Havoc|Deadline|The Great American Bash|Worlds Collide)")
SPECIALS = {"Starrcade", "Tribute To The Troops"}  # not pay-per-views, left out like Saturday Night's Main Event
MAIN_ROSTER_ALWAYS = {"Evolution"}
ALIASES = {"Rollins": "Seth Rollins", "#DIY Tommaso Ciampa": "Tommaso Ciampa", "Veer": "Veer Mahaan", "Brutus": "Brutus Creed",
           "Bravo": "Bravo Americano", "Alan": "Akam",
           "Rey": "Rey Mysterio", "Shotzi Blackeart": "Shotzi Blackheart", "ma.cé": "ma.çé", "Ali": "Mustafa Ali", "Ciampa": "Tommaso Ciampa", "a local competitor": "Local competitor",
           "2 local competitors": "Two local competitors", "3 local competitors": "Three local competitors", "4 local competitors": "Four local competitors", "3 ninjas": "Three ninjas"}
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
    # WWE names from before 2023
    "Riddle": "Matt Riddle", "Cesaro": "Claudio Castagnoli", "Daniel Bryan": "Bryan Danielson", "King Corbin": "Baron Corbin", "Happy Corbin": "Baron Corbin",
    "Sasha Banks": "Mercedes Moné", "John Morrison": "Johnny TV", "Angel Garza": "Angel", "Humberto Carrillo": "Berto", "Nikki A.S.H.": "Nikki Cross",
    "Doudrop": "Piper Niven", "Ruby Riott": "Ruby Soho", "Murphy": "Buddy Matthews", "Buddy Murphy": "Buddy Matthews", "Peyton Royce": "Cassie Lee",
    "Billie Kay": "Jessie McKay", "T-BAR": "Dijak", "MACE": "Mason Madden", "Shorty G": "Chad Gable", "Shorty Gable": "Chad Gable", "Queen Zelina": "Zelina Vega",
    "Theory": "Austin Theory", "Ezekiel": "Elias", "Dash Wilder": "Cash Wheeler", "Scott Dawson": "Dax Harwood", "The Fiend": "Bray Wyatt",
    "King Woods": "Xavier Woods", "King Nakamura": "Shinsuke Nakamura", "Kalisto": "Samuray Del Sol", "Reginald": "Reggie", "WALTER": "Gunther",
    "Dabba-Kato": "Commander Azeez", "Luke Harper": "Mr. Brodie Lee", "Io Shirai": "IYO SKY", "Shotzi Blackheart": "Shotzi", "El Gran Gordo": "Otis",
    "Isaiah Scott": "Swerve Strickland", "Marcel Barthel": "Ludwig Kaiser", "Fabian Aichner": "Giovanni Vinci", "Reckoning": "Michin", "Slapjack": "Shane Thorne",
    "Sarah Logan": "Valhalla", "Bo Dallas": "Uncle Howdy", "Christian": "Christian Cage", "Steve Austin": "Stone Cold Steve Austin", "Sin Cara": "Hunico",
    "KJ Orso": "Fuego Del Sol", "Leon Ruff": "Leon Ruffin", "Tehuti Miles": "Ashante Adonis", "Cal Bloom": "Von Wagner", "Daniel Vidot": "Xyon Quinn",
    "Chase Parker": "Angelo Parker", "Matt Martel": "Matt Menard", "Ember Moon": "Athena", "Santina Marella": "Santino Marella", "Hurricane Helms": "The Hurricane",
}
AMERICANO = "El Grande Americano"
AMERICANO_SWAP = "2025-06-30"  # Chad Gable was injured and Ludwig Kaiser took over the mask on this Raw
# names on the Live Events page that differ from the person's page here
LIVE_NAMES = {"Nick Nemeth": "Dolph Ziggler", "John Morrison": "Johnny TV", "Johnny Nitro": "Johnny TV", "Jack Swagger": "Jake Hager", "Rhino": "Rhyno",
              "Christian": "Christian Cage", "JBL": "John Layfield", "D-Lo Brown": "D'Lo Brown", "Brian Christopher": "Grand Master Sexay",
              "Brian Kendrick": "The Brian Kendrick", "Gregory Helms": "The Hurricane", "Maria": "Maria Kanellis"}
# Source teams that are split or joined wrongly: (date, first winner) -> teams, winners first
TEAM_FIXES = {
    ("2019-10-31", "Karl Anderson"): (1, [["Karl Anderson", "Luke Gallows"], ["Curt Hawkins", "Matt Cardona"], ["Dolph Ziggler", "Robert Roode"], ["Otis", "Tucker"], ["Uncle Howdy", "Curtis Axel"],
        ["Gran Metalik", "Lince Dorado"], ["Big E", "Kofi Kingston"], ["Cash Wheeler", "Dax Harwood"], ["Erik", "Ivar"]]),
    ("2019-11-24", "Bianca Belair"): (1, [["Rhea Ripley", "Bianca Belair", "Candice LeRae", "IYO SKY", "Toni Storm"], ["Charlotte Flair", "Asuka", "Kairi Sane", "Natalya", "Valhalla"],
        ["Mercedes Moné", "Carmella", "Dana Brooke", "Lacey Evans", "Nikki Cross"]]),
    ("2019-11-24", "Braun Strowman"): (1, [["Roman Reigns", "Braun Strowman", "Baron Corbin", "Mustafa Ali", "Chad Gable"], ["Seth Rollins", "Drew McIntyre", "Kevin Owens", "Randy Orton", "Ricochet"],
        ["Tommaso Ciampa", "Damian Priest", "Keith Lee", "Matt Riddle", "Gunther"]]),
    ("2020-03-08", "The Miz"): (1, [["The Miz", "Johnny TV"], ["Big E", "Kofi Kingston"], ["Jey Uso", "Jimmy Uso"], ["Otis", "Tucker"], ["Gran Metalik", "Lince Dorado"], ["Dolph Ziggler", "Robert Roode"]]),
    ("2020-12-20", "Chad Gable"): (1, [["Big E", "Bryan Danielson", "Chad Gable", "Otis"], ["Baron Corbin", "Sami Zayn", "Claudio Castagnoli", "Shinsuke Nakamura"]]),
    ("2021-04-05", "Shayna Baszler"): (1, [["Shayna Baszler", "Nia Jax"], ["Asuka", "Rhea Ripley"]]),
    ("2021-05-21", "Apollo Crews"): (1, [["Apollo Crews"], ["Big E"], ["Kevin Owens"], ["Sami Zayn"]]),
    ("2021-09-10", "Big E"): (1, [["Big E", "Shinsuke Nakamura", "Rick Boogs", "Rey Mysterio", "Dominik Mysterio"], ["Sami Zayn", "Apollo Crews", "Otis", "Dolph Ziggler", "Robert Roode"]]),
    ("2022-06-20", "Bobby Lashley"): (1, [["Bobby Lashley"], ["Chad Gable", "Otis", "Austin Theory"]]),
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
    ("2020-02-17", "Raw"): [("Murphy & AOP", 3, "M | Kevin Owens & Erik & Ivar | Murphy & Akam & Rezar | DQ")],
    ("2020-03-06", "SmackDown"): [("Naomi & Lacey Evans", 0, "M | Bayley & Sasha Banks | Naomi & Lacey Evans | PIN")],
    ("2020-08-10", "Raw"): [(None, 0, "M | Seth Rollins | Humberto Carrillo | PIN")],
    ("2021-01-25", "Raw"): [("Charlotte Flair vs. Shayna Baszler", 0, "M | Charlotte Flair | Shayna Baszler | DQ"), (None, 1, "M | Charlotte Flair & Mandy Rose & Dana Brooke | Shayna Baszler & Nia Jax & Lacey Evans | CO")],
    ("2021-05-10", "Raw"): [("Bobby Lashley defeats Drew McIntyre via DQ", 9, "M | Drew McIntyre | Bobby Lashley | DQ")],
    ("2021-11-05", "SmackDown"): [(None, 0, "M | Naomi | Shayna Baszler | PIN")],
    ("2021-11-08", "Raw"): [(None, 7, "M | Drake Maverick | Byron Saxton | PIN | - | WWE 24/7 Championship | CHANGE")],
    ("2022-02-21", "Raw"): [("Damian Priest defeats Cedric Alexander", 3, "M | Damian Priest | Shelton Benjamin | PIN")],
    ("2022-08-29", "Raw"): [("Bayley defeats Aliyah", 0, None)],  # happened a week earlier
    ("2023-05-29", "Raw"): [("Finn Bálor defeats Shinsuke Nakamura", 0, None)],  # happened a week earlier
    ("2023-11-13", "Raw"): [(None, 5, "M | The Miz | Ivar | PIN")],
    ("2024-08-12", "Raw"): [(None, 1, "M | Odyssey Jones | Vincent Winey | PIN")],
    ("2024-09-02", "Raw"): [("The Wyatt Sicks", 0, "M | Brutus Creed & Julius Creed & Ivy Nile | Otis & Akira Tozawa & Maxxine Dupri | SUB")],
    ("2024-09-09", "Raw"): [("American Made", 0, "M | Erick Rowan & Dexter Lumis & Joe Gacy & Nikki Cross | Chad Gable & Brutus Creed & Julius Creed & Ivy Nile | PIN | Street Fight"),
                            ("Finn Bálor defeats Rey Mysterio via DQ", 4, "M | Rey Mysterio | Finn Bálor | DQ")],
    ("2025-04-04", "SmackDown"): [(None, 1, "M | LA Knight | Tama Tonga | PIN")],
    ("2026-01-31", "WWE PLE"): [("Motor City Machine Guns", 1, "M | Alex Shelley & Chris Sabin & Shinsuke Nakamura | Kofi Kingston & Xavier Woods & Grayson Waller | def | Six-man tag team match | - | - | 11:15")],
    ("2026-04-18", "WWE PLE"): [("The Usos (Jey Uso and Jimmy Uso) and LA Knight", 0, "M | Jey Uso & Jimmy Uso & LA Knight | Logan Paul & Austin Theory & IShowSpeed | PIN | Six-man tag team match | - | - | 7:10")],
    ("2026-06-05", "SmackDown"): [("Chelsea Green defeats Nia Jax", 0, None)],  # Jax was only at ringside that night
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

# Backstage contests the dataset lists as matches
NOT_MATCHES = re.compile(r"^(Dark\b|(Basketball|Golf|Bowling) Game|Axe Throwing|Decathlon|Arm Wrestling|Ultimate Athlete Obstacle)")
BOTH = {"WWE Championship / WWE Universal Championship": "Undisputed WWE Universal Championship",
        "WWE Raw Tag Team Championship vs. WWE SmackDown Tag Team Championship Unification Match": "Undisputed WWE Tag Team Championship"}

def tidy_labels(kind, title):
    """One wording for match types and titles. The dataset's 2019 shows say "WWE RAW Tag Team Title Match", later ones "WWE Raw Tag Team Championship"."""
    title = BOTH.get(title, re.sub(r"Tean\b", "Team", title))
    if re.search(r"Qualifying", title) and not kind:
        return title, ""
    if re.search(r"\bTitle\b", title) and not title.startswith('"'):
        title = title.replace("RAW", "Raw").replace("WWE NXT", "NXT").replace("Title", "Championship")
        kind = kind.replace("RAW", "Raw").replace("WWE NXT", "NXT")
        if "#1 Contendership" in kind:
            m = re.match(r"(.+?) Title #1 Contendership ?(.*)", kind)
            return f"#1 Contender ({m[1]} Championship) {m[2]}".strip(), ""
        kind = re.sub(r"^.*? Title ", "", kind)
    kind = re.sub(r"^Non Title (RAW vs)", r"\1", kind)
    if kind == "The Rock": kind = "Singles match"  # a bad link in the source: Seth Rollins v Cesaro
    if re.fullmatch(r"(Non Title )?((Singles|(Six|Eight|Ten) Man Tag Team|Six Pack Tag|Tag Team|Mixed Tag Team) )?Match", kind, re.I): kind = ""
    title = re.sub(r": Winners?$", "", title).replace("WWE RAW", "WWE Raw").replace("he gest a", "he gets a").replace("match af Fastlane", "match at Fastlane")
    # results sites put the winner's label on a battle royal
    return re.sub(r": Winners?$", "", kind.replace("Conteder", "Contender").replace("Winner ears", "Winner earns")), title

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
        # filed under the night it was taped. The show that did air on 16 December is in results/
        late = d == "2019-12-16" and e["show_type"] == "Raw"
        if late: d = "2019-12-23"
        if e["show_type"] == "PPV":
            nm = e.get("ppv_name") or e.get("title") or ""
            nm = re.sub(r"^WWE (.*) \d{4}$", r"\1", nm).replace("Hell In A Cell", "Hell in a Cell")
            if nm in SPECIALS: continue
            if NXT_PLE.match(nm) and nm not in MAIN_ROSTER_ALWAYS: continue
            show, title = "WWE PLE", nm
        else:
            show = "Raw" if e["show_type"] == "Raw" else "SmackDown"
            title = f"{show} #{e['episode_number'] + late}" if e.get("episode_number") else show
        ms = []
        for m in sorted(matches.get(str(e["id"]), []), key=lambda x: x.get("match_order") or 0):
            kind, belt = clean(m.get("match_type")), clean(m.get("title_at_stake"))
            if d < "2023":  # the later shows are already worded one way
                if NOT_MATCHES.match(kind): continue
                kind, belt = tidy_labels(kind, belt)
            teams = []
            for t in m.get("teams") or []:
                ppl = [base_name(p) for p in (t.get("participants") or []) if p]
                if not ppl: continue
                teams.append({"n": ppl, "w": bool(t.get("was_winner")), "c": bool(t.get("was_champion_entering")),
                              "tn": clean(t.get("team_name")) if len(ppl) > 1 else ""})
            if "7-Way" in belt and len(teams) == 2:  # the six losers come as one team, champion first
                teams[1:] = [{"n": [p], "w": False, "c": i == 0, "tn": ""} for i, p in enumerate(teams[1]["n"])]
            ms.append({"type": kind, "title": belt,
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
                t["n"] = [p if p in RENAMES else best[key(p)] for p in t["n"]]  # MACE and ma.çé are two names, not two spellings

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
    """The Royal Rumbles from before the watched shows start. They stay out of the events, so no match record or title counts them. The page lists them on each entrant's page.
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
                     if m["type"].lower() == "royal rumble match" and winner in (m["teams"][0]["n"][0], m.get("as", {}).get(m["teams"][0]["n"][0])))
        r["ev"], m["rr"], m["rrwho"] = ev["id"], i, r["who"]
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
            rows.setdefault((date, show, *names.split(" > ")), []).append(how)  # the same two can meet twice in a night
    for e in events:
        # pairs who also had a match with a winner that night, so a row is about that one and not their no contest
        won = {frozenset((t["n"][0], u["n"][0])) for m in e["matches"] if not m["nc"] for t in m["teams"] if t["w"] for u in m["teams"] if not u["w"]}
        for m in e["matches"]:
            if len(m["teams"]) < 2: continue
            if m["nc"] and frozenset((m["teams"][0]["n"][0], m["teams"][1]["n"][0])) not in won:
                for a, b in (m["teams"][:2], m["teams"][1::-1]):
                    if (e["date"], e["show"], a["n"][0], b["n"][0]) in rows: a["w"], m["nc"] = True, False
            win, lose = [t for t in m["teams"] if t["w"]], [t for t in m["teams"] if not t["w"]]
            if not (win and lose): continue
            was = m.get("as", {})  # finishes.txt may use the name used that night
            a, b = win[0]["n"][0], lose[0]["n"][0]
            key = next((k for k in ((e["date"], e["show"], x, y) for x in (was.get(a, a), a) for y in (was.get(b, b), b)) if k in rows), None)
            if key and rows[key] and (not finish(m) or m.get("fin_src") == rows[key][0]): m["fin_src"] = rows[key].pop(0)
    for r in (k for k in rows for _ in rows[k]): print("CHECK finishes.txt: no match found for", *r)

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

def fixed_history(d, events):
    """Reigns for a title that mostly changed hands outside matches, from its own file. Matches on the shows are linked to the reign they began."""
    reigns = []
    for line in open(os.path.join(HERE, d["history"]), encoding="utf-8"):
        if not line.strip() or line.startswith("#"): continue
        date, who, where = [x.strip() for x in line.split(" | ")]
        beat = reigns[-1]["champs"] if reigns else []
        if reigns: reigns[-1]["to"] = date
        reigns.append({"champs": [who], "from": date, "def": 0, "segs": [{"n": [who], "from": date, "def": 0}], "where": where, "beat": beat})
    reigns[-1]["to"] = d["retired"]
    used = set()
    for e in events:
        for m in e["matches"]:
            if d["id"] not in m["belts"]: continue
            win = next((t for t in m["teams"] if t["w"]), None)
            champ = next((t for t in m["teams"] if t["c"]), None)
            if m["nc"]: m["out"] = "nc"
            elif win is champ and win: m["out"] = "ret"
            elif m.get("dq"): m["out"] = "retdq"
            else:
                m["out"] = "new"
                r = next((i for i, r in enumerate(reigns) if i not in used and r["from"] == e["date"] and r["champs"][0] in win["n"]), None)
                if r is None: print("CHECK", e["date"], e["show"], d["name"], "no such reign in", d["history"], win["n"]); continue
                used.add(r); reigns[r]["ev"] = e["id"]
                continue
            held = [r for r in reigns if r["from"] <= e["date"] <= r["to"] and champ and r["champs"][0] in champ["n"]]
            if held: held[-1]["def"] += 1; held[-1]["segs"][-1]["def"] += 1
            else: print("CHECK", e["date"], e["show"], d["name"], "defended by", champ and champ["n"], "who wasn't champion in", d["history"])
    return reigns

def read_watched():
    """watched.txt as (the date everything is watched up to, {(date, show)} watched since)."""
    upto, since = None, set()
    for line in open(os.path.join(HERE, "watched.txt"), encoding="utf-8"):
        line = line.split("#")[0].strip()
        if not line: continue
        date, show = line.split(None, 1) if not line.startswith("all to ") else (line[7:], None)
        datetime.date.fromisoformat(date)  # stop on a mistyped date rather than show a result too soon
        if show is None: upto = date
        elif show in SHOW.values(): since.add((date, show))
        else: sys.exit(f"watched.txt: no show called {show}")
    return upto, since

def hide_unwatched(events, rumbles):
    """Split off the shows not watched yet: (events, rumbles, hidden events). Nothing about a hidden show but its name and date reaches the site."""
    upto, since = read_watched()
    for s in since - {(e["date"], e["show"]) for e in events}: print("CHECK watched.txt: no results yet for", *s)
    hidden = [e for e in events if e["date"] > upto and (e["date"], e["show"]) not in since]
    ids = {e["id"] for e in hidden}
    events = [e for e in events if e["id"] not in ids]
    rumbles = [r for r in rumbles if r["ev"] not in ids]
    at = {(r["ev"], r["who"]): i for i, r in enumerate(rumbles)}
    for e in events:
        for m in e["matches"]:
            if "rr" in m: m["rr"] = at[e["id"], m.pop("rrwho")]
    return events, rumbles, hidden

def build_titles(events, hidden=()):
    """Mark every title match with its outcome and work out each title's reigns.
    Changes away from the matches wait too, from the first unwatched show of that company on: a title can be given up on it."""
    conf = json.load(open(os.path.join(HERE, "titles.json"), encoding="utf-8"))
    defs = conf["titles"]
    for e in events:
        for m in e["matches"]:
            m["belts"], m["out"], m["fin"] = belts_for(m["title"], defs), "", finish(m)
            if m["fin"] in ("DQ", "Count-out"):
                m["dq"] = True
    out = []
    for d in defs:
        if d.get("guest") and d.get("with") not in ("WWE", "AEW"): print("CHECK titles.json:", d["name"], "needs \"with\": WWE or AEW")
        if d.get("history"):
            out.append({k: d[k] for k in ("id", "name", "about", "retired") if k in d} | {"reigns": fixed_history(d, events)})
            continue
        reigns = []
        def new(champs, date, **kw):
            if reigns and not reigns[-1].get("to"): reigns[-1]["to"] = date
            reigns.append({"champs": champs, "from": date, "def": 0, "segs": [{"n": champs, "from": date, "def": 0}], **kw})
        if d.get("start"):
            new(d["start"]["champs"], d["start"]["date"], where=d["start"]["where"])
        aew = "AEW" in (d.get("co"), d.get("with"))
        wait = min((e["date"] for e in hidden if (e["show"] in ("Dynamite", "Collision", "Rampage")) == aew), default="9")
        todo = sorted((x for x in d.get("events", []) if x["date"] < wait), key=lambda x: x["date"])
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
                if e["date"] >= d.get("retired", "9"):
                    m["belts"].remove(d["id"]); continue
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
                elif cur and not side and not m["title"].startswith("Interim") and e["date"] not in d.get("notes", {}):
                    print("CHECK", e["date"], e["show"], d["name"], "no champion in match; title history says:", cur)
                for t in m["teams"]: t["c"] = t is side or (len(m["belts"]) > 1 and t["c"])
                was = m["out"]  # the other title in a match for two
                if m["nc"]: m["out"] = "nc"
                elif win and win[0] is side: m["out"] = was or "ret"
                elif m.get("dq") and e["date"] not in d.get("dqcounts", []): m["out"] = was or "retdq"
                else:
                    beat = side["n"] if side else [p for t in m["teams"] if not t["w"] for p in t["n"]] if len(m["teams"]) == 2 else []
                    new(d.get("crowned", {}).get(e["date"], win[0]["n"]), e["date"], ev=e["id"], beat=beat, note=d.get("notes", {}).get(e["date"], ""))
                    m["out"] = "new"; continue
                if reigns and reigns[-1]["champs"]:
                    reigns[-1]["def"] += 1; reigns[-1]["segs"][-1]["def"] += 1
        while todo: off_show(todo.pop(0))
        if d.get("retired"): reigns[-1]["to"] = d["retired"]
        # a vacancy ends when the next reign starts
        for a, b in zip(reigns, reigns[1:]):
            if not a.get("to"): a["to"] = b["from"]
        out.append({k: d[k] for k in ("id", "co", "name", "about", "tag", "trophy", "guest", "with", "retired") if k in d} | {"reigns": reigns})
    return out

# opponents the source doesn't name, so no page for them
NOBODY = re.compile(r"^((Local|Two local|Three local|Four local) competitors?$|Three ninjas$|an unnamed|nine unnamed|20 Plaintiffs|The Devil's masked)")

def slug(name):
    """The name as it appears in a page's address."""
    s = "".join(c for c in unicodedata.normalize("NFKD", name) if not "\u0300" <= c <= "\u036f").lower()
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’.]", "", s.replace("ø", "o"))).strip("-")

def event_name(title):
    """The event without its year, number or city, so every edition shares a page."""
    n = title.split(":")[0]
    if re.match(r"(WrestleMania )?Backlash", n): return "Backlash"
    if n.startswith("WrestleMania"): return "WrestleMania"
    if n.endswith("Extreme Rules"): return "Extreme Rules"
    if n.startswith("Clash "): return "Clash (Castle, Paris, Italy)"
    return n

def label_nights(events):
    """Tell the nights of a two-night PLE apart, and note which event each PLE is an edition of."""
    same = collections.defaultdict(list)
    for e in events:
        same[e["show"], e["title"]].append(e)
        e.pop("label", None)
        if e["show"] == "WWE PLE": e["group"] = event_name(e["title"])
    day = lambda e: datetime.date.fromisoformat(e["date"]).toordinal()
    for group in same.values():
        for e in group:
            nights = [x for x in group if abs(day(x) - day(e)) < 3]
            if len(nights) > 1: e["label"] = f"{e['title']} — Night {nights.index(e) + 1}"

def addresses(names):
    """{name: address}, with a CHECK line if two names would share a page."""
    out, taken = {}, {}
    for n in sorted(names):
        out[n] = slug(n)
        if out[n] in taken: print("CHECK two names share a page:", n, "and", taken[out[n]])
        taken[out[n]] = n
    return out

# pages listing the titles, next to the pages for each title; site.js (TGROUPS) says which titles go on each
TITLE_GROUPS = {"all-wwe": "WWE Titles", "all-aew": "AEW Titles", "all-visiting": "Visiting Titles"}

PAGE = """<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8"><meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} · Wrestling Watched</title>
{head}
<link rel="stylesheet" href="../../site.css"><link rel="preload" href="../../data.json" as="fetch" crossorigin>
</head>
<body data-page="{kind}" data-id="{id}">
<div class="wrap">
  <a class="back" href="../../">← Wrestling Watched</a>
  {tabs}
  <main id="page"><h1 class="ttl">{name}</h1><div class="loading">Loading…</div></main>

  {footer}
</div>
{home}

<script src="../../site.js"></script>
</body>
</html>
"""

def write_pages(data):
    """One small page per wrestler, title, event, Rumble and show. The tabs, icons, footer and home link are copied from index.html."""
    main_page = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    part = lambda pattern: re.search(pattern, main_page, re.S).group(0)
    head, footer = part(r'<link rel="icon".*?<meta name="theme-color"[^>]*>'), part(r"<footer>.*?</footer>")
    home, tabs = part(r'<div class="home-link".*?</div>'), part(r'<nav class="tabs".*?</nav>').replace('href="#', 'href="../../#')
    pages = {
        "wrestlers": ("wrestler", [(i, n, "wrestlers") for n, i in data["people"].items()]),
        "titles": ("title", [(t["id"], t["name"], "titles") for t in data["titles"]]),
        "events": ("event", [(i, n, "ples") for n, i in data["groups"].items()]),
        "rumbles": ("rumble", [(f"{r['date'][:4]}-{r['who']}", f"{'Men' if r['who'] == 'men' else 'Women'}'s Royal Rumble {r['date'][:4]}", "rumbles") for r in data["past"] + data["rumbles"]]),
        "shows": ("show", [(e["id"], e.get("label", e["title"]), "ples" if e["show"] == "WWE PLE" else "shows") for e in data["events"]]),
    }
    def write(folder, i, kind, name, tab):
        text = PAGE.format(name=html.escape(name, quote=False), kind=kind, id=html.escape(i), head=head, footer=footer, home=home,
                           tabs=tabs.replace(f'data-t="{tab}"', f'data-t="{tab}" class="on"'))
        os.makedirs(os.path.join(HERE, folder, i), exist_ok=True)
        with open(os.path.join(HERE, folder, i, "index.html"), "w", encoding="utf-8") as f: f.write(text)
    for folder, (kind, items) in pages.items():
        top = os.path.join(HERE, folder)
        os.makedirs(top, exist_ok=True)
        for old in set(os.listdir(top)) - {i for i, _, _ in items} - (set(TITLE_GROUPS) if folder == "titles" else set()): shutil.rmtree(os.path.join(top, old))
        for i, name, tab in items:
            write(folder, i, kind, name, tab)
    for i, name in TITLE_GROUPS.items(): write("titles", i, "titles", name, "titles")
    print("pages:", ", ".join(f"{len(items)} {folder}" for folder, (_, items) in pages.items()))

def live_name(n):
    """The page name for someone on the Live Events page."""
    return LIVE_NAMES.get(n) or RENAMES.get(n, n)

def by_person(names):
    """{name on Live Events: [ids]} -> {page name: [ids]}"""
    out = collections.defaultdict(list)
    for n, ids in names.items(): out[live_name(n)] += [i for i in ids if i not in out[live_name(n)]]
    return dict(sorted(out.items()))

def live_events():
    """Who was on each show in ../wrestling/index.html: ({id: name and date}, {wrestler: [show ids]}, {wrestler met: [event ids]})"""
    shows, live, met = {}, collections.defaultdict(list), collections.defaultdict(list)
    path = os.path.join(HERE, "..", "wrestling", "index.html")
    if not os.path.exists(path): return shows, live, met
    txt = open(path, encoding="utf-8").read()
    def entries(start, stop):
        part = txt[txt.index(start):txt.index(stop)]
        return re.split(r"^  \{ (?=id:)", part, flags=re.M)[1:]
    field = lambda e, k: m[1] if (m := re.search(rf'\b{k}:"([^"]*)"', e)) else ""
    for e in entries("const EVENTS", "const MEETS"):
        i = field(e, "id"); promo = field(e, "promo")
        shows[i] = {"name": field(e, "name") if promo.split()[-1] in field(e, "name") else f"{promo}: {field(e, 'name')}", "date": field(e, "date")}
        for arr in re.findall(r"\b[wl]:\[([^\]]*)\]", e):
            for n in re.findall(r'"([^"]+)"', arr):
                if i not in live[n]: live[n].append(i)
    for e in entries("const MEETS", "const HOF"):
        i = field(e, "id")
        shows[i] = {"name": field(e, "name"), "date": field(e, "date")}
        for n in re.findall(r'\{n:"([^"]+)"', e): met[n].append(i)
    return shows, live, met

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
    label_nights(events)
    events, rumbles, hidden = hide_unwatched(events, rumbles)
    titles = build_titles(events, hidden)
    for i, r in enumerate(rumbles):  # point the entrant tables at each person's page
        used = next(m for e in events if e["id"] == r["ev"] for m in e["matches"] if m.get("rr") == i).get("as", {})
        who = {v: k for k, v in used.items()}
        for x in r["rows"]:
            x["n"], x["by"] = who.get(x["n"], x["n"]), [who.get(b, b) for b in x["by"]]
    live_shows, live, met = live_events()
    people = json.load(open(os.path.join(HERE, "people.json"), encoding="utf-8"))
    past = past_rumbles()
    names = {n for e in events for m in e["matches"] for t in m["teams"] for n in t["n"] if not NOBODY.match(n)}
    names |= {r.get("id", {}).get(x["n"], x["n"]) for r in past + rumbles for x in r["rows"]}
    data = {"built": datetime.date.today().isoformat(), "events": events, "titles": titles, "rumbles": rumbles, "past": past,
            "people": addresses(names), "groups": addresses({e["group"] for e in events if "group" in e}), "died": people["died"], "seenLive": people["seen_live"], "liveShows": live_shows,
            "live": by_person(live), "met": by_person(met),
            "unwatched": [{"show": e["show"], "date": e["date"], "title": e.get("label", e["title"])} for e in hidden]}
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    write_pages(data)
    # for the Live Events page: the name used there -> that person's page here and how many matches I've watched
    seen = collections.Counter(n for e in events for m in e["matches"] for n in {n for t in m["teams"] for n in t["n"]})
    links = {n: [data["people"][live_name(n)], seen[live_name(n)]] for n in sorted({*live, *met}) if live_name(n) in data["people"]}
    json.dump(links, open(os.path.join(HERE, "live.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if hidden: print("not watched yet, so left out:", ", ".join(f"{e['show']} {e['date']}" for e in hidden))
    c = collections.Counter(e["show"] for e in events)
    print(len(events), "events,", sum(len(e["matches"]) for e in events), "matches", dict(c))

if __name__ == "__main__":
    main()
