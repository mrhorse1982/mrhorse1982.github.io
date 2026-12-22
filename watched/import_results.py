"""Turn simple per-show result files into watched/extra.json entries.

Usage: python3 import_results.py <folder-of-txt-files>

One file per show, named <show>-<YYYY-MM-DD>.txt where show is raw, smackdown, ple,
dynamite, collision or rampage. Contents:

    TITLE: SummerSlam                 (PLEs only; weekly shows are numbered automatically)
    VENUE: Arena, City, State         (or "unknown")
    M | winners | losers | result | match type | title | status [| mm:ss]

- winners/losers: teammates joined by " & ", separate opponents with " ; ".
  Winners "-" means no winner (use with result NC).
- result: how it was won. PIN (pinfall), SUB (submission), KO (knockout), REF (referee's
  stoppage), DQ, CO (count-out), ESC (escaped the cage), BELT (took down the belt or
  briefcase), ELIM (last one left), NC (no contest) or draw. Use def only when the
  source doesn't say how it was won.
- title: championship name, or "-".
- status: CHANGE (loser was champion), RETAIN (winner was champion),
  DQRETAIN (champion lost by DQ or count-out, keeps title), NEWCJ (new title, no prior champ), or "-".
Existing entries in extra.json with the same date and show are replaced.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHOW = {"raw": "Raw", "smackdown": "SmackDown", "ple": "WWE PLE",
        "dynamite": "Dynamite", "collision": "Collision", "rampage": "Rampage"}
FINISH = {"PIN": "Pinfall", "SUB": "Submission", "KO": "Knockout", "REF": "Referee's stoppage", "DQ": "DQ", "CO": "Count-out",
          "ESC": "Escaped the cage", "BELT": "Took it down from above the ring", "ELIM": "Last one left"}


def sides(s):
    s = s.strip()
    if s in ("", "-"):
        return []
    return [[n.strip() for n in side.split(" & ") if n.strip()] for side in s.split(" ; ")]


def parse_match(line, where):
    """One "M | ..." line as a match."""
    f = [x.strip() for x in line.split("|")[1:]]
    f += ["-"] * (7 - len(f))
    win, lose = sides(f[0]), sides(f[1])
    res, mtype, title, status = f[2].upper().rstrip("."), f[3], f[4], f[5].upper()
    dur = None
    if len(f) > 6 and re.match(r"^\d+:\d\d$", f[6] or ""):
        mm, ss = f[6].split(":"); dur = int(mm) * 60 + int(ss)
    nc = res in ("NC", "DRAW")
    teams = [{"n": t, "w": not nc, "c": False, "tn": ""} for t in win] + \
            [{"n": t, "w": False, "c": False, "tn": ""} for t in lose]
    title = "" if title == "-" else title
    if title and teams:
        if status == "RETAIN" and win:
            teams[0]["c"] = True
        elif status in ("CHANGE", "DQRETAIN") and lose:
            teams[len(win)]["c"] = True
    names = lambda ts: ", ".join(" & ".join(t["n"]) for t in ts)
    if nc:
        desc = f"{names(teams).replace(', ', ' vs. ')} ends in a {'draw' if res == 'DRAW' else 'No Contest'}"
    else:
        desc = f"{names(teams[:len(win)])} defeats {names(teams[len(win):])}" + {"DQ": " by disqualification", "CO": " by count-out"}.get(res, "")
    m = {"type": "" if mtype == "-" else mtype, "title": title, "nc": nc, "dur": dur, "desc": desc, "teams": teams}
    if res in ("DQ", "CO"):
        m["dq"] = True
    if res in FINISH:
        m["fin_src"] = FINISH[res]
    elif not nc and res != "DEF":
        print("CHECK", where, "unknown result code:", f[2])
    return m


def parse(path):
    show_key, date = re.match(r"([a-z]+)-(\d{4}-\d{2}-\d{2})\.txt$", os.path.basename(path)).groups()
    ev = {"id": f"x-{show_key}-{date}", "date": date, "show": SHOW[show_key], "title": "",
          "city": "", "venue": "", "matches": [], "src": "wwe.com / results sites"}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line.startswith("TITLE:"):
            ev["title"] = line[6:].strip()
        elif line.startswith("VENUE:"):
            parts = [p.strip() for p in line[6:].split(",")]
            if parts and parts[0].lower() != "unknown":
                ev["venue"] = parts[0]
            ev["city"] = ", ".join(p for p in parts[1:] if p.lower() != "unknown")
        elif line.startswith("M |"):
            ev["matches"].append(parse_match(line, os.path.basename(path)))
    return ev


def parse_aew(path):
    """A year of one AEW show from watched/aew/, laid out as "== date | show title" and then its M lines."""
    key, out = re.match(r"([a-z]+)-\d{4}\.txt$", os.path.basename(path)).group(1), []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line.startswith("=="):
            date, title = [x.strip() for x in line[2:].split("|", 1)]
            out.append({"id": f"aew-{key}-{date}", "date": date, "show": SHOW[key], "title": title, "city": "", "venue": "", "matches": []})
        elif line.startswith("M |"):
            out[-1]["matches"].append(parse_match(line, f"{key} {out[-1]['date']}"))
    return out


def main():
    folder = sys.argv[1]
    new = [parse(os.path.join(folder, f)) for f in sorted(os.listdir(folder)) if f.endswith(".txt")]
    path = os.path.join(HERE, "extra.json")
    extra = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    keys = {(e["date"], e["show"]) for e in new}
    extra = [e for e in extra if (e["date"], e["show"]) not in keys] + new
    # number weekly shows on from the last numbered episode in data.json
    data = json.load(open(os.path.join(HERE, "data.json"), encoding="utf-8"))["events"] if os.path.exists(os.path.join(HERE, "data.json")) else []
    for show in ("Raw", "SmackDown", "Dynamite", "Collision", "Rampage"):
        base = [e for e in data if e["show"] == show and re.search(r"#(\d+)", e["title"]) and not e["id"].startswith("x-")]
        last = base[-1] if base else None
        n = int(re.search(r"#(\d+)", last["title"]).group(1)) if last else 0
        for e in sorted((e for e in extra if e["show"] == show), key=lambda e: e["date"]):
            if last and e["date"] <= last["date"]:
                continue
            n += 1
            e["title"] = f"{show} #{n}"
    extra.sort(key=lambda e: e["date"])
    json.dump(extra, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(new)} shows imported; extra.json now has {len(extra)} shows")


if __name__ == "__main__":
    main()
