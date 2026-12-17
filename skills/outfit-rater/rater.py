#!/usr/bin/env python3
"""The outfit rater: a score out of 10 for an outfit, and exactly what to change.

  rater.py rubric                 the six parts, what each score means, and the rules
  rater.py example                the shape of a findings file
  rater.py rate findings.json     the score, the changes in the order that gains the most, and the after prompt

Claude looks at the mirror selfie and writes findings.json (one score per part, what to keep, what to
change). This does the maths and the checks: the weighting, the cap when it's wrong for the occasion,
the order of the changes, what each one is worth, and that it rates the clothes, never the body.

Saves to ~/.claude/personal-stylist/ (or $STYLIST_HOME). Python 3, nothing else to install.
"""
import argparse
import json
import math
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
IDS = re.compile(r"^[tbdosgaw]\d+$")

# Rate the clothes, never the body. A piece can be too big or too small; a body can't be wrong.
CLOTHES_OK = ["skinny jeans", "skinny jean", "skinny trousers", "skinny fit", "skinny leg", "skinny belt",
              "skinny tie", "skinny scarf", "slim fit", "slim leg", "slim cut", "slim belt", "slim tie",
              "slim trousers", "slim jeans", "slimmer fit", "slimmer leg", "slimmer cut", "thinner knit",
              "thinner fabric", "thinner belt", "thinner strap", "thinner straps", "thinner socks",
              "lighter weight", "mid weight", "heavier weight", "fabric weight"]
BODY = [
    (r"\b(fat|fatter|overweight|underweight|chubby|plump|curvy|curvier|heavyset|heavy set|stocky|scrawny|"
     r"skinny|skinnier|slimming|slimmer|thinner|leaner)\b", "a word about body size"),
    (r"\b(lose|losing|lost|gain|gaining|gained|drop|dropping)( some| a little| a few)? (weight|pounds|kilos|lbs|kg)\b",
     "a word about weight"),
    (r"\b(your|their|his|her) weight\b|\bweight (loss|gain)\b", "a word about weight"),
    (r"\blooks? (taller|shorter|smaller|bigger|leaner|slimmer|thinner|skinnier|narrower|wider|heavier|lighter|"
     r"longer|younger|older)\b|\blooking (taller|shorter|smaller|bigger|leaner|slimmer|thinner|skinnier|"
     r"narrower|wider|heavier|lighter|longer|younger|older)\b", "making the body look different"),
    (r"\b(hide|hides|hiding|disguise|disguises|conceal|conceals|camouflage|camouflages|minimi[sz]e|minimi[sz]es|"
     r"cover up|covers up|draw attention away from|distract from|distracts from)( your| the| their)? "
     r"(belly|tummy|stomach|gut|arms|upper arms|thighs|hips|bum|butt|bust|chest|legs|waist|midsection|middle|"
     r"curves|figure|body|shape|size|frame|build|lumps|bumps)\b", "hiding part of the body"),
    (r"\b(muffin top|love handles|problem areas?|trouble spots?|flabby|jiggly|bulges?)\b", "judging the body"),
    (r"\b(for|suits|flatters|flattering on|flattering for|unflattering on|unflattering for) (your|their|a) "
     r"(figure|body|body shape|body type|shape|size|frame|build|curves|height)\b", "judging the body"),
    (r"\b(your|their) (figure|body shape|body type|frame|build|curves)\b", "judging the body"),
    (r"\b(elongates?|elongating|lengthens?|lengthening|shortens?|widens?|narrows?) (your|the|their) "
     r"(legs?|body|torso|neck|frame|figure|waist|hips)\b", "reshaping the body"),
]


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def home():
    return os.environ.get("STYLIST_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "personal-stylist")


def tilde(path):
    h = os.path.expanduser("~")
    return "~" + path[len(h):] if path.startswith(h + os.sep) else path


def save(name, text):
    d = home()
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def load(name):
    path = os.path.join(home(), name)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def row(label, text=""):
    return "%-16s%s" % (label, text)


def nice_date(d):
    return "%s %d, %d" % (d.strftime("%b"), d.day, d.year)


def half(x):
    return math.floor(x * 2 + 0.5) / 2


def tenth(x):
    return math.floor(x * 10 + 0.5) / 10


def show(x):
    return ("%d" % x) if x == int(x) else ("%.1f" % x)


def rubric():
    with open(os.path.join(HERE, "rubric.json"), encoding="utf-8") as f:
        return json.load(f)


def overall(scores, crit):
    total = sum(c["weight"] for c in crit)
    raw = sum(c["weight"] * scores[c["id"]] for c in crit) / total
    cap = min(scores["occasion"], scores["fit"]) + 3
    return tenth(min(raw, cap)), raw > cap, cap


def check_words(f):
    """Every bit of text the rater wrote, checked for words about the body instead of the clothes."""
    texts = []
    for k, v in (f.get("why") or {}).items():
        texts.append(("why.%s" % k, v))
    for i, v in enumerate(f.get("keep") or []):
        texts.append(("keep[%d]" % i, v))
    for i, c in enumerate(f.get("changes") or []):
        for k in ("do", "in", "out"):
            for v in as_list(c.get(k)):
                texts.append(("changes[%d].%s" % (i, k), v))
    for i, v in enumerate(f.get("cant_tell") or []):
        texts.append(("cant_tell[%d]" % i, v))
    for i, v in enumerate(f.get("later") or []):
        texts.append(("later[%d]" % i, v))
    for where, text in texts:
        t = " " + str(text).lower().replace("-", " ") + " "
        for ok in CLOTHES_OK:
            t = t.replace(" %s " % ok, " _ ").replace(" %s," % ok, " _,").replace(" %s." % ok, " _.")
        for pat, what in BODY:
            m = re.search(pat, t)
            if m:
                die("Rewrite %s: \"%s\" is %s. The rater rates the clothes, not the body: say what the piece "
                    "does wrong (too big, too long, pulls at the buttons) and what to wear instead."
                    % (where, m.group(0).strip(), what), 4)


def load_findings(path):
    """findings.json, or - for the JSON on standard input (write and rate in one step)."""
    try:
        if path == "-":
            return json.load(sys.stdin)
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        die("Can't read %s: %s" % ("the findings" if path == "-" else path, e))


def as_list(v):
    """A change's "in": one closet id, or a list of them."""
    if isinstance(v, (list, tuple)):
        return [x for x in v if str(x).strip()]
    return [v] if str(v or "").strip() else []


def closet_items():
    d = load("closet.json") or {}
    return {x.get("id"): x for x in d.get("items", [])}


def piece_name(value, items):
    v = str(value or "").strip()
    if IDS.match(v.lower()) and v.lower() in items:
        return items[v.lower()]["name"], items[v.lower()]
    return v, None


def cmd_rubric(a):
    r = rubric()
    out = [row("OUTFIT RATER", "six parts, each 1 to 10, weighted into one score out of 10")]
    for c in r["criteria"]:
        out.append("")
        out.append(row(c["name"].upper(), "%d%% · %s" % (round(c["weight"] * 100), c["looks_at"])))
        for k in ("10", "8", "6", "4", "2"):
            out.append(row("", "%-3s%s" % (k, c["anchors"][k])))
    out.append("")
    for i, rule in enumerate(r["rules"]):
        out.append(row("RULES" if i == 0 else "", rule))
    print("\n".join(out))


EXAMPLE = {
    "occasion": "dinner date",
    "weather": "12C, dry",
    "outfit_visible": True,
    "outfit": ["oversized grey hoodie", "black satin midi skirt", "chunky white sneakers"],
    "scores": {"fit": 7, "proportion": 5, "colour": 8, "occasion": 4, "cohesion": 4, "finish": 6},
    "why": {
        "fit": "The skirt sits right at the waist; the hoodie's shoulder seams drop well past the shoulder.",
        "proportion": "Loose on top and loose below, so the waist disappears.",
        "colour": "Grey, black and white: easy neutrals that work together.",
        "occasion": "The hoodie and sneakers read gym, not dinner.",
        "cohesion": "A dressy satin skirt with sports pieces: two outfits in one.",
        "finish": "The skirt has a crease across the front."
    },
    "keep": ["The satin skirt: the colour and the midi length are right for a dinner."],
    "changes": [
        {"do": "Swap the grey hoodie for your black fine-knit top (t3), tucked in", "in": "t3",
         "fixes": {"occasion": 7, "cohesion": 7, "proportion": 8}},
        {"do": "Swap the chunky sneakers for your black ankle boots (s2) and add your camel coat (o1) over it",
         "in": ["s2", "o1"], "fixes": {"occasion": 8.5, "cohesion": 9}},
        {"do": "Steam the crease out of the skirt", "fixes": {"finish": 8}}
    ],
    "cant_tell": [],
    "later": ["The skirt's hem has dropped at the back: a tailor can re-hem it."],
    "photo": "~/Desktop/mirror.jpg"
}


def cmd_example(a):
    print(json.dumps(EXAMPLE, indent=2))
    print()
    print(row("FIELDS", "occasion and weather: where they're going, in their words. outfit_visible: false if the "
                        "photo doesn't show the outfit."))
    print(row("", "outfit: the pieces you can see. scores: all six, 1 to 10, halves fine. why: one line each."))
    print(row("", "keep: what works (at least one). changes: do is exactly what to do, in words the after"))
    print(row("", "picture can follow; in is the closet id (or a list of ids) of every piece it puts on."))
    print(row("", "fixes: each part it lifts and to what."))
    print(row("", "List the changes biggest first. fixes: what each part scores after this change and the ones"))
    print(row("", "above it, so two swaps that work together add up."))
    print(row("", "cant_tell: what's out of the frame or hidden. later: fixes that need a tailor or a new piece"))
    print(row("", "(not counted in the score). photo: the selfie's path, for the after picture."))


def cmd_rate(a):
    f = load_findings(a.file)
    crit = rubric()["criteria"]
    names = {c["id"]: c["name"] for c in crit}
    if f.get("outfit_visible") is False:
        die("NOT ENOUGH OUTFIT  The photo doesn't show the outfit well enough to rate. Take a mirror selfie with "
            "the whole outfit in the frame, shoes too: stand back from the mirror, phone at chest height, in "
            "good light.", 3)
    scores = f.get("scores") or {}
    missing = [c["id"] for c in crit if c["id"] not in scores]
    if missing:
        die("Score every part: missing %s. Run rater.py rubric for what each score means." % ", ".join(missing))
    for k, v in list(scores.items()):
        if k not in names:
            die("There's no part called '%s'. The parts are: %s." % (k, ", ".join(names)))
        try:
            v = float(v)
        except (TypeError, ValueError):
            die("The %s score should be a number from 1 to 10." % k)
        if not 1 <= v <= 10:
            die("The %s score should be from 1 to 10, not %s." % (k, show(v)))
        scores[k] = half(v)
    changes = f.get("changes") or []
    keep = [k for k in (f.get("keep") or []) if str(k).strip()]
    check_words(f)
    total, capped, cap = overall(scores, crit)
    if total < 9 and not changes:
        die("It scored %s: under 9 there's always at least one change. Add what to change, and what each one "
            "fixes." % show(total), 5)
    if not keep:
        die("Add at least one thing to keep: start with what works.", 5)
    items = closet_items()
    for i, c in enumerate(changes):
        do = str(c.get("do") or "").strip()
        if len(do.split()) < 3:
            die("Change %d needs to say exactly what to do, with the piece, like \"Swap the grey hoodie for the "
                "black fine-knit top\"." % (i + 1))
        fx = c.get("fixes") or {}
        if not fx:
            die("Change %d (%s) needs fixes: the parts it lifts and what they'd score after it." % (i + 1, do))
        for k, v in fx.items():
            if k not in names:
                die("Change %d fixes '%s', which isn't a part. The parts are: %s." % (i + 1, k, ", ".join(names)))
            try:
                v = half(float(v))
            except (TypeError, ValueError):
                die("Change %d: what %s scores after it should be a number." % (i + 1, k))
            if v > 10 or v < scores[k]:
                die("Change %d: %s goes from %s to %s? A change can only lift a part, up to 10."
                    % (i + 1, k, show(scores[k]), show(v)))
            fx[k] = v
    # The changes in the order written (biggest first), each on top of the ones before it.
    now, order = dict(scores), []
    for i, c in enumerate(changes):
        before = overall(now, crit)[0]
        lifted = [k for k, v in c["fixes"].items() if v > now[k]]
        if not lifted:
            die("Change %d (%s) lifts nothing on top of the changes before it. Its fixes are what each part scores "
                "after this change and the ones above it: raise them, or merge it into the change it goes with."
                % (i + 1, str(c["do"]).strip()))
        for k in lifted:
            now[k] = c["fixes"][k]
        after = overall(now, crit)[0]
        order.append((i, tenth(after - before), after))
    wx = str(f.get("weather") or "").strip()
    occ = str(f.get("occasion") or "").strip() or "everyday"
    head = "%s/10 · %s%s" % (show(total), occ, " · " + wx if wx else "")
    out = [row("OUTFIT RATER", head)]
    if f.get("outfit"):
        out.append(row("WEARING", " · ".join(str(x) for x in f["outfit"])))
    why = f.get("why") or {}
    for c in crit:
        out.append(row(c["name"].upper(), "%-5s%s" % (show(scores[c["id"]]), str(why.get(c["id"], "")).strip())))
    if capped:
        low = "occasion" if scores["occasion"] <= scores["fit"] else "fit"
        out.append(row("HELD DOWN", "the %s holds the whole score down: it can't go above %s until that's fixed"
                       % ("wrong-for-the-occasion piece" if low == "occasion" else "fit", show(cap))))
    for i, k in enumerate(keep):
        out.append(row("KEEP" if i == 0 else "", str(k).strip()))
    w = max([len(str(changes[i]["do"]).strip()) for i, _, _ in order] or [0])
    for n, (i, g, after) in enumerate(order, 1):
        do = str(changes[i]["do"]).strip()
        worth = "+%.1f" % g
        out.append(row("CHANGE" if n == 1 else "", "%d  %s%s  %s → %s/10" % (n, do, " " * (w - len(do)), worth,
                                                                         show(after))))
    if total >= 9 and not changes:
        out.append(row("CHANGE", "nothing: wear it"))
    for i, lt in enumerate(x for x in (f.get("later") or []) if str(x).strip()):
        out.append(row("LATER" if i == 0 else "", str(lt).strip()))
    for i, ct in enumerate(f.get("cant_tell") or []):
        out.append(row("CAN'T TELL" if i == 0 else "", str(ct).strip()))
    hist = load("ratings.json") or []
    if hist:
        last = hist[-1]
        when = "earlier today" if last.get("date") == date.today().isoformat() else \
            nice_date(date.fromisoformat(last["date"])) if last.get("date") else ""
        out.append(row("LAST TIME", "%s%s/10 for %s" % (when + ": " if when else "", show(last.get("score", 0)),
                                                         last.get("occasion", ""))))
    prompt = after_prompt(f, changes, order, items)
    rec = {"date": date.today().isoformat(), "occasion": occ, "weather": wx, "score": total,
           "after": order[-1][2] if order else total, "outfit": f.get("outfit") or []}
    hist.append(rec)
    save("ratings.json", json.dumps(hist[-50:], indent=2) + "\n")
    md = ["# Outfit rating: %s/10" % show(total), "", "%s · %s%s" % (nice_date(date.today()), occ,
                                                                    " · " + wx if wx else ""), ""]
    if f.get("outfit"):
        md += ["**Wearing:** " + ", ".join(str(x) for x in f["outfit"]), ""]
    md += ["| Part | Score | Why |", "| --- | --- | --- |"]
    md += ["| %s | %s | %s |" % (c["name"], show(scores[c["id"]]), str(why.get(c["id"], "")).replace("|", "/"))
           for c in crit]
    md += ["", "**Keep:** " + " ".join(str(k).strip() for k in keep), ""]
    if order:
        md += ["**Change, in this order:**", ""]
        md += ["%d. %s (→ %s/10)" % (n, str(changes[i]["do"]).strip(), show(after)) for n, (i, g, after) in
               enumerate(order, 1)]
        md.append("")
    if f.get("later"):
        md += ["**Later:** " + " ".join(str(x).strip() for x in f["later"]), ""]
    path = save("rating.md", "\n".join(md))
    save("rating.json", json.dumps(dict(f, scores=scores, total=total, order=[changes[i]["do"] for i, _, _ in order]),
                                   indent=2) + "\n")
    out.append(row("SAVED", tilde(path)))
    if prompt:
        refs, text = prompt
        out.append("")
        out += [row("AFTER IMAGES" if i == 0 else "", r) for i, r in enumerate(refs)]
        out += ["AFTER PROMPT", text]
    print("\n".join(out))


def after_prompt(f, changes, order, items):
    """The picture of the same selfie with the changes made, if they want to see it."""
    photo = str(f.get("photo") or "").strip()
    if not order or not photo:
        return None
    path = os.path.abspath(os.path.expanduser(photo))
    refs, nums, steps = ["1  the selfie: %s" % tilde(path)], {}, []
    for i, g, after in order:
        c = changes[i]
        text = re.sub(r"\s*\((?:[tbdosgaw]\d+[,\s]*)+\)", "", str(c["do"]).strip()).rstrip(".")
        text = re.sub(r"\byour\b", "the", text)
        shown = []
        for v in as_list(c.get("in")):
            name, piece = piece_name(v, items)
            if piece and piece.get("photo") and os.path.exists(piece["photo"]) and len(nums) < 6:
                if piece["photo"] not in nums:
                    nums[piece["photo"]] = len(nums) + 2
                    refs.append("%d  %s: %s" % (nums[piece["photo"]], name, tilde(piece["photo"])))
                shown.append("the %s is image %d" % (name, nums[piece["photo"]]))
        steps.append(text[:1].lower() + text[1:] + (" (%s)" % ", ".join(shown) if shown else ""))
    text = ("Edit this mirror selfie so the outfit has these changes: %s. Keep everything else exactly the same: "
            "the same person, face, hair, skin tone, body shape and size, pose, hands, phone, mirror, room, lighting "
            "and camera angle. Only the clothes listed change, and they fit this person's real body, with real "
            "fabric texture and natural folds. Don't slim, lengthen or reshape the body, and don't add anything "
            "that isn't listed. It should look like the same real, unfiltered photo." % "; ".join(steps))
    return refs, text


def main():
    ap = argparse.ArgumentParser(description="The outfit rater: a score out of 10, and exactly what to change.")
    sub = ap.add_subparsers(dest="cmd")
    sub.required = True
    sub.add_parser("rubric")
    sub.add_parser("example")
    s = sub.add_parser("rate")
    s.add_argument("file", help="findings.json, or - to read it from standard input")
    a = ap.parse_args()
    {"rubric": cmd_rubric, "example": cmd_example, "rate": cmd_rate}[a.cmd](a)


if __name__ == "__main__":
    main()
