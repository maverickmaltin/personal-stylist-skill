---
name: suitcase
description: "Pack the user's suitcase for any trip from their own closet: it gets the real forecast for the destination and dates (or the typical weather, for dates further out), plans an outfit for every day and every dinner, night out or event, keeps it to the fewest pieces that make the most outfits, says what to wear on the plane, and writes a checklist with the extras (plug adapter, liquids, sunscreen, umbrella). Works for carry-on only. Use for /suitcase, \"pack for my trip\", \"what should I pack\", \"packing list for Lisbon\", \"carry-on only\", \"what to wear in Paris next week\"."
argument-hint: "[where, when, and what you're doing there]"
---

# /suitcase

The stylist's packing trick: fewer pieces that all go together, so a small bag makes an outfit for
every day. This skill does it from the user's own closet, for the real weather where they're going,
with an outfit planned for every day and every evening out.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../closet/closet.py" pack --city "Lisbon" --from 2027-06-12 --to 2027-06-16 --plans "2 dinners, a beach day" --carry-on
```

It's the `/closet` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/closet/closet.py`. The weather comes from Open-Meteo (free, no key needed). It
saves `suitcase.md`, a checklist, in `~/.claude/personal-stylist/`.

## 1. Ask what you need, in one message

Skip anything they've already said:

- **Where** (a city), and **the dates**.
- **What they're doing:** dinners, nights out, a wedding, meetings, the beach, hikes, a lot of
  walking.
- **Carry-on only, or a checked bag?** And can they do laundry there?

## 2. Run it

`closet.py pack` with:

- `--city` plus `--from` and `--to` (or `--days`). Dates are written like 2027-06-12.
- `--plans` in their words: "2 dinners, a nice dinner, a night out, the beach, lots of walking".
  Dinners, nights out, a wedding and formal events each get their own outfit, and a nice or work
  dinner is dressed up a step. Meetings make those days smart. The beach adds swimwear, and walking
  puts them in shoes they can walk in.
- `--carry-on` for the tighter version (two pairs of shoes at most). Without it, it packs for a
  checked bag. `--laundry` if they can wash clothes, and `--work` for a work trip.

**The weather:** for trips in the next 16 days it's the real forecast. Further out, it's the typical
weather for those dates, averaged over the last three years, and the `SOURCE` line says so. Tell
them to run it again a few days before they go, for the forecast. If the weather service can't be
reached, look the weather up and run it with `--high 24 --low 15 --rain-days 1` (in °C) instead of
`--city`.

**No closet yet?** It still works and gives the shape of the suitcase. For a list from their own
clothes, do the `/closet` steps first. Even just the pieces they're thinking of taking is enough.

Read the plan like a stylist before you hand it over. If a day's outfit looks wrong for its weather
or its plans, change it to another one from the packed pieces, and say so in a few words.

In the cold, a day can read "+ navy blazer, black puffer jacket over it": the coat is for outside and
travels on them, so the case has room for the blazer.

## 3. What to hand back

1. **The weather in a line,** with where it came from.
2. **What to pack,** by type, as a short list, and what to wear on the plane.
3. **The plan:** an outfit for every day and every evening. Pass on the notes in brackets, like
   "add tights".
4. **The bags and the extras** that matter for this trip: the plug adapter, the liquids rule (for a
   carry-on), sunscreen, an umbrella, a scarf.
5. **The honest notes** (the `NOTE` lines): nothing waterproof for the rainy days, cold evenings,
   nothing for a wedding, no swimwear. Say what's missing, and that `/missing-piece` can find it.

The checklist is saved as `suitcase.md`. Offer to copy it into the folder they're working in, so they
can tick it off as they pack.

## The gate

The last line is the question: **want me to change anything, like fewer shoes or a dressier
dinner?**
