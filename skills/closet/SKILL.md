---
name: closet
description: "Build outfits from only what's already in the user's closet, the way a personal stylist would: Claude reads photos of their clothes (or a list), keeps the closet on file, and puts outfits together for where they're going and the day's weather, out of every combination that works, including ones they'd never think of. Also answers \"what do I wear with this?\", makes a lookbook page of the closet, and keeps a wishlist of pieces to try before buying. Use for /closet, \"what should I wear\", \"make outfits from my clothes\", \"outfit ideas from my closet\", \"what goes with these jeans\", \"add these to my closet\"."
argument-hint: "[photos of your clothes, or where you're going]"
---

# /closet

A stylist's first job is making you see your own closet differently. This skill keeps the closet on
file, from photos of the clothes, and builds outfits from only what's there: for where they're going
and the weather, picked from every combination that works.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/closet.py" outfits --occasion work --weather "11C rain"
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the folder is `~/.claude/skills/closet/`. It needs Python 3
and nothing else. It saves the closet and everything else in `~/.claude/personal-stylist/`. The
other four skills use this same tool and this same closet.

- `example` prints the shape of a closet file and what each field means.
- `add items.json` adds pieces. `--wishlist` adds pieces they're thinking of buying. `--wears
  womenswear` (or `menswear`, or `both`) is set once.
- `list` shows the closet (`--type shoes` for one type). `remove t3,b2` takes pieces out.
- `outfits --occasion <where> --weather <what>` builds the outfits. `--with b4` builds them around
  one piece, `--count` sets how many (5 by default), and `--level` sets how dressy (below).
- `lookbook` makes a page of the closet and the last outfits, with their photos.
- `weather --city <city> --from <date> --to <date>` gets the forecast.
- `missing` and `pack` are for `/missing-piece` and `/suitcase`.

## 1. Get the closet in (the first time)

Run `closet.py list` first. If the closet already has pieces, skip to step 2.

**Photos work best.** Ask them to lay the clothes on a bed or hang them on a rail, a few to a photo,
in daylight, and send the photos, or tell you the folder they're in (then read each image). Shoes
too. Screenshots of things they own from a store's website work as well. A `.HEIC` from an iPhone:
convert it first with `sips -s format jpeg IMG.HEIC --out IMG.jpg`.

Look at each photo and list every piece you can see, one entry each, in the shape `closet.py example`
shows. If a piece is too dark, blurry or folded to tell what it is, add the rest and ask for a photo of
just that one.

- **The name, the way they'd say it:** colour, fabric and cut, like "dark straight-leg jeans" or
  "cream cable-knit sweater". Two similar pieces get names that tell them apart.
- **The type, colour, pattern, formality, warmth and fit,** from what you see. `example` explains
  each scale.
- **The photo path,** and when a photo has several pieces, where it is ("on the left", "second from
  the right"). That's how `/try-on` finds it later.

Keep the basics: plain tees and jeans make the most outfits. Leave out underwear, socks and
sleepwear. Gym clothes can go in, tagged `active`, for gym outfits. **A suit is two pieces:** the
jacket (outerwear) and the trousers (bottom), named "charcoal suit jacket" and "charcoal suit
trousers" (or given the same `set`), so the jacket is only worn with its own trousers. Coats,
blazers, cardigans and overshirts all go in as outerwear: the tool knows which go over which. Ask once whether they wear
womenswear, menswear or both, unless the clothes make it obvious. It only decides what
`/missing-piece` suggests.

Write `items.json` in the folder they're working in and run `closet.py add items.json --wears
<theirs>`. Show what went in as a short list by type, and say: "I judged how warm and how dressy each
piece is from the photos, so tell me if I've missed one or got one wrong." (Anything you leave out, the
tool guesses, and lists under `GUESSED`.) If they describe their clothes in words instead, do the same
from their words.

## 2. Build the outfits

If they haven't said where they're going and what the weather is, ask both in one message. If they
name a city, get today's weather: `closet.py weather --city "<city>" --from <today> --to <today>`.

Then run `closet.py outfits --occasion "<where>" --weather "<weather>"`. The occasion can be their own
words ("dinner date", "brunch", "the office", "a work dinner", "a wedding"). The weather can be
"11C rain", "75F", "hot", "cold" or "snow".

**How dressy:** the `DRESSINESS` line says how the tool judged the occasion, from 1 to 5: lounge 1,
casual 2 (everyday, brunch, errands), smart casual 3 (dinner, work, a date, going out), smart 3.5 (a
nice or work dinner, a work party), dressy 4 (a business day, an interview, a wedding, a cocktail party)
and formal 5 (black tie). If that's not how dressy their evening really is ("it's a casual office",
"the wedding's on a beach"), run it again with `--level` (halves are fine), keeping the occasion for its
rules: `--occasion wedding --level 3`. For two plans in one day ("work, then drinks"), dress for the
dressier one.

- **"What do I wear with this?"** Use `--with <id>`, which builds every outfit around that piece. It
  works for a wishlist piece too: "what would I wear this with if I bought it?" With no occasion it
  dresses the piece at its own level, and with no weather it keeps today's from the last run (the
  `WEATHER` line says so). `WORKS` then counts the combinations with that piece.
- **The piece you'd expect is missing** (the navy blazer for a date): `--with` on it shows what it
  makes, so you can weigh it against the rest.
- **More or fewer:** `--count 3`, up to 12.

`WORKS` is the number that makes the point: out of every way to put their closet together, how many
work for this. Say it.

Read the outfits like a stylist before you hand them over. Hand back the ones you'd stand behind. If
one looks wrong for where they're going or for the weather, leave it out rather than explain it away.

## 3. What to hand back

1. **The number:** "Out of 592 ways to put your closet together, 129 work for work in the rain.
   Here are the 5 best."
2. **Each outfit** in plain words: the pieces, the bag, and one line on why it works, put your own
   way (the panel's reason is only about colour, so add what a stylist would: the blazer smartens the
   jeans, the boots handle the rain). Pass on any tip: tuck it, add tights, take an umbrella. In the
   cold or rain an outfit can end "+ navy blazer, black puffer jacket over it": the coat is for getting
   there, so say it that way.
3. **The one they'd never have thought of.** Point at the outfit that's the most surprising and say
   why it works.
4. **If it's thin** (`THIN` or `NONE WORK`): say honestly what's missing for this, and that
   `/missing-piece` finds the one piece that fixes it.

Only ever use pieces that are in the closet. Never add something they don't own to an outfit,
unless they ask what to buy.

`closet.py lookbook` makes a page of the whole closet with the outfits on top, using their photos.
Open it with `open <path>` on a Mac, or `start "" "<path>"` on Windows.

## The gate

The last line is the question: **want to see yourself wearing one of these?** That's `/try-on`.
