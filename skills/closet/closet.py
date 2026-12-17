#!/usr/bin/env python3
"""The closet engine for the Personal Stylist skills.

  closet.py example                     the shape of a closet file: one entry per piece
  closet.py add items.json              add pieces (read from photos of the clothes, or a list)
  closet.py add maybe.json --wishlist   pieces they're thinking of buying, to try on first
  closet.py list                        everything in the closet, by type (--type shoes for one type)
  closet.py remove t3,b2                take pieces out
  closet.py outfits --occasion work --weather "11C rain"   outfits from only what they own
  closet.py outfits --with b4           outfits built around one piece
  closet.py lookbook                    a page of the closet and the last outfits, from their photos
  closet.py tryon --outfit 2 --photo me.jpg    the picture prompt for them wearing outfit 2
  closet.py page me.jpg tryon-2.jpg     a side-by-side page of the pictures
  closet.py missing                     the one piece to buy that goes with the most of what they own
  closet.py weather --city Lisbon --from 2027-06-12 --to 2027-06-17
  closet.py pack --city Lisbon --from 2027-06-12 --to 2027-06-17 --plans "2 dinners, a beach day"

Saves to ~/.claude/personal-stylist/ (or $STYLIST_HOME). Python 3, nothing else to install.
Weather data by Open-Meteo.com (free, no key needed).
"""
import argparse
import html
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- words

TYPES = ["top", "bottom", "dress", "outerwear", "shoes", "bag", "accessory", "swim"]
PREFIX = {"top": "t", "bottom": "b", "dress": "d", "outerwear": "o", "shoes": "s", "bag": "g",
          "accessory": "a", "swim": "w"}
HEADING = {"top": "TOPS", "bottom": "BOTTOMS", "dress": "DRESSES", "outerwear": "LAYERS", "shoes": "SHOES",
           "bag": "BAGS", "accessory": "ACCESSORIES", "swim": "SWIM"}
TYPE_WORDS = {
    "top": ["tops", "shirt", "t shirt", "tshirt", "tee", "blouse", "sweater", "jumper", "knit", "tank", "cami",
            "camisole", "polo", "hoodie", "sweatshirt", "bodysuit", "turtleneck", "crop top", "henley"],
    "bottom": ["bottoms", "jeans", "pants", "trousers", "chinos", "skirt", "shorts", "leggings", "joggers",
               "sweatpants", "culottes"],
    "dress": ["dress", "jumpsuit", "romper", "playsuit", "gown", "suit dress", "dungarees", "overalls"],
    "outerwear": ["layer", "jacket", "coat", "blazer", "cardigan", "trench", "parka", "puffer", "gilet", "vest",
                  "shacket", "overshirt", "raincoat", "anorak", "fleece"],
    "shoes": ["shoe", "sneakers", "sneaker", "trainers", "boots", "boot", "heels", "loafers", "flats", "sandals",
              "mules", "pumps", "brogues", "oxfords", "derbies", "slides", "footwear", "espadrilles"],
    "bag": ["handbag", "purse", "tote", "backpack", "crossbody", "clutch", "shoulder bag"],
    "accessory": ["accessories", "belt", "scarf", "hat", "cap", "beanie", "jewellery", "jewelry", "watch",
                  "sunglasses", "tie", "necklace", "earrings", "bracelet"],
    "swim": ["swimwear", "swimsuit", "bikini", "trunks", "swim shorts", "one piece swimsuit", "bathing suit"],
}
DEFAULT_FORMALITY = {"top": 2, "bottom": 2, "dress": 3, "outerwear": 2, "shoes": 2, "bag": 2, "accessory": 2,
                     "swim": 1}
FORMALITY_WORD = {1: "lounge", 2: "casual", 3: "smart casual", 4: "dressy", 5: "formal"}


def level_words(g):
    """3.5 -> "between smart casual and dressy"."""
    if g == int(g):
        return FORMALITY_WORD[int(g)]
    return "between %s and %s" % (FORMALITY_WORD[int(g)], FORMALITY_WORD[int(g) + 1])
WARMTH_WORD = {1: "light", 2: "mid", 3: "warm"}

PATTERNS = {
    "solid": ["plain", "none", "no pattern", "block colour", "block color", "textured", "ribbed", "cable knit",
              "waffle", "knit"],
    "stripe": ["stripes", "striped", "pinstripe", "pinstriped", "breton"],
    "check": ["checked", "checks", "plaid", "tartan", "gingham", "houndstooth", "windowpane"],
    "dots": ["dot", "polka dot", "polka dots", "spots", "spotted"],
    "floral": ["flowers", "flower", "flowery", "botanical", "ditsy"],
    "animal": ["leopard", "zebra", "snake", "snakeskin", "cheetah", "tiger", "animal print", "cow print"],
    "print": ["printed", "abstract", "paisley", "geometric", "tie dye", "camo", "camouflage", "pattern",
              "patterned", "aztec"],
    "graphic": ["logo", "slogan", "band tee", "text", "graphic print"],
}
BOLD = {"floral", "animal", "print", "graphic"}
FITS = {"fitted": ["slim", "skinny", "tight", "bodycon", "tailored", "close fitting", "body skimming"],
        "regular": ["straight", "classic", "standard", "true to size"],
        "loose": ["oversized", "baggy", "wide", "wide leg", "flowy", "flowing", "relaxed", "boxy", "a line",
                  "flared", "flare", "balloon", "slouchy", "palazzo", "barrel"]}

# (formality it aims at, words that mean it)
OCCASIONS = {
    "lounge": (1, ["home", "lounging", "wfh", "work from home", "chill", "chilling", "sofa", "netflix"]),
    "active": (1, ["gym", "workout", "hike", "hiking", "run", "running", "yoga", "sport", "sports", "pilates"]),
    "casual": (2, ["everyday", "every day", "weekend", "errands", "brunch", "coffee", "school", "class",
                   "college", "uni", "university", "travel", "travelling", "traveling", "sightseeing",
                   "walking", "day out", "shopping", "park", "beach", "picnic", "daytime", "casual day"]),
    "smart-casual": (3, ["smart casual", "dinner", "restaurant", "lunch", "gallery", "museum", "theatre",
                         "theater", "family dinner", "dinner with friends"]),
    "smart": (3.5, ["smart", "nice dinner", "fancy dinner", "work dinner", "client dinner", "business dinner",
                    "team dinner", "dinner with clients", "nice restaurant", "fancy restaurant", "anniversary",
                    "anniversary dinner", "rehearsal dinner", "work event", "work party", "office party",
                    "christmas party", "holiday party", "networking", "launch", "fancy"]),
    "work": (3, ["office", "business casual", "workday", "work day", "the office", "job", "teaching"]),
    "date": (3, ["date night", "dinner date", "first date", "a date"]),
    "going-out": (3, ["going out", "night out", "party", "club", "bar", "drinks", "concert", "birthday",
                      "festival", "girls night", "boys night", "nights out"]),
    "business": (4, ["meeting", "meetings", "presentation", "conference", "client", "clients", "corporate",
                     "business formal", "pitch", "court"]),
    "interview": (4, ["job interview", "interviews"]),
    "dressy": (4, ["cocktail", "cocktail party", "event", "graduation", "christening", "awards", "dressy"]),
    "wedding": (4, ["wedding guest", "weddings", "garden party"]),
    "formal": (5, ["black tie", "gala", "ball", "opera", "white tie", "formal event"]),
}
OCCASION_LABEL = {"lounge": "lounging", "active": "being active", "casual": "everyday", "smart-casual": "smart casual",
                  "smart": "somewhere smart",
                  "work": "work", "date": "a date", "going-out": "going out", "business": "a business day",
                  "interview": "an interview", "dressy": "a dressy event", "wedding": "a wedding",
                  "formal": "a formal event"}
# Places and plans that set their own level, whatever else is in the sentence: (occasion, how dressy).
PHRASES = {
    "cocktail bar": ("smart", 3.5), "hotel bar": ("smart", 3.5), "rooftop bar": ("smart", 3.5),
    "speakeasy": ("smart", 3.5), "wine bar": ("going-out", 3), "dive bar": ("casual", 2), "pub": ("casual", 2),
    "beach wedding": ("wedding", 3), "casual wedding": ("wedding", 3), "barn wedding": ("wedding", 3),
    "courthouse wedding": ("wedding", 3.5), "garden wedding": ("wedding", 3.5), "black tie wedding": ("formal", 5),
    "cocktail attire": ("dressy", 4), "casual office": ("work", 2.5), "casual friday": ("work", 2.5),
    "startup": ("work", 2.5), "smart office": ("work", 3.5), "formal office": ("business", 4),
    "work drinks": ("work", 3), "drinks after work": ("work", 3), "after work drinks": ("work", 3),
}
# When a sentence names several, the rules come from the strictest (a wedding's no white, work's no
# sequins) and the level from the dressiest: a first date at a cocktail bar is a date, at 3.5.
STRICT = ["wedding", "interview", "business", "work", "formal", "dressy", "date", "smart", "going-out",
          "smart-casual", "casual", "active", "lounge"]

# Colours: (hue on the colour wheel, or None for a neutral; lightness 0-100; 0 soft, 1 medium, 2 bright; hex)
N = None
COLOURS = {
    "black": (N, 5, 0, "#1c1c1c"), "charcoal": (N, 25, 0, "#3b3e43"), "dark grey": (N, 38, 0, "#57595d"),
    "grey": (N, 55, 0, "#8e9093"), "light grey": (N, 78, 0, "#c8c9cb"), "silver": (N, 75, 0, "#b9bcc0"),
    "white": (N, 98, 0, "#fbfbfa"), "champagne": (N, 85, 0, "#e8d7b5"), "off white": (N, 95, 0, "#f4f1ea"), "ivory": (N, 94, 0, "#f6f1e1"),
    "cream": (N, 92, 0, "#f0e7d3"), "ecru": (N, 88, 0, "#e8dec7"), "oatmeal": (N, 84, 0, "#ddd2bc"),
    "beige": (N, 80, 0, "#d8c6a6"), "sand": (N, 78, 0, "#d5c19e"), "stone": (N, 72, 0, "#c2b7a4"),
    "nude": (N, 78, 0, "#d8b89a"), "taupe": (N, 58, 0, "#9a8a79"), "khaki": (N, 64, 0, "#b4a37d"),
    "tan": (N, 62, 0, "#c0996a"), "camel": (N, 58, 0, "#b78659"), "cognac": (N, 40, 0, "#99592b"),
    "brown": (N, 30, 0, "#6a4931"), "chocolate": (N, 20, 0, "#492e21"), "espresso": (N, 15, 0, "#3a2921"),
    "navy": (N, 15, 0, "#1f2a44"), "denim": (N, 45, 0, "#5b7593"), "olive": (N, 40, 0, "#6a6a3a"),
    "gold": (N, 65, 0, "#c8a449"), "rose gold": (N, 70, 0, "#d3a499"), "bronze": (N, 45, 0, "#8b693e"),
    "red": (0, 45, 2, "#c62828"), "burgundy": (345, 25, 1, "#6c1a2e"), "raspberry": (335, 45, 2, "#b2245a"),
    "fuchsia": (320, 50, 2, "#cf2f8e"), "pink": (340, 75, 1, "#e9a0b5"), "light pink": (345, 88, 0, "#f5d2db"),
    "dusty pink": (345, 72, 0, "#d3a4ac"), "mauve": (320, 60, 0, "#af8396"), "coral": (10, 65, 2, "#ef7b63"),
    "peach": (25, 82, 0, "#f5c3a2"), "orange": (28, 55, 2, "#ee7c21"), "burnt orange": (22, 42, 1, "#c3551c"),
    "rust": (18, 38, 1, "#a7451e"), "terracotta": (15, 45, 1, "#bf5f3e"), "mustard": (45, 55, 1, "#d09f2a"),
    "yellow": (55, 75, 2, "#f1d23b"), "butter yellow": (52, 88, 0, "#f5e6a5"), "lime": (80, 70, 2, "#bfd739"),
    "green": (125, 45, 2, "#3a9a49"), "emerald": (145, 35, 2, "#137951"), "forest green": (135, 25, 1, "#20472e"),
    "sage": (100, 65, 0, "#a2b089"), "mint": (150, 85, 0, "#bee7cf"), "teal": (180, 38, 1, "#157a7a"),
    "turquoise": (175, 60, 2, "#2ab2b0"), "light blue": (205, 80, 0, "#a8cae7"), "blue": (220, 45, 2, "#2e62bf"),
    "cornflower": (225, 65, 1, "#7998d7"), "periwinkle": (235, 75, 0, "#a9b3e7"),
    "lavender": (270, 80, 0, "#ccb7e5"), "purple": (275, 35, 2, "#6b399f"), "plum": (300, 25, 1, "#5d264f"),
}
COLOUR_WORDS = {
    "black": ["jet black", "onyx"], "charcoal": ["charcoal grey", "charcoal gray", "graphite", "slate"],
    "dark grey": ["dark gray"], "grey": ["gray", "heather grey", "heather gray", "grey marl", "marl", "mid grey"],
    "light grey": ["light gray", "pale grey", "pale gray", "dove grey"], "silver": ["metallic silver"],
    "white": ["optic white", "bright white"], "off white": ["offwhite", "winter white", "vanilla"],
    "ivory": [], "champagne": ["pale gold"], "cream": ["creme", "buttercream"], "ecru": ["natural", "undyed"],
    "oatmeal": ["oat", "flax", "linen colour", "linen color"], "beige": ["biscuit", "fawn"], "sand": ["sandy"],
    "stone": ["putty", "greige"], "nude": ["skin tone"], "taupe": ["mushroom"], "khaki": [],
    "tan": ["light brown", "caramel", "toffee", "saddle"], "camel": ["honey"],
    "cognac": ["chestnut", "whiskey", "whisky", "amber"], "brown": ["mid brown", "walnut", "mocha", "coffee"],
    "chocolate": ["dark brown", "chocolate brown"], "espresso": [],
    "navy": ["navy blue", "midnight", "midnight blue", "dark navy"],
    "denim": ["indigo", "light wash", "mid wash", "medium wash", "dark wash", "raw denim", "chambray", "jean",
              "blue denim", "acid wash", "stonewash"],
    "olive": ["olive green", "army green", "khaki green", "military green", "moss"],
    "gold": ["golden", "metallic gold"], "rose gold": [], "bronze": ["metallic bronze"],
    "red": ["scarlet", "cherry", "cherry red", "tomato", "true red", "lipstick red", "poppy"],
    "burgundy": ["wine", "maroon", "oxblood", "bordeaux", "merlot", "claret", "dark red", "deep red"],
    "raspberry": ["berry", "cerise"], "fuchsia": ["magenta", "hot pink", "neon pink"],
    "pink": ["bubblegum", "rose pink", "candy pink"],
    "light pink": ["blush", "baby pink", "pale pink", "blush pink", "ballet pink"],
    "dusty pink": ["dusty rose", "rose", "old rose", "dusky pink", "antique pink"], "mauve": ["dusty mauve"],
    "coral": [], "peach": ["apricot", "salmon"], "orange": ["tangerine", "bright orange"],
    "burnt orange": ["pumpkin", "copper"], "rust": ["rust orange", "cinnamon"],
    "terracotta": ["brick", "brick red", "clay"], "mustard": ["ochre", "mustard yellow", "saffron"],
    "yellow": ["lemon", "sunshine yellow", "canary"], "butter yellow": ["pale yellow", "butter"],
    "lime": ["chartreuse", "lime green", "neon green", "acid green"],
    "green": ["kelly green", "grass green", "bright green", "apple green"], "emerald": ["emerald green", "jade"],
    "forest green": ["hunter green", "bottle green", "dark green", "racing green", "pine"],
    "sage": ["sage green", "eucalyptus", "pistachio"], "mint": ["mint green", "seafoam", "pale green"],
    "teal": ["petrol", "dark teal"], "turquoise": ["aqua", "aquamarine", "cyan"],
    "light blue": ["baby blue", "powder blue", "sky blue", "pale blue", "ice blue", "dusty blue"],
    "blue": ["royal blue", "cobalt", "cobalt blue", "electric blue", "bright blue", "true blue", "sapphire"],
    "cornflower": ["cornflower blue", "mid blue", "medium blue"], "periwinkle": [],
    "lavender": ["lilac", "pale purple", "wisteria"], "purple": ["violet", "grape", "amethyst"],
    "plum": ["eggplant", "aubergine", "deep purple", "dark purple"],
}
DENIM_OVERRIDE = {"black", "white", "off white", "cream", "ecru", "ivory", "grey", "light grey", "charcoal"}
WHITES = {"white", "off white", "ivory", "cream", "ecru"}

BANDS = ["freezing", "cold", "cool", "mild", "warm", "hot"]
BAND_WORDS = {"hot": 30, "boiling": 33, "heatwave": 33, "warm": 23, "sunny": 23, "mild": 17, "cool": 12,
              "chilly": 10, "cold": 5, "freezing": -2, "snow": -2, "snowy": -2}
WORKS = 1.2            # an outfit scoring at least this works
CACHE = {}


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def norm(s):
    s = str(s or "").lower().replace("-", " ").replace("_", " ").replace("/", " ").replace("'", "")
    s = s.replace("colour", "colour").replace("t shirt", "t shirt")
    return re.sub(r"\s+", " ", s).strip()


def has_word(word, text):
    return re.search(r"(^|[^a-z0-9])%s($|[^a-z0-9])" % re.escape(word), text) is not None


def guess_type(name):
    """The type from a name: the word that ends last wins, so "sweater dress" is a dress and
    "dress shirt" is a top."""
    t = norm(name)
    best, bkey = None, None
    for key in TYPES:
        for w in [key] + TYPE_WORDS[key]:
            w = norm(w)
            for m in re.finditer(r"(^|[^a-z0-9])(%s)($|[^a-z0-9])" % re.escape(w), t):
                score = (m.end(2), len(w))
                if best is None or score > best:
                    best, bkey = score, key
    return bkey


def best_match(text, table):
    """The key whose own name or word is the longest whole-word match in the text."""
    t = norm(text)
    best, blen = None, 0
    for key, words in table.items():
        for w in [key] + list(words):
            w = norm(w)
            if w and len(w) > blen and has_word(w, t):
                best, blen = key, len(w)
    return best


def home(out=None):
    return out or os.environ.get("STYLIST_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "personal-stylist")


def tilde(path):
    h = os.path.expanduser("~")
    return "~" + path[len(h):] if path.startswith(h + os.sep) else path


def save(name, text, out=None):
    d = home(out)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def load(name, out=None):
    path = os.path.join(home(out), name)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except ValueError:
        return None


def row(label, text=""):
    return "%-16s%s" % (label, text)


def nice_date(d, year=True):
    return ("%s %d, %d" % (d.strftime("%b"), d.day, d.year)) if year else ("%s %d" % (d.strftime("%b"), d.day))


def temp(c):
    c = int(round(c))
    return "%d°C (%d°F)" % (c, int(round(c * 9 / 5 + 32)))


# ---------------------------------------------------------------- colour

def parse_colour(text, name=""):
    t = norm(text)
    found = []
    for key, words in COLOUR_WORDS.items():
        for w in [key] + words:
            w2 = norm(w)
            if has_word(w2, t):
                found.append((len(w2), key, w2))
    if not found:
        known = ", ".join(sorted(COLOURS))
        die("I don't know the colour '%s'%s. Use the nearest plain colour word, one of: %s."
            % (text, " for '%s'" % name if name else "", known))
    found.sort(reverse=True)
    key, word = found[0][1], found[0][2]
    if key == "denim":
        other = [f for f in found if f[1] in DENIM_OVERRIDE]
        if other:
            key, word = other[0][1], other[0][2]
    hue, light, sat, hexv = COLOURS[key]
    rest = " %s " % t.replace(word, " ")
    if key == "denim":
        if any(has_word(m, t) for m in ("light", "pale", "bleached", "acid", "stonewash")):
            light, hexv = 70, "#a8bdd5"
        elif any(has_word(m, t) for m in ("dark", "indigo", "raw", "rinse", "deep")):
            light, hexv = 25, "#2e3d5b"
    else:
        if any(has_word(m, rest) for m in ("light", "pale", "pastel", "baby")) and light < 80:
            light, sat = min(90, light + 20), 0
        if any(has_word(m, rest) for m in ("dark", "deep", "rich")) and light > 20:
            light = max(12, light - 20)
        if any(has_word(m, rest) for m in ("bright", "neon", "electric", "vivid")) and hue is not None:
            sat = 2
        if any(has_word(m, rest) for m in ("dusty", "muted", "faded", "soft", "washed", "dusky")):
            sat = 0
    word = re.sub(r"\s+", " ", str(text).strip().lower())
    return {"key": key, "hue": hue, "L": light, "sat": sat, "hex": hexv, "word": word}


def hue_gap(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def names_of(cols):
    seen, out = set(), []
    for c in cols:
        if c["key"] not in seen:
            seen.add(c["key"])
            out.append(c["word"])
    return out


def colour_story(pieces):
    """How the colours work together: (points, the reason in words)."""
    cols = [x["c"] for x in pieces]
    accents = []
    for c in cols:
        if c["hue"] is not None and not any(hue_gap(c["hue"], a["hue"]) <= 20 for a in accents):
            accents.append(c)
    lights = [c["L"] for c in cols]
    spread = max(lights) - min(lights)
    neutrals = names_of([c for c in cols if c["hue"] is None])
    if not accents:
        listed = and_list(neutrals)
        if len(neutrals) == 1:
            return 1.3, "All %s, head to toe" % listed
        if spread >= 45:
            return 1.4, "All neutrals, light against dark: %s" % listed
        if spread <= 20:
            return 1.3, "Tonal neutrals: %s" % listed
        return 1.2, "All neutrals: %s" % listed
    if len(accents) == 1:
        coloured = [c for c in cols if c["hue"] is not None]
        names = and_list(names_of(coloured))
        if not neutrals:
            return 1.3, "Head-to-toe %s" % names
        if len(coloured) >= 2:
            return 1.6, "Tonal %s, grounded by %s" % (names, and_list(neutrals))
        return 1.6, "%s is the one colour, with %s" % (cap(names), and_list(neutrals))
    if len(accents) == 2:
        a, b = accents
        d = hue_gap(a["hue"], b["hue"])
        pair = "%s and %s" % (a["word"], b["word"])
        if d <= 45:
            return 1.4, cap("%s sit side by side on the colour wheel" % pair)
        if d >= 140:
            if a["sat"] == 2 and b["sat"] == 2:
                return 0.6, cap("%s, a loud contrast" % pair)
            return 1.2, cap("%s, opposites that balance each other" % pair)
        if a["L"] >= 75 and b["L"] >= 75:
            return 1.0, "Two soft pastels, %s" % pair
        if a["sat"] <= 1 and b["sat"] <= 1 and a["L"] <= 60 and b["L"] <= 60:
            return 1.0, cap("%s, two deep, muted colours" % pair)
        if d >= 100:
            return 0.3, cap(pair)
        return -0.8, cap("%s clash" % pair)
    if len(accents) == 3:
        hs = [a["hue"] for a in accents]
        if max(hue_gap(x, y) for x in hs for y in hs) <= 60:
            return 0.8, "Three neighbouring colours: %s" % and_list(a["word"] for a in accents)
        return -2.0, "Too many colours"
    return -3.0, "Too many colours"


def and_list(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def cap(s):
    return s[:1].upper() + s[1:] if s else s


# ---------------------------------------------------------------- weather words

def parse_weather(text):
    t = norm(text)
    c, snow, rain = None, False, False
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:°|degrees|deg)?\s*([cf])?(?![a-z])", t)
    if m:
        v = float(m.group(1))
        unit = m.group(2) or ("f" if v > 45 else "c")
        c = (v - 32) * 5 / 9 if unit == "f" else v
    if c is None:
        for w, v in sorted(BAND_WORDS.items(), key=lambda kv: -len(kv[0])):
            if has_word(w, t):
                c = v
                break
    if any(has_word(w, t) for w in ("rain", "rainy", "raining", "wet", "showers", "shower", "drizzle", "storm",
                                    "stormy", "downpour")):
        rain = True
    if any(has_word(w, t) for w in ("snow", "snowy", "snowing", "sleet", "ice", "icy")):
        snow = True
    if c is None:
        c = 17
    return weather_at(c, rain, snow)


def weather_at(c, rain=False, snow=False):
    if c >= 27:
        band = "hot"
    elif c >= 21:
        band = "warm"
    elif c >= 15:
        band = "mild"
    elif c >= 9:
        band = "cool"
    elif c >= 2:
        band = "cold"
    else:
        band = "freezing"
    label = temp(c) + (", rain" if rain else "") + (", snow" if snow else "")
    return {"c": c, "band": band, "rain": rain, "snow": snow, "label": label}


def read_occasion(text):
    """The occasion from their own words: (its key, for the rules; how dressy, or None for the key's own level)."""
    t = norm(text or "casual")
    if t.replace(" ", "-") in OCCASIONS:
        return t.replace(" ", "-"), None
    found = []

    def look(phrase, key, lvl, own):
        for m in re.finditer(r"(?<![a-z0-9])%s(?:s|es)?(?![a-z0-9])" % re.escape(norm(phrase)), t):
            found.append((m.start(), m.end(), key, lvl, own))
    for phrase, (key, lvl) in PHRASES.items():
        look(phrase, key, lvl, True)
    for key, (lvl, words) in OCCASIONS.items():
        for w in [key.replace("-", " ")] + words:
            look(w, key, lvl, False)
    # A match inside a longer one doesn't count: "cocktail" in "cocktail bar", "client" in "client dinner".
    keep = [f for f in found if not any(g[0] <= f[0] and f[1] <= g[1] and g[1] - g[0] > f[1] - f[0] for g in found)]
    if not keep:
        for word in ("work", "date"):
            if has_word(word, t):
                return word, None
        die("I don't know the occasion '%s'. Use one of: %s." % (text, ", ".join(OCCASIONS)))
    keys = {f[2] for f in keep}
    key = min(keys, key=STRICT.index)
    levels = {}
    for _, _, k, lv, own in keep:
        # A place's own level ("casual friday", "beach wedding") beats the general one for its occasion.
        cur = levels.get(k)
        if cur is None or (own and not cur[1]) or (own == cur[1] and lv > cur[0]):
            levels[k] = (lv, own)
    lvl = max(v[0] for v in levels.values())
    return key, (None if lvl == OCCASIONS[key][0] else lvl)


def pick_occasion(text):
    return read_occasion(text)[0]


# ---------------------------------------------------------------- the closet

def kind(x, *words):
    n = norm(x["name"])
    return any(has_word(w, n) for w in words)


def is_sandal(x):
    return x["type"] == "shoes" and (x["warmth"] <= 1 or kind(x, "sandal", "sandals", "flip flops", "slides",
                                                                  "espadrilles", "mules"))


def is_boot(x):
    return x["type"] == "shoes" and kind(x, "boot", "boots", "booties")


def is_shorts(x):
    return x["type"] == "bottom" and kind(x, "shorts", "short")


def is_skirt(x):
    return x["type"] == "bottom" and kind(x, "skirt", "skort")


def is_coat(x):
    return x["type"] == "outerwear" and not indoor_layer(x)


def is_denim(x):
    return "denim" in x["c"]["key"] or kind(x, "denim", "jean", "jeans")


def summery(x):
    """Pieces made for summer: linen, seersucker, sundresses, eyelet, crochet."""
    return kind(x, "linen", "seersucker", "sundress", "sun dress", "eyelet", "broderie", "crochet", "beach",
                "cover up", "kaftan", "sarong")


def soaks(x):
    """Shoes that get wet through: suede, canvas, mesh, knit, satin and sandals."""
    return x["type"] == "shoes" and ("suede" in x.get("tags", []) or is_sandal(x) or
                                     kind(x, "canvas", "mesh", "knit", "satin", "velvet", "espadrilles"))


JACKETS = ("blazer", "sport coat", "sports coat", "sport jacket", "sports jacket", "suit jacket", "cardigan",
           "overshirt", "shacket", "shirt jacket", "tweed jacket", "knit jacket", "gilet", "body warmer",
           "quilted vest", "puffer vest", "down vest", "fleece vest")


def indoor_layer(x):
    """A layer that stays on indoors and is part of the outfit: a blazer, cardigan or jacket, not a coat."""
    if x["type"] != "outerwear":
        return False
    return kind(x, *JACKETS) or not kind(x, "coat", "overcoat", "parka", "puffer", "trench", "raincoat", "rain",
                                         "anorak", "mac", "down", "peacoat", "cape", "poncho")


def under_coat(x):
    """A jacket that goes under a coat in the cold: a blazer, cardigan or overshirt. (A leather or denim
    jacket is the top layer itself.)"""
    return x["type"] == "outerwear" and kind(x, *JACKETS)


def coat_weather(wx):
    """Cold or wet enough that a coat goes over the blazer or cardigan to get there."""
    wet = bool(wx["rain"] or wx.get("snow"))
    return wx["band"] in ("cold", "freezing") or (wx["band"] == "cool" and (wx["c"] <= 12 or wet)) or \
        (wx["band"] == "mild" and wet)


def coat_for(jacket, coats, wx):
    """The coat that goes best over a jacket in this weather, or None."""
    need = {"freezing": 3, "cold": 2}.get(wx["band"], 1)
    wet = bool(wx["rain"] or wx.get("snow"))
    best, bv = None, None
    for c in coats:
        if wx["band"] == "mild" and (not waterproof(c) or c["warmth"] >= 3):
            continue
        v = (-2 if c["warmth"] < need else 0) + (1 if wet and waterproof(c) else 0) + \
            (0.2 if c["c"]["hue"] is None else 0) - 0.3 * abs(c["formality"] - jacket["formality"])
        if bv is None or v > bv:
            best, bv = c, v
    return best


def suit_set(name):
    """ "charcoal suit jacket" and "charcoal suit trousers" are one suit: "charcoal suit"."""
    m = re.match(r"(.*?(?<![a-z])suit)\s+(jacket|blazer|trousers|pants|skirt|waistcoat|vest)(?![a-z])", norm(name))
    return m.group(1).strip() if m else ""


def waterproof(x):
    return "waterproof" in x.get("tags", []) or kind(x, "rain", "raincoat", "trench", "parka", "mac", "anorak",
                                                     "shell", "waterproof", "barbour", "waxed")


AUTO_TAGS = [("suede", ["suede"]), ("waterproof", ["raincoat", "rain jacket", "trench", "parka", "anorak",
                                                    "waterproof", "rain shell", "waxed"]),
             ("active", ["gym", "sports bra", "running", "workout", "athletic", "track pants", "tracksuit",
                         "cycling shorts", "bike shorts", "yoga"]),
             ("sparkle", ["sequin", "sequins", "sequinned", "glitter", "sparkly", "metallic", "lame"]),
             ("sheer", ["sheer", "mesh"]), ("satin", ["satin"]), ("silk", ["silk"])]


def guess_warmth(ty, name):
    n = norm(name)
    if any(has_word(w, n) for w in ("tee", "t shirt", "tshirt", "tank", "cami", "camisole", "linen", "shorts",
                                     "sandals", "sandal", "slides", "flip flops", "slip dress", "sundress",
                                     "crop top", "vest top", "swim")):
        return 1
    if any(has_word(w, n) for w in ("sweater", "jumper", "knit", "wool", "fleece", "hoodie", "sweatshirt",
                                     "boots", "boot", "puffer", "down", "parka", "corduroy", "cashmere",
                                     "turtleneck", "shearling")):
        return 3
    if ty == "outerwear" and any(has_word(w, n) for w in ("coat", "overcoat", "peacoat")):
        return 3
    return 2


def clean_item(raw, wishlist):
    if not isinstance(raw, dict):
        die("Each piece should be an object, like {\"name\": \"cream sweater\", \"type\": \"top\", ...}.")
    name = re.sub(r"\s+", " ", str(raw.get("name") or "")).strip()
    if not name:
        die("Every piece needs a name, like \"cream cable-knit sweater\".")
    ty = best_match(raw.get("type") or "", {k: TYPE_WORDS[k] for k in TYPES}) if raw.get("type") else None
    if not ty:
        ty = guess_type(name)
    if not ty:
        die("What kind of piece is '%s'? Give it a type: %s." % (name, ", ".join(TYPES)))
    colour = str(raw.get("colour") or raw.get("color") or "").strip()
    if not colour:
        die("'%s' needs a colour, like \"cream\" or \"dark wash denim\"." % name)
    parse_colour(colour, name)
    pattern = best_match(raw.get("pattern") or "solid", PATTERNS)
    if not pattern:
        die("I don't know the pattern '%s' for '%s'. Use one of: %s." % (raw.get("pattern"), name,
                                                                         ", ".join(PATTERNS)))
    fit = best_match(raw.get("fit") or "regular", FITS) or "regular"
    guessed = []
    f = raw.get("formality")
    if f in (None, ""):
        f, _ = DEFAULT_FORMALITY[ty], guessed.append("formality")
    w = raw.get("warmth")
    if w in (None, ""):
        w, _ = guess_warmth(ty, name), guessed.append("warmth")
    try:
        f = max(1, min(5, int(round(float(f)))))
        w = max(1, min(3, int(round(float(w)))))
    except (TypeError, ValueError):
        die("'%s': formality is 1 to 5 and warmth is 1 to 3, as numbers." % name)
    tags = raw.get("tags") or []
    if isinstance(tags, str):
        tags = [x for x in re.split(r"[,;]", tags)]
    tags = [norm(x) for x in tags if norm(x)]
    n = norm(name)
    for tag, words in AUTO_TAGS:
        if tag not in tags and any(has_word(w2, n) for w2 in words):
            tags.append(tag)
    item = {"name": name, "type": ty, "colour": colour, "pattern": pattern, "fit": fit, "formality": f,
            "warmth": w}
    if tags:
        item["tags"] = tags
    photo = str(raw.get("photo") or "").strip()
    if photo:
        item["photo"] = os.path.abspath(os.path.expanduser(photo))
    if raw.get("where"):
        item["where"] = str(raw["where"]).strip()
    st = norm(raw.get("set") or "") or suit_set(name)
    if st:
        item["set"] = st
    if raw.get("notes"):
        item["notes"] = str(raw["notes"]).strip()
    if wishlist or raw.get("owned") is False:
        item["owned"] = False
    return item, guessed


WEARS = [""]


def prep(x):
    if not x.get("set") and suit_set(x["name"]):
        x["set"] = suit_set(x["name"])
    x.setdefault("tags", [])
    x.setdefault("pattern", "solid")
    x.setdefault("fit", "regular")
    x["c"] = parse_colour(x["colour"], x["name"])
    return x


def load_closet(out=None):
    d = load("closet.json", out) or {}
    d.setdefault("items", [])
    d.setdefault("wears", "")
    d.setdefault("seq", {})
    WEARS[0] = d["wears"]
    for x in d["items"]:
        prep(x)
    return d


def save_closet(d, out=None):
    clean = {"wears": d.get("wears", ""), "seq": d.get("seq", {}),
             "items": [{k: v for k, v in x.items() if k != "c" and not (k == "tags" and not v)} for x in d["items"]]}
    return save("closet.json", json.dumps(clean, indent=2, ensure_ascii=False) + "\n", out)


def owned(d):
    return [x for x in d["items"] if x.get("owned", True)]


def find(d, ids):
    want = [norm(i).replace(" ", "") for i in re.split(r"[,\s]+", ids or "") if i.strip()]
    got = []
    for w in want:
        x = next((x for x in d["items"] if x["id"] == w), None)
        if not x:
            die("There's no piece '%s' in the closet. Run closet.py list to see the ids." % w)
        got.append(x)
    return got


def describe(x, ids=True):
    return ("%s %s" % (x["id"], x["name"])) if ids else x["name"]


def wears_ok(stap, wears):
    return stap.get("wears", "any") == "any" or (wears in ("both",) or stap["wears"] == wears)


# ---------------------------------------------------------------- outfits

def weather_fit(o, wx, indoor=False):
    """How well an outfit suits the weather: None if it doesn't work at all, else (score change, tips).
    indoor: somewhere dressy you'll mostly be inside, so in the cold the coat does the work."""
    top, bottom, dress, shoes, outer = o.get("top"), o.get("bottom"), o.get("dress"), o.get("shoes"), o.get("outer")
    coat = o.get("coat")
    layers = [x for x in (outer, coat) if x]
    over = coat or outer
    band, c, wet = wx["band"], wx["c"], bool(wx["rain"] or wx.get("snow"))
    body = top or dress
    tw = body["warmth"] if body else 2
    lw = max([x["warmth"] for x in layers] or [0])
    ow = lw + (0.5 if coat and outer else 0)
    # A blazer or cardigan on its own in the cold, when there's a coat to go over it.
    alone = bool(not coat and outer and under_coat(outer) and wx.get("has_coat"))
    d, notes = 0.0, []
    if band == "hot":
        if tw >= 3 or (bottom and bottom["warmth"] >= 3) or (shoes and shoes["warmth"] >= 3):
            return None
        if layers and not (wx["rain"] and ow <= 1):
            return None
        if (bottom and bottom["warmth"] == 1) or (dress and dress["warmth"] == 1):
            d += 0.3
        elif bottom and bottom["warmth"] == 2:
            d -= 0.3
        if shoes and is_sandal(shoes):
            d += 0.3
        if tw == 2:
            d -= 0.6
        if body and kind(body, "long sleeve", "long sleeved", "turtleneck", "roll neck", "polo neck"):
            d -= 0.6
    elif band == "warm":
        if tw >= 3 or (bottom and bottom["warmth"] >= 3) or coat or \
                (outer and ow >= 2 and not (wx["rain"] and waterproof(outer) and ow == 2)):
            return None
        if outer:
            d -= 0.1
        if shoes and shoes["warmth"] >= 3:
            d -= 0.5
    elif band == "mild":
        if layers and lw >= 3:
            # A warm coat only on the cool, wet end of mild.
            if c >= 18 or (c >= 16.5 and not wet):
                return None
            d -= 0.1
        elif layers:
            d += 0.3
        elif tw <= 1:
            d -= 0.3
        if shoes and is_sandal(shoes):
            d -= 0.4
        if bottom and is_shorts(bottom):
            d -= 0.4
    elif band == "cool":
        if tw + ow < 3:
            return None
        if (shoes and is_sandal(shoes)) or (bottom and is_shorts(bottom)):
            return None
        if (dress and dress["warmth"] <= 1) or (bottom and is_skirt(bottom) and bottom["warmth"] <= 1):
            d -= 0.2
            if c <= 12:
                notes.append("Add tights.")
        if layers:
            d += 0.2
            if lw >= 3 and c <= 12:
                d += 0.3
        if alone and c <= 12:
            d -= 0.15
        if any(summery(x) for x in (top, bottom, dress) if x):
            d -= 0.5
        if shoes and is_boot(shoes):
            d += 0.15
    else:
        need = 2 if band == "cold" else 3
        if not layers or ow < need:
            if wx.get("max_outer", 3) >= need:
                return None
            d -= 1.0
            notes.append("You need a warmer coat than anything in the closet for %s." % wx["label"].split(",")[0])
        if tw < (1 if band == "cold" else 2):
            if not indoor:
                return None
            d -= 0.2
        if (shoes and is_sandal(shoes)) or (bottom and is_shorts(bottom)):
            return None
        if dress or (bottom and is_skirt(bottom)):
            d -= 0.2 if band == "cold" else 0.4
            notes.append("Add tights.")
        if lw >= 3:
            d += 0.3
        if alone:
            d -= 0.3
        if tw <= 1:
            d -= 0.1 if indoor else 0.3
        if any(summery(x) for x in (top, bottom, dress) if x):
            d -= 0.6
        if shoes and is_boot(shoes):
            d += (0.25 if band == "cold" else 0.4) * (0.5 if indoor else 1)
    if wet:
        dry = [x for x in layers if waterproof(x)]
        if dry:
            d += 0.6
            notes.append("The %s keeps the %s off." % (dry[-1]["name"], "snow" if wx.get("snow") else "rain"))
        elif over and band not in ("hot", "warm"):
            if is_denim(over):
                d -= 0.4
            elif over["warmth"] >= 3 and is_coat(over):
                d += 0.15
        if shoes:
            if soaks(shoes):
                d -= 1.5 if "suede" in shoes.get("tags", []) or kind(shoes, "suede") else 1.2
            elif is_boot(shoes):
                d += 0.4
        if any("satin" in x.get("tags", []) or "silk" in x.get("tags", []) or kind(x, "velvet")
               for x in (top, bottom, dress) if x):
            d -= 0.3
    if wx.get("snow") and shoes and not is_boot(shoes):
        d -= 0.5
    return d, notes


def goal_of(occ, wx=None):
    """How dressy the occasion is, 1 to 5: --level wins over the occasion's own level."""
    return (wx or {}).get("goal") or OCCASIONS[occ][0]


def evaluate(o, occ, wx):
    top, bottom, dress, shoes, outer = o.get("top"), o.get("bottom"), o.get("dress"), o.get("shoes"), o.get("outer")
    goal = goal_of(occ, wx)
    main = [x for x in (top, bottom, dress, shoes) if x]
    pieces = main + [x for x in (outer, o.get("coat")) if x]
    fs = [x["formality"] for x in main]
    if max(fs) - min(fs) >= 3:
        return None
    s, tips = 0.0, []
    # How dressed up the whole outfit reads: a blazer or jacket kept on indoors counts, a coat doesn't.
    jacket = outer if outer and indoor_layer(outer) else None
    coat = o.get("coat") or (outer if outer and not jacket else None)
    lift = bool(jacket and jacket["formality"] >= goal)
    lifted = None
    for x in main:
        gap = abs(x["formality"] - goal)
        if gap > 2.25:
            return None
        if gap >= 1.75:
            if lift and x is top and 2 <= x["formality"] < goal:
                lifted = x
            else:
                return None
    weight = {"top": 1.0, "bottom": 1.0, "dress": 2.0, "shoes": 0.7}
    total = sum(weight[x["type"]] for x in main) + (1.5 if jacket else 0)
    eff = round((sum(weight[x["type"]] * x["formality"] for x in main) +
                 (1.5 * jacket["formality"] if jacket else 0)) / total, 3)
    if jacket and jacket.get("set") and bottom and bottom.get("set") == jacket["set"]:
        # A full suit reads as a suit, whatever's under it.
        eff = max(eff, jacket["formality"] - 0.25)
    if abs(eff - goal) > 1.0:
        return None
    s += 0.6 - 0.6 * abs(eff - goal)
    # Sneakers with a satin dress can be a look, but the further apart the pieces are, the more it has to work.
    spread = max(fs) - min(fs)
    if spread >= 2:
        s -= (0.3 if goal >= 3.5 else 0.15) * (spread - 1)
    suit = False
    if jacket:
        gap = jacket["formality"] - goal
        if gap <= -2.5 or gap >= 3:
            return None
        if gap <= -1.75:
            s -= 0.3
        if jacket.get("set"):
            # A suit jacket goes with its own trousers: with jeans or chinos it reads as half a suit.
            if bottom and bottom.get("set") == jacket["set"]:
                suit = True
                if goal >= 4:
                    s += 0.3
                if top and top["formality"] <= 2:
                    s -= 0.3
            elif WEARS[0] == "menswear":
                return None
            else:
                s -= 0.4
        if goal >= 3.5 and top and bottom and jacket["formality"] >= 3 and \
                kind(jacket, "blazer", "sport coat", "sports coat", "sport jacket", "sports jacket", "suit jacket"):
            # Somewhere smart, a tailored jacket is what finishes it.
            s += 0.2
        if top and kind(jacket, "cardigan", "knit") and (top["warmth"] >= 3 or kind(
                top, "sweater", "jumper", "knit", "turtleneck", "roll neck", "merino", "cashmere")):
            # Knit over knit is bulky.
            s -= 0.5
    if coat:
        gap = coat["formality"] - goal
        if gap <= -1.75:
            # A coat goes over anything less dressy than itself. A very casual coat over a dressy outfit clashes.
            if gap <= -2.75 and wx["band"] not in ("cold", "freezing"):
                return None
            s -= 0.1 if wx["band"] in ("cold", "freezing") else 0.3
    tags = set()
    for x in pieces:
        tags.update(x.get("tags", []))
    if occ == "active":
        if dress:
            return None
        for x in (top, bottom):
            if x and "active" not in x.get("tags", []) and x["formality"] > 1:
                return None
        if shoes and "active" not in shoes.get("tags", []) and not kind(shoes, "sneakers", "sneaker", "trainers",
                                                                         "running shoes", "hiking boots"):
            return None
    elif occ != "lounge":
        if any(x and "active" in x.get("tags", []) for x in (top, bottom)):
            s -= 0.6
        if shoes and "active" in shoes.get("tags", []):
            # Running shoes are for running: with chinos and a shirt they look forgotten.
            if goal >= 2.5:
                return None
            s -= 0.5
    if occ == "wedding":
        if dress and dress["c"]["key"] in WHITES:
            return None
        if top and bottom and top["c"]["key"] in WHITES and bottom["c"]["key"] in WHITES:
            return None
    if occ in ("work", "business", "interview") and tags & {"sheer", "sparkle"}:
        return None
    if occ == "smart" and tags & {"sheer", "sparkle"}:
        s -= 0.3
    if occ == "interview" and any(x["pattern"] in BOLD for x in pieces):
        s -= 0.5
    if occ == "interview" and tags & {"statement", "sparkle", "satin"}:
        s -= 0.3
    if bottom and is_shorts(bottom) and goal >= 3:
        s -= 0.6
    if occ in ("date", "going-out", "dressy", "wedding", "formal", "smart") and \
            tags & {"statement", "sparkle", "satin", "silk"}:
        s += 0.2 if occ == "smart" else 0.3
    w = weather_fit(o, wx, indoor=goal >= 3)
    if w is None:
        return None
    s += w[0]
    tips += w[1]
    cs, why = colour_story(pieces)
    if occ in ("interview", "business"):
        cs = min(cs, 1.4)
    s += cs
    pats = [x for x in pieces if x["pattern"] != "solid"]
    if len(pats) >= 3:
        return None
    if len(pats) == 2:
        s -= 1.5 if all(x["pattern"] in BOLD for x in pats) else 0.8
    elif len(pats) == 1:
        s += 0.4
    if sum(1 for x in pieces if "statement" in x.get("tags", [])) >= 2:
        s -= 1.0
    extra = ""
    if suit:
        extra = "The full %s." % jacket["set"]
    elif lifted:
        extra = "The %s dresses up the %s." % (jacket["name"], lifted["name"])
    if top and bottom:
        tf, bf = top["fit"], bottom["fit"]
        if tf == "loose" and bf == "loose":
            s -= 0.4
            tips.insert(0, "Tuck the front of the %s in, so the waist shows." % top["name"])
        elif "fitted" in (tf, bf) and "loose" in (tf, bf):
            s += 0.3
            extra = extra or ("Fitted on top, loose below: balanced." if tf == "fitted" else
                              "Loose on top, fitted below: balanced.")
    if not extra and len(pats) == 1:
        extra = "The %s is the one pattern." % pats[0]["name"]
    return round(s, 2), why + "." + (" " + extra if extra else ""), tips


def outfit_key(o):
    return tuple(o[k]["id"] if o.get(k) else "" for k in ("top", "bottom", "dress", "shoes", "outer", "coat"))


def evaluate_cached(o, occ, wx):
    key = (outfit_key(o), occ, goal_of(occ, wx), round(wx["c"], 1), wx["band"], wx["rain"], wx.get("snow", False),
           wx.get("max_outer", 3), wx.get("has_coat", False))
    if key not in CACHE:
        CACHE[key] = evaluate(o, occ, wx)
    return CACHE[key]


def enumerate_outfits(items, occ, wx, must=None):
    every = [x for x in items if x["type"] == "outerwear"]
    coats = [x for x in every if is_coat(x)]
    jackets = [x for x in every if under_coat(x)]
    wx["has_coat"] = bool(coats)
    by = {t: [x for x in items if x["type"] == t] for t in TYPES}
    if must is not None:
        others = [x for x in items if x is not must and not (must.get("set") and x.get("set") == must["set"] and
                                                             must["type"] != "outerwear")]
        by = {t: [x for x in others if x["type"] == t] for t in TYPES}
        by[must["type"]] = [must]
        if must["type"] in ("top", "bottom"):
            by["dress"] = []
        elif must["type"] == "dress":
            by["top"], by["bottom"] = [], []
    bases = [{"top": t, "bottom": b} for t in by["top"] for b in by["bottom"]] + [{"dress": d} for d in by["dress"]]
    shoe_opts = by["shoes"] or [None]
    # The layer, and in the cold or wet a coat over a blazer or cardigan to get there.
    layer_opts = [(None, None)] + [(x, None) for x in by["outerwear"]]
    if coat_weather(wx) and coats:
        for j in by["outerwear"]:
            c = coat_for(j, coats, wx) if under_coat(j) else None
            if c:
                layer_opts.append((j, c))
    if must is not None and must["type"] == "shoes":
        shoe_opts = [must]
    if must is not None and must["type"] == "outerwear":
        layer_opts = [(must, None)]
        if coat_weather(wx):
            if is_coat(must):
                layer_opts += [(j, must) for j in jackets]
            elif under_coat(must):
                layer_opts += [(must, c) for c in coats if wx["band"] != "mild" or waterproof(c)]
    res = []
    enumerate_outfits.tried = len(bases) * len(shoe_opts) * len(layer_opts)
    for base in bases:
        for sh in shoe_opts:
            for ot, ct in layer_opts:
                o = dict(base)
                o["shoes"], o["outer"] = sh, ot
                if ct:
                    o["coat"] = ct
                r = evaluate_cached(o, occ, wx)
                if r:
                    res.append((r[0], o, r[1], r[2]))
    return res


def pieces_of(o):
    return [o[k] for k in ("top", "bottom", "dress", "shoes", "outer", "coat") if o.get(k)]


def core_of(o):
    return (o["dress"]["id"],) if o.get("dress") else ((o["top"]["id"] if o.get("top") else ""),
                                                        (o["bottom"]["id"] if o.get("bottom") else ""))


def choose(results, n, must=None, wet=False):
    """The best outfits that aren't all the same: every outfit a new top-and-bottom, each piece of
    clothing at most twice, shoes and layers more often (most people own a few that suit the day), a coat
    as often as it's needed, and a small nudge toward pieces not used yet."""
    pool = sorted(results, key=lambda r: -r[0])[:4000]
    picked, uses, cores = [], {}, set()
    cap_sl = max(3, n - 1)
    if must is not None and must["type"] == "dress":
        # Built around one dress, the outfits differ by the shoes and the layers.
        def core_of(o):
            return tuple(o[k]["id"] if o.get(k) else "" for k in ("shoes", "outer", "coat"))
    else:
        def core_of(o):
            # By name, so two of the same white tee don't make two outfits.
            return tuple(norm(o[k]["name"]) if o.get(k) else "" for k in ("top", "bottom", "dress"))
    while len(picked) < n:
        best, bi = None, None
        for i, r in enumerate(pool):
            ps = pieces_of(r[1])
            if core_of(r[1]) in cores:
                continue
            # In the rain the shoes that keep it out can come every time (often there's one pair).
            if any(x is not must and not is_coat(x) and not (wet and x["type"] == "shoes" and not soaks(x)) and
                   uses.get(x["id"], 0) >= (cap_sl if x["type"] in ("shoes", "outerwear") else 2) for x in ps):
                continue
            adj = r[0] + 0.25 * sum(1 for x in ps if not uses.get(x["id"]) and not is_coat(x))
            if best is None or adj > best:
                best, bi = adj, i
        if bi is None:
            break
        r = pool.pop(bi)
        picked.append(r)
        cores.add(core_of(r[1]))
        for x in pieces_of(r[1]):
            uses[x["id"]] = uses.get(x["id"], 0) + 1
    return picked


def pick_bag(o, bags, occ, wx=None):
    goal = goal_of(occ, wx)
    if wx and (wx["rain"] or wx.get("snow")):
        bags = [g for g in bags if not kind(g, "straw", "raffia", "wicker", "suede") and "suede" not in g.get("tags", [])]
    base, _ = colour_story(pieces_of(o))
    best, bv = None, None
    for g in bags:
        gap = abs(g["formality"] - goal)
        if gap > 1:
            continue
        with_bag, _ = colour_story(pieces_of(o) + [g])
        if with_bag < base - 0.4:
            continue
        v = 1 - 0.3 * gap + (0.4 if g["c"]["hue"] is None else 0) + (with_bag - base)
        if bv is None or v > bv:
            best, bv = g, v
    return best


def line_of(o, ids=True):
    main = [x for x in (o.get("top"), o.get("bottom"), o.get("dress"), o.get("shoes")) if x]
    s = " · ".join(describe(x, ids) for x in main)
    if o.get("outer"):
        s += "  + " + describe(o["outer"], ids)
    if o.get("coat"):
        s += ", " + describe(o["coat"], ids) + " over it"
    return s


def cmd_outfits(a):
    cl = load_closet(a.out)
    items = owned(cl)
    must = None
    if a.with_:
        must = find(cl, a.with_)[0]
        if must["type"] in ("bag", "accessory", "swim"):
            die("Outfits are built around clothes and shoes. %s is a %s." % (must["name"], must["type"]))
        if must not in items:
            items = items + [must]
    if not items:
        die("The closet is empty. Add pieces first: closet.py example shows the shape, then closet.py add items.json.")
    lvl = None
    if a.occasion:
        occ, lvl = read_occasion(a.occasion)
    elif must:
        # "What do I wear with this?" with no occasion: dress it at its own level.
        occ = {1: "casual", 2: "casual", 3: "smart-casual", 4: "smart", 5: "formal"}[must["formality"]]
    else:
        occ = "casual"
    last = load("outfits.json", a.out) or {}
    if a.weather:
        said_wx, wnote = a.weather, ""
    elif last.get("made") == date.today().isoformat() and last.get("weather_said"):
        said_wx, wnote = last["weather_said"], "the same as your last outfits today (--weather changes it)"
    else:
        said_wx, wnote = "mild", "not given, so a mild day (--weather changes it)"
    wx = parse_weather(said_wx)
    if a.level is not None:
        if not 1 <= a.level <= 5:
            die("--level is how dressy, from 1 (lounge) to 5 (black tie), like 3.5.")
        wx["goal"] = round(a.level * 2) / 2
    elif lvl is not None:
        wx["goal"] = lvl
    goal = goal_of(occ, wx)
    wx["max_outer"] = max([x["warmth"] for x in items if x["type"] == "outerwear"] or [0])
    res = enumerate_outfits(items, occ, wx, must)
    tried = enumerate_outfits.tried
    works = [r for r in res if r[0] >= WORKS]
    want = max(1, min(12, a.count))
    picks = choose(works, want, must, wet=bool(wx["rain"] or wx.get("snow")))
    by = {t: [x for x in items if x["type"] == t] for t in TYPES}
    wearable = [x for x in owned(cl) if x["type"] in ("top", "bottom", "dress", "shoes", "outerwear")]
    said = a.occasion.strip() if a.occasion else OCCASION_LABEL[occ]
    out = [row("OUTFITS", "%d for %s · %s · from your %d clothes and shoes%s"
                % (len(picks), said, wx["label"], len(wearable),
                   " · built around the %s" % must["name"] if must else ""))]
    judged = OCCASION_LABEL[occ] + ("" if lvl is None else ", dressier than usual" if lvl > OCCASIONS[occ][0]
                                    else ", more relaxed than usual")
    out.append(row("DRESSINESS", "%s of 5, %s%s" % (("%g" % goal), level_words(goal),
                                                    "" if a.level is not None else
                                                    " (judged as %s: --level changes it)" % judged)))
    if wnote:
        out.append(row("WEATHER", "%s: %s" % (wx["label"], wnote)))
    if not picks:
        out.append(row("NONE WORK", "Nothing in the closet makes a full outfit for %s in %s." % (said, wx["label"])))
        if occ == "active":
            out.append(row("WHY", "no activewear yet: add gym tops, leggings or shorts and sneakers, tagged active"))
        else:
            fit = {t: [x for x in by[t] if abs(x["formality"] - goal) <= 1] for t in ("top", "bottom", "dress", "shoes")}
            have = "%s, %s, %s and %s" % (plural(len(fit["top"]), "top"), plural(len(fit["bottom"]), "bottom"),
                                         plural(len(fit["dress"]), "dress", "dresses"),
                                         plural(len(fit["shoes"]), "pair of shoes", "pairs of shoes"))
            if fit["shoes"] and (fit["dress"] or (fit["top"] and fit["bottom"])):
                out.append(row("WHY", "the pieces you have at that level don't go together in %s" % wx["label"]))
            else:
                out.append(row("WHY", "it needs pieces within a step of %s, and you have %s at that level"
                               % (level_words(goal), have)))
        out.append(row("NEXT", "closet.py missing --for \"%s\" finds the one piece that fixes this" % said))
        print("\n".join(out))
        sys.exit(3)
    out.append(row("WORKS", "%s of the %s combinations %s work for this"
                   % (format(len(works), ","), format(tried, ","),
                      "with the %s" % must["name"] if must else "in your closet")))
    bags = [x for x in items if x["type"] == "bag"]
    saved, md = [], ["# Outfits for %s" % said, "", "%s · %s" % (nice_date(date.today()), wx["label"]), ""]
    used = set()
    for i, (score, o, why, tips) in enumerate(picks, 1):
        bag = pick_bag(o, bags, occ, wx)
        out += ["", "%d  %s" % (i, line_of(o))]
        text = why + ("" if not tips else " " + " ".join(t for t in tips if not t.startswith("Tuck")))
        if bag:
            text += " Bag: %s." % describe(bag)
        out.append("   " + text.strip())
        tuck = [t for t in tips if t.startswith("Tuck")]
        if tuck:
            out.append("   Tip: " + tuck[0][0].lower() + tuck[0][1:])
        ids = [x["id"] for x in pieces_of(o) if x is not o.get("coat")]
        used.update(x["id"] for x in pieces_of(o))
        saved.append({"n": i, "ids": ids, "coat": o["coat"]["id"] if o.get("coat") else "",
                      "bag": bag["id"] if bag else "", "score": score, "why": why, "tips": tips})
        md += ["## %d. %s" % (i, line_of(o, ids=False)), "", text.strip() + (" " + tuck[0] if tuck else ""), ""]
    out.append("")
    out.append(row("USES", "%d of your %d clothes and shoes" % (len(used), len(wearable))))
    if len(picks) < want and len(works) > len(picks):
        out.append(row("SHOWN", "%d of the %d asked for: the other combinations that work are too close to these"
                       % (len(picks), want)))
    if len(picks) < min(3, want) and must:
        out.append(row("THIN", "only a few of your pieces go with the %s for %s" % (must["name"], said)))
    elif len(picks) < min(3, want):
        out.append(row("THIN", "few of your pieces work for %s: closet.py missing --for \"%s\" finds the one "
                       "piece that adds the most" % (said, said)))
    if (wx["rain"] or wx.get("snow")) and not any(x["type"] == "outerwear" and waterproof(x) for x in items):
        out.append(row("RAIN", "none of your layers is waterproof: take an umbrella"))
    if not by["shoes"]:
        out.append(row("NO SHOES", "add your shoes to the closet for full outfits"))
    rec = {"made": date.today().isoformat(), "occasion": said, "level": goal, "weather": wx["label"],
           "weather_said": said_wx,
           "with": must["id"] if must else "",
           "outfits": saved}
    save("outfits.json", json.dumps(rec, indent=2, ensure_ascii=False) + "\n", a.out)
    path = save("outfits.md", "\n".join(md), a.out)
    out.append(row("SAVED", tilde(path)))
    print("\n".join(out))


# ---------------------------------------------------------------- closet commands

EXAMPLE = {
    "wears": "womenswear",
    "items": [
        {"name": "cream cable-knit sweater", "type": "top", "colour": "cream", "pattern": "solid",
         "formality": 2, "warmth": 3, "fit": "loose", "photo": "~/Desktop/closet/IMG_2041.jpg"},
        {"name": "dark straight jeans", "type": "bottom", "colour": "dark wash denim", "formality": 2,
         "warmth": 2, "fit": "regular", "photo": "~/Desktop/closet/IMG_2043.jpg"},
        {"name": "green satin midi skirt", "type": "bottom", "colour": "emerald", "formality": 3, "warmth": 1,
         "fit": "loose", "tags": ["satin"], "photo": "~/Desktop/closet/IMG_2047.jpg", "where": "on the left"},
        {"name": "brown suede loafers", "type": "shoes", "colour": "brown", "formality": 3, "warmth": 2,
         "photo": "~/Desktop/closet/IMG_2050.jpg"},
    ],
}
FIELDS = """FIELDS          name: what you'd call it, colour and all ("cream cable-knit sweater").
                type: top, bottom, dress (and jumpsuits), outerwear (anything worn over: jackets, coats,
                  blazers, cardigans worn open), shoes, bag, accessory, swim.
                colour: the main colour in plain words ("cream", "dark wash denim", "rust", "navy").
                pattern: solid, stripe, check, dots, floral, animal, print or graphic.
                formality: 1 lounge or gym · 2 casual (tees, jeans, sneakers) · 3 smart casual (shirts,
                  chinos, loafers, midi skirts) · 4 dressy (tailoring, heels, blouses) · 5 formal (gowns, tuxedos).
                warmth: 1 light (tees, linen, sandals) · 2 mid (shirts, jeans, sneakers) · 3 warm (knits,
                  wool, boots, winter coats).
                fit: fitted, regular or loose (oversized, wide leg, flowy).
                tags (only if true): waterproof, suede, active, statement, sparkle, sheer, satin, silk.
                photo: the path to its photo, if there is one. where: its spot in a photo of several pieces.
                set: the same short name on each piece of a suit or matching set ("charcoal suit"), so the
                  jacket is only worn with its own trousers. A suit is two pieces: the jacket (outerwear)
                  and the trousers (bottom). Names like "charcoal suit jacket" set it on their own.
                wears (once, for the closet): womenswear, menswear or both. It only picks what /missing-piece
                  suggests."""


def cmd_example(a):
    print(json.dumps(EXAMPLE, indent=2))
    print()
    print(FIELDS)


def cmd_add(a):
    cl = load_closet(a.out)
    raw = {}
    if a.file:
        try:
            with open(a.file, encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, ValueError) as e:
            die("Can't read %s: %s" % (a.file, e))
    if isinstance(raw, list):
        raw = {"items": raw}
    wears = a.wears or raw.get("wears")
    if wears:
        w = norm(wears)
        w = "womenswear" if w.startswith("wom") or w in ("women", "female", "ladies") else \
            "menswear" if w.startswith("men") or w in ("male", "mens") else "both" if w in ("both", "all", "any",
                                                                                           "unisex", "mixed") else ""
        if not w:
            die("wears is womenswear, menswear or both.")
        cl["wears"] = w
    added, skipped, guessed, missing_photos, bought = [], [], [], [], []
    for r in raw.get("items") or []:
        item, g = clean_item(r, a.wishlist)
        same = next((x for x in cl["items"] if norm(x["name"]) == norm(item["name"]) and x["type"] == item["type"]),
                    None)
        if same:
            if item.get("owned", True) and not same.get("owned", True):
                same.pop("owned", None)
                if item.get("photo") and not same.get("photo"):
                    same["photo"] = item["photo"]
                bought.append(same)
            else:
                skipped.append(same)
            continue
        p = PREFIX[item["type"]]
        used = [int(x["id"][1:]) for x in cl["items"] if x["id"][0] == p and x["id"][1:].isdigit()]
        nxt = max([cl["seq"].get(p, 0)] + used) + 1
        cl["seq"][p] = nxt
        item["id"] = "%s%d" % (p, nxt)
        prep(item)
        cl["items"].append(item)
        added.append(item)
        if g:
            guessed.append("%s (%s)" % (item["id"], " and ".join(g)))
        if item.get("photo") and not os.path.exists(item["photo"]):
            missing_photos.append("%s for %s" % (tilde(item["photo"]), item["id"]))
    path = save_closet(cl, a.out)
    out = []
    if added:
        out.append(row("ADDED", "%d piece%s%s: %s" % (len(added), "" if len(added) == 1 else "s",
                                                     " to the wishlist" if a.wishlist else "",
                                                     ", ".join(describe(x) for x in added))))
    if bought:
        out.append(row("BOUGHT", "moved from the wishlist into the closet: %s" % ", ".join(describe(x) for x in bought)))
    if skipped:
        out.append(row("ALREADY IN", ", ".join(describe(x) for x in skipped)))
    out.append(row("CLOSET", summary(cl)))
    if guessed:
        out.append(row("GUESSED", "; ".join(guessed) + ": check them"))
    if missing_photos:
        out.append(row("NO PHOTO AT", "; ".join(missing_photos)))
    have = {t for t in (x["type"] for x in owned(cl))}
    if owned(cl):
        if "shoes" not in have:
            out.append(row("MISSING", "no shoes yet: add them for full outfits"))
        if "top" not in have and "dress" not in have:
            out.append(row("MISSING", "no tops or dresses yet"))
        if "bottom" not in have and "dress" not in have:
            out.append(row("MISSING", "no bottoms or dresses yet"))
    out.append(row("SAVED", tilde(path)))
    print("\n".join(out))


def summary(cl):
    own = owned(cl)
    one = {"top": "top", "bottom": "bottom", "dress": "dress", "outerwear": "layer", "shoes": "pair of shoes",
           "bag": "bag", "accessory": "accessory", "swim": "swimsuit"}
    many = {"top": "tops", "bottom": "bottoms", "dress": "dresses", "outerwear": "layers", "shoes": "pairs of shoes",
            "bag": "bags", "accessory": "accessories", "swim": "swimsuits"}
    counts = []
    for t in TYPES:
        n = sum(1 for x in own if x["type"] == t)
        if n:
            counts.append("%d %s" % (n, one[t] if n == 1 else many[t]))
    wish = len(cl["items"]) - len(own)
    s = "%d pieces" % len(own) + (" · " + ", ".join(counts) if counts else "")
    if wish:
        s += " · %d on the wishlist" % wish
    if cl.get("wears"):
        s += " · " + cl["wears"]
    return s


def cmd_list(a):
    cl = load_closet(a.out)
    if not cl["items"]:
        print(row("CLOSET", "empty. Add pieces: closet.py example shows the shape, then closet.py add items.json."))
        return
    only = best_match(a.type, {k: TYPE_WORDS[k] for k in TYPES}) if a.type else None
    out = [row("CLOSET", summary(cl))]
    for t in TYPES:
        xs = [x for x in owned(cl) if x["type"] == t and (not only or t == only)]
        for i, x in enumerate(xs):
            bits = [FORMALITY_WORD[x["formality"]], WARMTH_WORD[x["warmth"]]]
            if x["pattern"] != "solid":
                bits.append(x["pattern"])
            if x["fit"] != "regular":
                bits.append(x["fit"])
            bits += [t2 for t2 in x.get("tags", [])]
            if x.get("photo"):
                bits.append("photo")
            out.append(row("%s (%d)" % (HEADING[t], len(xs)) if i == 0 else "",
                           "%-4s%s · %s" % (x["id"], x["name"], ", ".join(bits))))
    wish = [x for x in cl["items"] if not x.get("owned", True) and (not only or x["type"] == only)]
    for i, x in enumerate(wish):
        out.append(row("WISHLIST" if i == 0 else "", "%-4s%s · %s" % (x["id"], x["name"], x["type"])))
    print("\n".join(out))


def cmd_remove(a):
    cl = load_closet(a.out)
    gone = find(cl, a.ids)
    cl["items"] = [x for x in cl["items"] if x not in gone]
    save_closet(cl, a.out)
    print(row("REMOVED", ", ".join(describe(x) for x in gone)))
    print(row("CLOSET", summary(cl)))


# ---------------------------------------------------------------- pages

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<style>
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;background:#f5f3ef;color:#1d1b1a}
header{padding:28px 24px 8px;text-align:center}
h1{margin:0;font-size:26px;letter-spacing:-.01em}
h2{font-size:15px;letter-spacing:.08em;text-transform:uppercase;color:#6d6560;margin:28px 24px 10px;max-width:1500px}
p.sub{margin:6px 0 0;color:#6d6560;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(%(min)dpx,1fr));gap:14px;padding:6px 24px 10px;max-width:1500px;margin:0 auto}
.row{display:flex;gap:10px;align-items:stretch;flex-wrap:wrap;padding:6px 24px 4px;max-width:1500px;margin:0 auto}
.row figure{width:150px}
figure{margin:0;background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08)}
img{display:block;width:100%%;height:auto}
.tile{aspect-ratio:1/1;object-fit:cover}
.swatch{aspect-ratio:1/1;display:flex;align-items:flex-end;padding:10px;box-sizing:border-box;font-size:12px;color:rgba(0,0,0,.55)}
figcaption{padding:8px 12px 10px;font-weight:600;font-size:14px}
figcaption span{display:block;font-weight:400;color:#6d6560;font-size:12px;margin-top:2px}
p.why{padding:0 24px 6px;margin:0 auto;max-width:1500px;color:#4d4642;font-size:14px}
footer{text-align:center;color:#8b827c;font-size:12px;padding:20px 24px 28px}
</style></head><body>
<header><h1>%(title)s</h1><p class="sub">%(sub)s</p></header>
%(body)s
<footer>%(foot)s</footer>
</body></html>
"""


def file_url(path):
    return "file://" + urllib.parse.quote(os.path.abspath(path))


def tile(x, ids=True):
    cap = html.escape(x["name"]) + ("<span>%s</span>" % html.escape(x["id"]) if ids else "")
    if x.get("photo") and os.path.exists(x["photo"]) and not x["photo"].lower().endswith(".heic"):
        return '<figure><img class="tile" src="%s" alt="%s"><figcaption>%s</figcaption></figure>' % (
            html.escape(file_url(x["photo"])), html.escape(x["name"]), cap)
    hx = x["c"]["hex"].lstrip("#")
    r, g, b = (int(hx[i:i + 2], 16) for i in (0, 2, 4))
    dark = 0.299 * r + 0.587 * g + 0.114 * b < 110
    ink = "rgba(255,255,255,.8)" if dark else "rgba(0,0,0,.55)"
    line = "rgba(255,255,255,.35)" if dark else "rgba(0,0,0,.16)"
    over = {"stripe": "repeating-linear-gradient(0deg,%s 0 7px,transparent 7px 16px)," % line,
            "check": "repeating-linear-gradient(0deg,%s 0 3px,transparent 3px 18px),"
                     "repeating-linear-gradient(90deg,%s 0 3px,transparent 3px 18px)," % (line, line),
            "dots": "radial-gradient(%s 3px,transparent 4px) 0 0/16px 16px," % line}.get(x["pattern"], "")
    label = x["colour"] + ("" if x["pattern"] == "solid" else " · " + x["pattern"])
    return '<figure><div class="swatch" style="background:%s#%s;color:%s">%s</div><figcaption>%s</figcaption></figure>' % (
        over, hx, ink, html.escape(label), cap)


def cmd_lookbook(a):
    cl = load_closet(a.out)
    if not cl["items"]:
        die("The closet is empty. Add pieces first.")
    body = []
    last = load("outfits.json", a.out)
    byid = {x["id"]: x for x in cl["items"]}
    if last and last.get("outfits"):
        body.append("<h2>Outfits for %s · %s</h2>" % (html.escape(OCCASION_LABEL.get(last["occasion"], last["occasion"])),
                                                    html.escape(last.get("weather", ""))))
        for o in last["outfits"]:
            xs = [byid[i] for i in o["ids"] + [o.get("coat")] + [o.get("bag")] if i and i in byid]
            body.append('<p class="why"><b>%d.</b> %s</p>' % (o["n"], html.escape(o.get("why", ""))))
            body.append('<div class="row">%s</div>' % "".join(tile(x, ids=False) for x in xs))
    for t in TYPES:
        xs = [x for x in owned(cl) if x["type"] == t]
        if xs:
            body.append("<h2>%s</h2>" % HEADING[t].title())
            body.append('<div class="grid">%s</div>' % "".join(tile(x) for x in xs))
    page = PAGE % {"title": "Your closet", "sub": html.escape(summary(cl)), "min": 150, "body": "\n".join(body),
                   "foot": "Made with the Personal Stylist skill"}
    path = save("closet.html", page, a.out)
    print(row("PAGE", tilde(path)))
    print(row("OPEN IT", "open \"%s\"   (Windows: start \"\" \"%s\")" % (path, path)))


def cmd_page(a):
    imgs = [os.path.abspath(os.path.expanduser(x)) for x in a.images]
    for x in imgs:
        if not os.path.exists(x):
            die("Can't find %s." % x)
    labels = [x.strip() for x in a.labels.split(",")] if a.labels else []

    def auto(i, x):
        # tryon-3.png is outfit 3, whatever order the pictures come in.
        m = re.search(r"(?:tryon|look|after)[-_ ]?(\d+)", os.path.basename(x).lower())
        if i == 0 and not m:
            return "You"
        return "Outfit %s" % m.group(1) if m else "Picture %d" % i
    while len(labels) < len(imgs):
        labels.append(auto(len(labels), imgs[len(labels)]))
    captions = [x.strip() for x in a.captions.split("|")] if a.captions else []
    out = os.path.abspath(a.file) if a.file else os.path.join(os.path.dirname(imgs[-1]), "try-on.html")
    base = os.path.dirname(out)
    cards = []
    for i, x in enumerate(imgs):
        cap = html.escape(labels[i])
        if i < len(captions) and captions[i]:
            cap += "<span>%s</span>" % html.escape(captions[i])
        cards.append('<figure><img src="%s" alt="%s"><figcaption>%s</figcaption></figure>'
                     % (html.escape(os.path.relpath(x, base)), html.escape(labels[i]), cap))
    page = PAGE % {"title": html.escape(a.title or "You, in your outfits"),
                   "sub": html.escape(a.sub or nice_date(date.today())), "min": 260 if len(imgs) <= 3 else 210,
                   "body": '<div class="grid">%s</div>' % "\n".join(cards),
                   "foot": "Made with the Personal Stylist skill · the pictures are AI edits of the same photo, "
                           "so judge the outfit, not the pixels"}
    os.makedirs(base, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(row("PAGE", tilde(out)))
    print(row("SHOWS", ", ".join(labels[:len(imgs)])))
    print(row("OPEN IT", "open \"%s\"   (Windows: start \"\" \"%s\")" % (out, out)))


# ---------------------------------------------------------------- try-on

TRYON_KEEP = ("Keep everything else exactly the same: the same person, face, hair, skin tone, body shape and "
              "size, height, pose, hands, background, lighting and camera angle, and the same framing and shape "
              "as image 1, full length from head to feet with nothing cropped. Only the clothes change. They "
              "fit this person's real body the way these exact pieces would, with real fabric texture, natural "
              "folds and the true colours and patterns from the photos. Don't slim, lengthen or reshape the body, "
              "don't change the face, and don't add anything that isn't listed. It should look like a real, "
              "unfiltered photo of the same person wearing these clothes.")
ORDER = ["dress", "top", "bottom", "outer", "shoes", "bag"]


def tryon_one(o, photo, n):
    """The reference images in order (their photo first) and the picture prompt for one outfit."""
    nums, names, parts = {}, {}, []
    for slot in ORDER:
        x = o.get(slot)
        if not x:
            continue
        p = x.get("photo")
        has = bool(p and os.path.exists(p))
        if has and p not in nums and len(nums) < 7:
            nums[p] = len(nums) + 2
            names[p] = []
        if has and p in nums:
            names[p].append(x["name"])
            ref = "the %s from image %d%s" % (x["name"], nums[p], " (%s)" % x["where"] if x.get("where") else "")
        else:
            ref = with_article(dict(x, name=full_name(x)))
        if slot == "outer":
            ref += ", worn open"
        elif slot == "bag":
            ref = "carrying " + ref
        parts.append(ref)
    refs = ["1  you: %s" % (tilde(photo) if photo else "their full-length photo")]
    for p, k in sorted(nums.items(), key=lambda kv: kv[1]):
        refs.append("%d  %s: %s" % (k, and_list(names[p]), tilde(p)))
    say = "Dress the person in image 1 in this outfit: %s." % "; ".join(parts)
    tuck = [t for t in o.get("tips", []) if t.startswith("Tuck")]
    if tuck:
        say += " " + tuck[0].replace("Tuck the front", "The front").replace(" in, so the waist shows.",
                                                                            " is tucked in.")
    return refs, say + " " + TRYON_KEEP, "tryon-%d" % n


def full_name(x):
    """The name with the colour and pattern in it, for a prompt with no photo: "denim jacket" in mid wash
    denim becomes "mid wash denim jacket"."""
    name = x["name"]
    words = set(norm(name).split())
    extra = [w for w in norm(x.get("colour", "")).split() if w not in words]
    pat = x.get("pattern", "solid")
    if pat != "solid" and not any(w.startswith(pat[:4]) for w in words):
        extra.append({"stripe": "striped", "check": "checked", "dots": "polka dot"}.get(pat, pat))
    return (" ".join(extra) + " " + name).strip() if extra else name


def cmd_tryon(a):
    cl = load_closet(a.out)
    byid = {x["id"]: x for x in cl["items"]}
    looks = []
    if a.items:
        xs = find(cl, a.items)
        o = {}
        for x in xs:
            slot = {"outerwear": "outer"}.get(x["type"], x["type"])
            if slot not in ORDER:
                die("%s is a %s: try-on takes clothes, shoes and a bag." % (x["name"], x["type"]))
            if slot in o:
                die("Two %ss in one outfit (%s and %s): pick one." % (x["type"], o[slot]["name"], x["name"]))
            o[slot] = x
        if o.get("dress") and (o.get("top") or o.get("bottom")):
            die("A dress and a top or bottom together: pick one way.")
        looks.append((1, o))
    else:
        last = load("outfits.json", a.out)
        if not last or not last.get("outfits"):
            die("No outfits yet. Run closet.py outfits first, or pass --items t1,b2,s1.")
        want = [int(x) for x in re.split(r"[,\s]+", a.outfit or "1") if x.strip().isdigit()]
        for n in want:
            rec = next((x for x in last["outfits"] if x["n"] == n), None)
            if not rec:
                die("There's no outfit %d. The last run made %d." % (n, len(last["outfits"])))
            o = {"tips": rec.get("tips", [])}
            for i in rec["ids"] + ([rec["bag"]] if rec.get("bag") else []):
                x = byid.get(i)
                if x:
                    o[{"outerwear": "outer"}.get(x["type"], x["type"])] = x
            looks.append((n, o))
    if len(looks) > 4:
        die("Four outfits at a time at most.")
    photo = os.path.abspath(os.path.expanduser(a.photo)) if a.photo else ""
    if photo and not os.path.exists(photo):
        die("Can't find the photo %s." % photo)
    out = []
    for n, o in looks:
        refs, prompt, name = tryon_one(o, photo, n)
        out += ["" if out else None, row("TRY-ON", "Outfit %d · %s" % (n, line_of(o, ids=False)))]
        out += [row("IMAGES" if i == 0 else "", r) for i, r in enumerate(refs)]
        nophoto = [o[s]["name"] for s in ORDER if o.get(s) and not (o[s].get("photo") and os.path.exists(o[s]["photo"]))]
        if nophoto:
            out.append(row("", "(no photo of the %s, so the prompt describes %s)"
                           % (and_list(nophoto), "it" if len(nophoto) == 1 else "them")))
        out += [row("SAVE AS", "%s.jpg (or the .png or .webp the app gives you)" % name), "PICTURE PROMPT", prompt]
    print("\n".join(x for x in out if x is not None))


# ---------------------------------------------------------------- the missing piece

def load_staples():
    with open(os.path.join(HERE, "staples.json"), encoding="utf-8") as f:
        return json.load(f)["staples"]


def owns_like(items, cand):
    """Do they already own something that does the same job?"""
    ck = cand["kind"]
    for x in items:
        if x["type"] != cand["type"] or not any(has_word(norm(w), norm(x["name"])) for w in ck):
            continue
        a, b = x["c"], cand["c"]
        if a["key"] == b["key"]:
            return x
        if a["hue"] is None and b["hue"] is None and abs(a["L"] - b["L"]) <= 15:
            return x
        if a["hue"] is not None and b["hue"] is not None and hue_gap(a["hue"], b["hue"]) <= 20:
            return x
    return None


SCENES = [(23, False, "warm"), (17, False, "mild"), (14, True, "rainy"), (5, False, "cold")]
TOP_K = 8


def best_by_core(items, occ, wx, must=None):
    best = {}
    for r in enumerate_outfits(items, occ, wx, must):
        if r[0] < WORKS:
            continue
        k = core_of(r[1])
        if k not in best or r[0] > best[k][0]:
            best[k] = r
    return best


def quality(best, k=TOP_K):
    return sum(sorted((r[0] for r in best.values()), reverse=True)[:k])


def with_article(x):
    n = norm(x["name"])
    if x["type"] == "shoes" or any(n.endswith(w) for w in ("jeans", "trousers", "chinos", "shorts", "pants",
                                                           "leggings", "joggers")):
        return "a pair of " + x["name"]
    return article(x["name"])


def cmd_missing(a):
    cl = load_closet(a.out)
    items = [x for x in owned(cl) if x["type"] in ("top", "bottom", "dress", "shoes", "outerwear")]
    if len(items) < 5:
        die("Add more of the closet first (at least 5 pieces of clothes and shoes; 12 or more is better).")
    occs = []
    for x in re.split(r"[,;]", a.for_ or "casual, smart casual"):
        if x.strip() and pick_occasion(x) not in occs:
            occs.append(pick_occasion(x))
    if a.weather:
        w1 = parse_weather(a.weather)
        scenes = [(w1, w1["band"] + (", rainy" if w1["rain"] else ""))]
    else:
        scenes = [(weather_at(c, r), label) for c, r, label in SCENES]
    top_outer = max([x["warmth"] for x in items if x["type"] == "outerwear"] or [0])
    for wx, _ in scenes:
        wx["max_outer"] = top_outer
    wears = cl.get("wears") or ""
    cands = []
    for n, st in enumerate(load_staples()):
        if st.get("wears", "any") != "any" and wears not in ("both", st["wears"]):
            continue
        x = {"id": "x%d" % n, "name": st["name"], "type": st["type"], "colour": st["colour"],
             "pattern": st.get("pattern", "solid"), "fit": st.get("fit", "regular"), "formality": st["formality"],
             "warmth": st["warmth"], "tags": st.get("tags", []), "kind": st["kind"], "search": st["search"]}
        prep(x)
        if not owns_like(items, x):
            cands.append(x)
    base = {}
    for occ in occs:
        for wx, label in scenes:
            base[(occ, label)] = best_by_core(items, occ, wx)
    results = []
    for x in cands:
        pool = items + [x]
        gain, by_scene, outfits, pairs, mine = 0.0, {}, set(), set(), []
        for occ in occs:
            for wx, label in scenes:
                b = base[(occ, label)]
                new = best_by_core(pool, occ, wx, must=x)
                if not new:
                    continue
                merged = dict(b)
                for k, r in new.items():
                    if k not in merged or r[0] > merged[k][0]:
                        merged[k] = r
                g = quality(merged) - quality(b)
                gain += g
                by_scene[(occ, label)] = g
                for k, r in new.items():
                    o = r[1]
                    outfits.add(k + ((o["shoes"]["id"],) if o.get("shoes") else ()))
                    pairs.update(p["id"] for p in pieces_of(o) if p is not x)
                    mine.append((r[0], o, occ, label))
        if outfits:
            results.append((round(gain, 3), len(pairs), x, by_scene, outfits, pairs, mine))
    if not results:
        die("Nothing on the list of staples adds outfits to this closet. It may already have them all.", 3)
    results.sort(key=lambda r: (-r[0], -r[1]))
    gain, _, x, by_scene, outfits, pairs, mine = results[0]
    out = [row("MISSING PIECE", cap(with_article(x)))]
    why = "Goes with %d of your %d clothes and shoes and makes %d new outfits." % (len(pairs), len(items),
                                                                                 len(outfits))
    best_scene = max(by_scene, key=by_scene.get) if by_scene else None
    if best_scene and by_scene[best_scene] > 0:
        occ, label = best_scene
        why += " It helps most with %s on %s days." % (OCCASION_LABEL[occ], label) if len(scenes) > 1 else \
            " It helps most with %s." % OCCASION_LABEL[occ]
    out.append(row("WHY", why))
    seen, shown, picks = set(), 0, []
    order = sorted(by_scene, key=lambda k: -by_scene[k])
    ranked = sorted(mine, key=lambda r: -r[0])
    for sc in order + [None]:
        for score, o, occ, label in ranked:
            if (sc is not None and (occ, label) != sc) or core_of(o) in seen:
                continue
            seen.add(core_of(o))
            picks.append((o, occ, label))
            break
        if len(picks) == 3:
            break
    for score, o, occ, label in ranked:
        if len(picks) >= 3:
            break
        if core_of(o) not in seen:
            seen.add(core_of(o))
            picks.append((o, occ, label))
    for o, occ, label in picks:
        shown += 1
        when = OCCASION_LABEL[occ] + ("" if len(scenes) == 1 else ", %s day" % label)
        out.append(row("WEAR IT" if shown == 1 else "", "%d  %s  (%s)" % (shown, line_of(o, ids=False), when)))
    runners = ["%s (goes with %d)" % (r[2]["name"], r[1]) for r in results[1:3]]
    if runners:
        out.append(row("RUNNERS-UP", " · ".join(runners)))
    prefix = {"womenswear": "women's ", "menswear": "men's "}.get(wears, "")
    out.append(row("SEARCH", prefix + x["search"]))
    if not wears:
        out.append(row("NOTE", "wears isn't set, so only unisex pieces were weighed. Set it with "
                       "closet.py add --wears womenswear (or menswear, or both)."))
    said = a.for_.strip() if a.for_ else and_list([OCCASION_LABEL[o] for o in occs])
    out.append(row("JUDGED FOR", "%s · %s" % (said,
                                             "warm, mild, rainy and cold days" if len(scenes) > 1 else scenes[0][0]["label"])))
    rec = {"made": date.today().isoformat(), "piece": x["name"], "type": x["type"], "colour": x["colour"],
           "goes_with": len(pairs), "new_outfits": len(outfits), "search": prefix + x["search"],
           "runners_up": [r[2]["name"] for r in results[1:3]]}
    path = save("missing-piece.json", json.dumps(rec, indent=2) + "\n", a.out)
    out.append(row("SAVED", tilde(path)))
    print("\n".join(out))


def plural(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def article(name):
    return ("an " if name[:1].lower() in "aeiou" else "a ") + name


# ---------------------------------------------------------------- weather and the suitcase

UA = {"User-Agent": "personal-stylist-skill/1.0 (+https://github.com/maverickmaltin/personal-stylist-skill)"}
PLUGS = {"US": "A/B", "CA": "A/B", "MX": "A/B", "PR": "A/B", "JM": "A/B", "BS": "A/B", "DO": "A/B", "CR": "A/B",
         "CO": "A/B", "JP": "A/B", "TW": "A/B", "PH": "A/B/C", "TH": "A/B/C/O", "VN": "A/C", "PE": "A/C",
         "GB": "G", "IE": "G", "MT": "G", "CY": "G", "HK": "G", "SG": "G", "MY": "G", "AE": "G", "KE": "G",
         "QA": "G", "AU": "I", "NZ": "I", "AR": "I (C works too)", "CN": "A/C/I", "IN": "C/D/M",
         "ZA": "M/N (C works too)", "BR": "N (C works too)", "CL": "C/L", "IL": "H (C works too)", "CH": "J (C works too)",
         "IT": "L/F (C works too)", "DK": "K/F (C works too)", "FR": "E (C works too)", "BE": "E (C works too)",
         "PL": "E (C works too)", "CZ": "E (C works too)", "SK": "E (C works too)", "MA": "E (C works too)",
         "MC": "E/F (C works too)", "DE": "F (C works too)", "ES": "F (C works too)", "PT": "F (C works too)",
         "NL": "F (C works too)", "AT": "F (C works too)", "GR": "F (C works too)", "SE": "F (C works too)",
         "NO": "F (C works too)", "FI": "F (C works too)", "IS": "F (C works too)", "HR": "F (C works too)",
         "HU": "F (C works too)", "RO": "F (C works too)", "BG": "F (C works too)", "SI": "F (C works too)",
         "EE": "F (C works too)", "LV": "F (C works too)", "LT": "F (C works too)", "LU": "F (C works too)",
         "TR": "F (C works too)", "EG": "F (C works too)", "ID": "F (C works too)", "KR": "F (C works too)",
         "RS": "F (C works too)"}
COUNTRY_HINT = {"uk": "gb", "england": "gb", "scotland": "gb", "wales": "gb", "britain": "gb", "usa": "us",
                "america": "us", "uae": "ae"}


def fetch_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def geocode(city):
    parts = [p.strip() for p in city.split(",") if p.strip()]
    if not parts:
        die("Which city?")
    q = urllib.parse.urlencode({"name": parts[0], "count": 10, "language": "en", "format": "json"})
    res = fetch_json("https://geocoding-api.open-meteo.com/v1/search?" + q).get("results") or []
    if not res:
        die("I can't find a place called '%s'. Try the nearest city, or add the country: \"Portland, Maine\"." % city)
    if len(parts) > 1:
        hints = [COUNTRY_HINT.get(w, w) for w in norm(" ".join(parts[1:])).split()]
        for r in res:
            hay = norm(" ".join(str(r.get(k, "")) for k in ("country", "country_code", "admin1", "admin2")))
            if any(has_word(h, hay) for h in hints):
                return r
    return res[0]


def shift_year(d, years):
    try:
        return d.replace(year=d.year - years)
    except ValueError:
        return d.replace(year=d.year - years, day=28)


def trip_weather(city, start, end):
    place = geocode(city)
    lat, lon = place["latitude"], place["longitude"]
    today = date.today()
    days = (end - start).days + 1
    common = {"latitude": lat, "longitude": lon, "timezone": "auto"}
    if start >= today - timedelta(days=1) and end <= today + timedelta(days=15):
        q = dict(common, daily="temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
                 start_date=start.isoformat(), end_date=end.isoformat())
        d = fetch_json("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(q))["daily"]
        hi, lo = d["temperature_2m_max"], d["temperature_2m_min"]
        mm, pp = d.get("precipitation_sum") or [0] * days, d.get("precipitation_probability_max") or [0] * days
        rain = [((m or 0) >= 1.0) or ((p or 0) >= 50) for m, p in zip(mm, pp)]
        source = "the forecast"
    else:
        his, los, wet = [], [], []
        for y in (1, 2, 3):
            s2, e2 = shift_year(start, y), shift_year(end, y)
            if e2 >= today - timedelta(days=6):
                continue
            q = dict(common, daily="temperature_2m_max,temperature_2m_min,precipitation_sum",
                     start_date=s2.isoformat(), end_date=e2.isoformat())
            d = fetch_json("https://archive-api.open-meteo.com/v1/archive?" + urllib.parse.urlencode(q))["daily"]
            his.append(d["temperature_2m_max"])
            los.append(d["temperature_2m_min"])
            wet.append([(m or 0) >= 1.0 for m in d.get("precipitation_sum") or []])
        if not his:
            die("No past weather for those dates yet. Pass the weather by hand: --high 24 --low 15 --rain-days 1.", 2)

        def avg(rows, i):
            vals = [r[i] for r in rows if i < len(r) and r[i] is not None]
            return sum(vals) / len(vals) if vals else None
        hi = [avg(his, i) for i in range(days)]
        lo = [avg(los, i) for i in range(days)]
        rain = [sum(1 for r in wet if i < len(r) and r[i]) * 2 >= len(wet) for i in range(days)]
        source = "typical for these dates (the last %d years; the forecast only goes 16 days out)" % len(his)
    hi = [h if h is not None else (sum(x for x in hi if x is not None) / max(1, len([x for x in hi if x is not None])))
          for h in hi]
    lo = [l if l is not None else (sum(x for x in lo if x is not None) / max(1, len([x for x in lo if x is not None])))
          for l in lo]
    name = ", ".join(x for x in (place.get("name"), place.get("country")) if x)
    return {"place": name, "country_code": place.get("country_code", ""), "from": start.isoformat(),
            "to": end.isoformat(), "highs": [round(h, 1) for h in hi], "lows": [round(l, 1) for l in lo],
            "rain": rain, "source": source, "city": city}


def weather_lines(w):
    start, end = date.fromisoformat(w["from"]), date.fromisoformat(w["to"])
    days = len(w["highs"])
    out = [row("WEATHER", "%s · %s to %s (%d day%s)" % (w["place"], nice_date(start, False), nice_date(end),
                                                         days, "" if days == 1 else "s"))]
    if w.get("source"):
        out.append(row("SOURCE", w["source"] + " · Open-Meteo.com"))
    hi, lo = w["highs"], w["lows"]
    wet = sum(1 for r in w["rain"] if r)
    if not wet:
        rain = "usually dry" if "typical" in w.get("source", "") else "no rain forecast"
    else:
        rain = "rain on %s%d of %d days" % ("about " if "typical" in w.get("source", "") else "", wet, days)
    out.append(row("DAYS", "highs %s · lows %s · %s" % (span(hi), span(lo), rain)))
    plug = PLUGS.get(w.get("country_code", "").upper())
    if plug:
        out.append(row("PLUGS", "type %s: bring an adapter if yours are different" % plug))
    elif w.get("country_code"):
        out.append(row("PLUGS", "look up the plug type for %s before you go" % w["place"].split(", ")[-1]))
    return out


def span(vals):
    a, b = min(vals), max(vals)
    if round(a) == round(b):
        return temp(a)
    return "%d-%d°C (%d-%d°F)" % (round(a), round(b), round(a * 9 / 5 + 32), round(b * 9 / 5 + 32))


def parse_day(s, what):
    try:
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        die("%s should be a date like 2027-06-12." % what)


def get_trip(a, need_dates=True):
    if a.city:
        if not (a.from_ and (a.to or a.days)):
            die("With --city, give --from and --to (or --from and --days).")
        start = parse_day(a.from_, "--from")
        end = parse_day(a.to, "--to") if a.to else start + timedelta(days=a.days - 1)
        if end < start:
            die("--to is before --from.")
        if (end - start).days > 29:
            die("That's more than 30 days. Pack for the first 2 weeks: with laundry it repeats.")
        saved = load("weather.json", a.out)
        if saved and saved.get("city") == a.city and saved.get("from") == start.isoformat() and \
                saved.get("to") == end.isoformat() and saved.get("made") == date.today().isoformat():
            return saved
        try:
            w = trip_weather(a.city, start, end)
        except (OSError, ValueError, KeyError) as e:
            die("Couldn't reach the weather service (Open-Meteo): %s. Look up the forecast, then run this again "
                "with --high, --low and --rain-days instead of --city." % e, 2)
        w["made"] = date.today().isoformat()
        save("weather.json", json.dumps(w, indent=2) + "\n", a.out)
        return w
    days = a.days or 0
    if a.from_ and a.to:
        days = (parse_day(a.to, "--to") - parse_day(a.from_, "--from")).days + 1
    if not days:
        die("How many days? Give --days, or --from and --to.")
    if a.high is not None:
        hi = a.high
        lo = a.low if a.low is not None else hi - 8
        wet = max(0, min(days, a.rain_days or 0))
        rain = [i < wet for i in range(days)]
    elif a.weather:
        wx = parse_weather(a.weather)
        hi, lo = wx["c"], wx["c"] - 7
        rain = [wx["rain"] or wx["snow"]] * days
    else:
        die("What's the weather? Give --city with dates, or --high and --low (and --rain-days), or --weather \"hot\".")
    start = parse_day(a.from_, "--from") if a.from_ else date.today()
    return {"place": a.where or "your trip", "country_code": "", "from": start.isoformat(),
            "to": (start + timedelta(days=days - 1)).isoformat(), "highs": [hi] * days, "lows": [lo] * days,
            "rain": rain, "source": "", "city": ""}


def cmd_weather(a):
    w = get_trip(a)
    print("\n".join(weather_lines(w)))


PLAN_WORDS = {
    "dinner": ["dinners", "restaurant", "restaurants"],
    "nice dinner": ["nice dinners", "fancy dinner", "fancy dinners", "work dinner", "work dinners", "client dinner",
                    "client dinners", "anniversary", "anniversary dinner", "nice restaurant", "fancy restaurant",
                    "dinner out", "dinners out", "nice meal"],
    "night": ["night out", "nights out", "party", "parties", "bar", "bars", "club", "clubs", "clubbing", "drinks",
              "concert", "concerts", "show", "shows"],
    "meeting": ["meetings", "conference", "work day", "work days", "workday", "workdays", "client",
                "presentation", "office", "business"],
    "beach": ["beaches", "pool", "swim", "swimming", "lake", "beach day", "beach days"],
    "hike": ["hikes", "hiking", "trek", "trail"],
    "gym": ["workout", "workouts", "run", "runs", "running", "yoga"],
    "wedding": ["weddings"],
    "formal": ["gala", "black tie", "ball", "opera"],
    "walking": ["walk", "walks", "sightseeing", "exploring", "explore", "city"],
}
NUMBER_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
                "couple": 2, "few": 3}


def parse_plans(text):
    counts = {k: 0 for k in PLAN_WORDS}
    unknown = []
    for chunk in re.split(r"[,;+&]| and ", norm(text or "")):
        chunk = chunk.strip()
        if not chunk:
            continue
        key = best_match(chunk, PLAN_WORDS)
        if not key:
            unknown.append(chunk)
            continue
        m = re.search(r"\b(\d+)\b", chunk)
        n = int(m.group(1)) if m else next((v for w, v in NUMBER_WORDS.items() if has_word(w, chunk)), 1)
        counts[key] += n
    return counts, unknown


def cmd_pack(a):
    w = get_trip(a)
    days = len(w["highs"])
    plans, unknown = parse_plans(a.plans)
    cl = load_closet(a.out)
    items = owned(cl)
    start = date.fromisoformat(w["from"])
    out = weather_lines(w)
    eve_c = sum(l + 0.35 * (h - l) for h, l in zip(w["highs"], w["lows"])) / days
    slots = []
    meetings = min(days, plans["meeting"])
    for i in range(days):
        occ = "business" if i < meetings else ("work" if a.work else "casual")
        slots.append({"kind": "day", "i": i, "occ": occ, "wx": weather_at(w["highs"][i], w["rain"][i])})
    n_din = plans["dinner"] + plans["nice dinner"]
    for k in range(n_din):
        slots.append({"kind": "Dinner" + (" %d" % (k + 1) if n_din > 1 else ""),
                      "occ": "smart" if k < plans["nice dinner"] else "smart-casual", "wx": weather_at(eve_c)})
    for k in range(plans["night"]):
        slots.append({"kind": "Night out %d" % (k + 1), "occ": "going-out", "wx": weather_at(eve_c)})
    if plans["wedding"]:
        slots.append({"kind": "The wedding", "occ": "wedding", "wx": weather_at(sum(w["highs"]) / days)})
    if plans["formal"]:
        slots.append({"kind": "The formal night", "occ": "formal", "wx": weather_at(eve_c)})
    for k in range(min(2, plans["hike"] + plans["gym"])):
        slots.append({"kind": "Hike" if plans["hike"] else "Workout", "occ": "active",
                      "wx": weather_at(sum(w["highs"]) / days)})
    max_outer = max([x["warmth"] for x in items if x["type"] == "outerwear"] or [0])
    for s in slots:
        s["wx"]["max_outer"] = max_outer
    evenings = [s for s in slots if s["kind"] != "day"]
    clothes = [x for x in items if x["type"] in ("top", "bottom", "dress", "shoes", "outerwear")]
    cold_or_wet = any(s["wx"]["band"] in ("freezing", "cold", "cool", "mild") or s["wx"]["rain"] for s in slots)
    budget = {"top": min(8, max(3, math.ceil(days * (0.6 if a.carry_on else 0.8)) + 1)),
              "bottom": 2 if days <= 3 else (3 if days <= 8 else 4),
              "shoes": 2 if a.carry_on else 3,
              # In the cold the coat is worn on the plane, so there's room for a blazer or cardigan too.
              "outerwear": ((1 if a.carry_on else 2) + (1 if any(coat_weather(s["wx"]) for s in slots) else 0))
              if cold_or_wet else 0,
              "dress": min(2, len(evenings))}
    if a.laundry:
        budget["top"] = min(budget["top"], 5)
    if a.carry_on:
        budget["bottom"] = max(2, budget["bottom"] - 1)
    md = ["# Suitcase: %s" % w["place"], "", "%s to %s · %d days" % (nice_date(start, False),
                                                                    nice_date(date.fromisoformat(w["to"])), days), ""]
    if len(clothes) < 6:
        out += generic_pack(days, budget, slots, plans, a)
        print("\n".join(out))
        return
    min_tops = min(budget["top"], math.ceil(days * 0.6) + (0 if a.carry_on else 1))
    capsule, notes = plan_capsule(clothes, slots, budget, plans["walking"] > 0, min_tops)
    plan, extra = assign(capsule, clothes, slots, plans["walking"] > 0)
    for x in extra:
        if x not in capsule:
            capsule.append(x)
    # Only pack what the plan wears: a piece that rides along unworn is weight for nothing.
    worn = {p["id"] for s, o in plan if o for p in pieces_of(o)}
    capsule = [x for x in capsule if x["id"] in worn]
    packed = [x for x in capsule]
    wear = plane_pieces(capsule)
    outfits_n = len({tuple(sorted(p["id"] for p in pieces_of(o))) for s, o in plan if o})
    out.append(row("PACK", "%d pieces of clothing and shoes, %d outfits" % (len(packed), outfits_n)))
    for t in ("top", "bottom", "dress", "outerwear", "shoes"):
        xs = [x for x in packed if x["type"] == t]
        if xs:
            out.append(row("%s (%d)" % (HEADING[t], len(xs)), " · ".join(describe(x) for x in xs)))
            md.append("**%s**" % HEADING[t].title())
            md += ["- [ ] %s" % x["name"] for x in xs]
            md.append("")
    swim = [x for x in items if x["type"] == "swim"][:2] if plans["beach"] else []
    if swim:
        out.append(row("SWIM (%d)" % len(swim), " · ".join(describe(x) for x in swim)))
        md += ["**Swim**"] + ["- [ ] %s" % x["name"] for x in swim] + [""]
    bags = pack_bags([x for x in items if x["type"] == "bag"], plan, plans)
    if bags:
        out.append(row("BAGS", " · ".join("%s (%s)" % (describe(g), why) for g, why in bags)))
        md += ["**Bags**"] + ["- [ ] %s" % g["name"] for g, _ in bags] + [""]
    if wear:
        out.append(row("WEAR ON PLANE", " · ".join(describe(x) for x in wear) + " (the bulkiest, so they're not in the case)"))
    out.append("")
    md += ["## Day by day", ""]
    for s, o in plan:
        if s["kind"] == "day":
            d = start + timedelta(days=s["i"])
            label = "Day %d · %s · %s%s" % (s["i"] + 1, nice_date(d, False), temp(w["highs"][s["i"]]),
                                            ", rain" if w["rain"][s["i"]] else "")
            if s["occ"] == "business":
                label += " · meeting"
        else:
            label = s["kind"]
        text = line_of(o, ids=False) if o else "nothing in the closet works for this: you'll need something"
        if o and o.get("tips"):
            text += "  (%s)" % "; ".join(t.rstrip(".").replace(", so the waist shows", "") for t in o["tips"]).lower()
        out.append(row("DAY BY DAY" if s is plan[0][0] else "", "%s: %s" % (label, text)))
        md.append("- **%s:** %s" % (label, text))
    out.append("")
    if plans["beach"]:
        cover = next((x for x in capsule if (x["type"] == "top" and x["warmth"] == 1 and x["fit"] != "fitted")
                      or (x["type"] == "dress" and x["warmth"] == 1)), None)
        if swim and cover:
            out.append(row("BEACH", "%s, with the %s as a cover-up" % (and_list([x["name"] for x in swim]), cover["name"])))
        elif not swim:
            notes.append("No swimwear in the closet: pack a swimsuit.")
    extras = extras_for(w, days, plans, capsule, a)
    out.append(row("EXTRAS", " · ".join(extras)))
    md += ["", "## Also pack", ""] + ["- [ ] %s" % e for e in extras]
    if a.carry_on:
        case = [x for x in packed if x not in wear]
        shoes_in = [x for x in case if x["type"] == "shoes"]
        n = len(case) - len(shoes_in)
        verdict = "fits, rolled" if n <= 14 and len(shoes_in) <= 2 else "tight: drop a top or a pair of shoes"
        out.append(row("CARRY-ON", "%d pieces and %d pair%s of shoes in the case: %s" % (
            n, len(shoes_in), "" if len(shoes_in) == 1 else "s", verdict)))
        out.append(row("LIQUIDS", "check your airport's rule: most still want 100 ml (3.4 oz) bottles in one clear bag"))
    wet_days = sum(1 for r in w["rain"] if r)
    layers = [x for x in packed if x["type"] == "outerwear"]
    if wet_days and layers and not any(waterproof(x) for x in layers):
        warmest = max(layers, key=lambda x: (x["warmth"], is_coat(x)))
        notes.append("Nothing you're packing is waterproof: on the rainy days wear the %s and take the umbrella."
                     % warmest["name"])
    if min(w["lows"]) <= 8 and layers:
        warmest = max(layers, key=lambda x: (x["warmth"], is_coat(x)))
        notes.append("Evenings get down to %s: take the %s when you go out at night."
                     % (temp(min(w["lows"])), warmest["name"]))
    for n2 in notes:
        out.append(row("NOTE", n2))
    if unknown:
        out.append(row("ALSO", "%s: packed for with the day outfits" % and_list(unknown)))
    path = save("suitcase.md", "\n".join(md) + "\n", a.out)
    out.append(row("SAVED", "%s (a checklist)" % tilde(path)))
    print("\n".join(out))


def spec_key(s):
    return (s["occ"], s["wx"]["band"], s["wx"]["rain"])


def plan_capsule(clothes, slots, budget, walking, min_tops=0):
    specs = {}
    for s in slots:
        k = spec_key(s)
        specs.setdefault(k, {"occ": s["occ"], "wx": s["wx"], "need": 0})["need"] += 1
    notes, capsule = [], []

    def works(pool, spec, must=None):
        return [r for r in enumerate_outfits(pool, spec["occ"], spec["wx"], must) if r[0] >= WORKS]

    def comfy(r):
        sh = r[1].get("shoes")
        return r[0] + (0.6 if walking and sh and kind(sh, "sneakers", "sneaker", "trainers") else 0)
    order = sorted(specs.values(), key=lambda s: -s["need"])
    cold_trip = any(sp["wx"]["band"] in ("cold", "freezing") for sp in specs.values())
    for spec in order:
        if works(capsule, spec):
            continue
        res = works(clothes, spec)
        if not res:
            notes.append("Nothing in the closet works for %s in %s." % (OCCASION_LABEL[spec["occ"]], spec["wx"]["label"]))
            continue
        best = max(res, key=lambda r: comfy(r) + 0.8 * sum(1 for x in pieces_of(r[1]) if x in capsule))
        for x in pieces_of(best[1]):
            if x not in capsule:
                capsule.append(x)
    # Then fill the space left with whatever makes the trip's outfits better and more varied, most first.
    base = {k: best_by_core(capsule, sp["occ"], sp["wx"]) for k, sp in specs.items()}
    while True:
        best, gain = None, 0.05
        for x in clothes:
            if x in capsule or x["type"] not in budget:
                continue
            if sum(1 for y in capsule if y["type"] == x["type"]) >= budget[x["type"]]:
                continue
            g = 0.0
            for k, sp in specs.items():
                new = best_by_core(capsule + [x], sp["occ"], sp["wx"], must=x)
                if not new:
                    continue
                merged = dict(base[k])
                for ck, r in new.items():
                    if ck not in merged or r[0] > merged[ck][0]:
                        merged[ck] = r
                g += quality(merged, sp["need"] + 1) - quality(base[k], sp["need"] + 1)
            if walking and x["type"] == "shoes" and kind(x, "sneakers", "sneaker", "trainers"):
                g += 0.5
            if x["type"] == "top" and sum(1 for y in capsule if y["type"] == "top") < min_tops and g >= 0:
                g += 1.0
            if cold_trip and x["type"] == "top" and x["warmth"] >= 3 and g >= 0 and \
                    not any(y["type"] == "top" and y["warmth"] >= 3 for y in capsule):
                g += 0.8
            if g > gain:
                best, gain = x, g
        if not best:
            break
        capsule.append(best)
        base = {k: best_by_core(capsule, sp["occ"], sp["wx"]) for k, sp in specs.items()}
    return capsule, notes


def assign(capsule, clothes, slots, walking=False):
    """One outfit per slot. The evenings and events pick first (they need the dressier pieces), then the days,
    spreading the wear across everything packed so nothing rides along unworn."""
    plan, extra, done, recent, uses = {}, [], set(), [], {}
    order = sorted(range(len(slots)), key=lambda i: (slots[i]["kind"] == "day", i))
    for i in order:
        s = slots[i]
        pool = capsule + extra
        res = [r for r in enumerate_outfits(pool, s["occ"], s["wx"]) if r[0] >= WORKS]
        if not res:
            res = [r for r in enumerate_outfits(clothes, s["occ"], s["wx"]) if r[0] >= WORKS]
            if res:
                best = max(res, key=lambda r: r[0] + 0.8 * sum(1 for x in pieces_of(r[1]) if x in pool))
                for x in pieces_of(best[1]):
                    if x not in pool:
                        extra.append(x)
                res = [best]
        if not res:
            plan[i] = (s, None)
            continue

        def adj(r):
            o = r[1]
            ids = tuple(sorted(x["id"] for x in pieces_of(o)))
            v = r[0] - (3 if ids in done else 0)
            for x in pieces_of(o):
                if x["type"] in ("shoes", "outerwear"):
                    continue
                n = uses.get(x["id"], 0)
                v += 0.25 if n == 0 else -0.45 * n
            body = o.get("top") or o.get("dress")
            if s["kind"] == "day" and body and body["id"] in recent[-1:]:
                v -= 0.6
            sh = o.get("shoes")
            if walking and s["kind"] == "day" and sh and not s["wx"]["rain"] and \
                    kind(sh, "sneakers", "sneaker", "trainers", "running shoes", "walking shoes"):
                v += 0.4
            return v
        pick = max(res, key=adj)
        o = dict(pick[1])
        o["tips"] = [t for t in pick[3] if t.startswith(("Add tights", "Tuck"))]
        done.add(tuple(sorted(x["id"] for x in pieces_of(o))))
        for x in pieces_of(o):
            uses[x["id"]] = uses.get(x["id"], 0) + 1
        body = o.get("top") or o.get("dress")
        if s["kind"] == "day" and body:
            recent.append(body["id"])
        plan[i] = (s, o)
    return [plan[i] for i in range(len(slots))], extra


def pack_bags(bags, plan, plans):
    """One bag for the days (a crossbody or tote you can carry all day), and a smaller, dressier one if the
    evenings need it and the day bag is too casual."""
    if not bags:
        return []
    days = [o for s, o in plan if o and s["kind"] == "day"]
    evenings = [o for s, o in plan if o and s["kind"] != "day"]

    def fit(g, outfits):
        v = 0.0
        for o in outfits:
            base, _ = colour_story(pieces_of(o))
            with_bag, _ = colour_story(pieces_of(o) + [g])
            v += 0.5 + (with_bag - base) + (0.3 if g["c"]["hue"] is None else 0)
        return v / max(1, len(outfits))
    carry = ("crossbody", "cross body", "backpack", "tote", "belt bag")
    walking = plans.get("walking", 0) > 0
    day_bags = [g for g in bags if g["formality"] <= 3]
    day = max(day_bags or bags, key=lambda g: fit(g, days) + (0.5 if kind(g, *carry) else 0) +
              (0.3 if walking and kind(g, "crossbody", "cross body", "backpack", "belt bag") else 0))
    out = [(day, "days" if evenings and day["formality"] < 3 else ("days and evenings" if evenings else "every day"))]
    if evenings and day["formality"] < 3:
        dressy = [g for g in bags if g is not day and g["formality"] >= 3]
        if dressy:
            out.append((max(dressy, key=lambda g: fit(g, evenings)), "evenings"))
        else:
            out[0] = (day, "days and evenings")
    return out


def plane_pieces(capsule):
    shoes = [x for x in capsule if x["type"] == "shoes"]
    outer = [x for x in capsule if x["type"] == "outerwear"]
    wear = []
    if shoes:
        wear.append(max(shoes, key=lambda x: (x["warmth"], is_boot(x))))
    if outer:
        wear.append(max(outer, key=lambda x: x["warmth"]))
    return wear


def extras_for(w, days, plans, capsule, a):
    n = days + 1 if not a.laundry else min(days + 1, 5)
    ex = ["underwear ×%d" % n]
    if any(x["type"] == "shoes" and not is_sandal(x) for x in capsule):
        ex.append("socks ×%d" % n)
    ex.append("sleepwear")
    if max(w["highs"]) >= 22 or plans["beach"]:
        ex += ["sunglasses", "sunscreen"]
    if plans["beach"]:
        ex.append("a beach towel if the hotel has none")
    if any(w["rain"]) and not any(x["type"] == "outerwear" and waterproof(x) for x in capsule):
        ex.append("a small umbrella")
    if min(w["lows"]) <= 5:
        ex.append("a scarf, a hat and gloves")
    elif min(w["lows"]) <= 10:
        ex.append("a scarf")
    if plans["hike"]:
        ex.append("a water bottle")
    ex += ["phone charger", "toiletries", "any medicine you take"]
    plug = PLUGS.get(w.get("country_code", "").upper())
    if plug:
        ex.append("a type %s plug adapter, if yours are different" % plug.split(" ")[0])
    return ex


def generic_pack(days, budget, slots, plans, a):
    bands = sorted({s["wx"]["band"] for s in slots}, key=BANDS.index)
    out = [row("PACK", "Your closet has fewer than 6 pieces, so here's the shape of the suitcase instead.")]
    out.append(row("TOPS", "%d, that all go with every bottom" % budget["top"]))
    out.append(row("BOTTOMS", "%d" % budget["bottom"]))
    if budget["outerwear"]:
        out.append(row("LAYER", "1 that goes over everything%s" % (", ideally waterproof" if any(s["wx"]["rain"] for s in slots) else "")))
    out.append(row("SHOES", "%d pairs: one you can walk all day in, one smarter%s" % (
        budget["shoes"], "" if budget["shoes"] <= 2 else ", one for the weather")))
    if plans["dinner"] or plans["nice dinner"] or plans["night"]:
        out.append(row("EVENINGS", "a dress, or one dressier top, for the nights out"))
    out.append(row("COLOURS", "pick 2 neutrals and 1 colour, so every piece goes with every other piece"))
    out.append(row("PACK FOR", "%s days" % and_list(bands)))
    out.append(row("NEXT", "add the closet (/closet) and run this again for a list from your own clothes"))
    return out


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="The closet engine for the Personal Stylist skills.")
    ap.add_argument("--out", help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd")
    sub.required = True

    def common(p):
        p.add_argument("--out", help="data folder (default ~/.claude/personal-stylist)")

    common(sub.add_parser("example"))
    s = sub.add_parser("add")
    s.add_argument("file", nargs="?")
    s.add_argument("--wishlist", action="store_true", help="pieces they don't own yet")
    s.add_argument("--wears", help="womenswear, menswear or both")
    common(s)
    s = sub.add_parser("list")
    s.add_argument("--type")
    common(s)
    s = sub.add_parser("remove")
    s.add_argument("ids")
    common(s)
    s = sub.add_parser("outfits")
    s.add_argument("--occasion")
    s.add_argument("--weather", help='like "11C rain", "75F", "hot", "cold"')
    s.add_argument("--with", dest="with_", help="build every outfit around this piece (an id)")
    s.add_argument("--count", type=int, default=5)
    s.add_argument("--level", type=float, help="how dressy, 1 (lounge) to 5 (black tie): overrides the occasion's level")
    common(s)
    common(sub.add_parser("lookbook"))
    s = sub.add_parser("tryon")
    s.add_argument("--outfit", help="the outfit number(s) from the last outfits run, like 2 or 1,3")
    s.add_argument("--items", help="or the pieces by id, like t1,b2,s1")
    s.add_argument("--photo", help="their full-length photo")
    common(s)
    s = sub.add_parser("page")
    s.add_argument("images", nargs="+")
    s.add_argument("--labels")
    s.add_argument("--captions")
    s.add_argument("--title")
    s.add_argument("--sub")
    s.add_argument("--file")
    common(s)
    s = sub.add_parser("missing")
    s.add_argument("--for", dest="for_", help='what they dress for most, like "work, casual"')
    s.add_argument("--weather", help="judge for one kind of weather instead of all year")
    common(s)
    for name in ("weather", "pack"):
        s = sub.add_parser(name)
        s.add_argument("--city")
        s.add_argument("--from", dest="from_")
        s.add_argument("--to")
        s.add_argument("--days", type=int)
        s.add_argument("--high", type=float, help="°C")
        s.add_argument("--low", type=float, help="°C")
        s.add_argument("--rain-days", dest="rain_days", type=int)
        s.add_argument("--weather")
        s.add_argument("--where", help="a name for the trip, without --city")
        if name == "pack":
            s.add_argument("--plans", help='like "2 dinners, a beach day, hiking"')
            s.add_argument("--carry-on", dest="carry_on", action="store_true")
            s.add_argument("--laundry", action="store_true")
            s.add_argument("--work", action="store_true", help="a work trip: smart days")
        common(s)
    a = ap.parse_args()
    {"example": cmd_example, "add": cmd_add, "list": cmd_list, "remove": cmd_remove, "outfits": cmd_outfits,
     "lookbook": cmd_lookbook, "tryon": cmd_tryon, "page": cmd_page, "missing": cmd_missing,
     "weather": cmd_weather, "pack": cmd_pack}[a.cmd](a)


if __name__ == "__main__":
    main()
