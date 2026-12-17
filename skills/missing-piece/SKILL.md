---
name: missing-piece
description: "Find the one piece to buy that goes with the most of what the user already owns: it tries 47 wardrobe staples against every outfit in their closet, picks the one that adds the most new and better outfits for how they actually dress, all year, shows three outfits with it, then finds three real ones to buy at different prices, checked on live store pages with links. Use for /missing-piece, \"what should I buy\", \"what's missing from my wardrobe\", \"one piece that goes with everything\", \"what to add to my closet\"."
argument-hint: "[what you dress for most, like work and weekends]"
---

# /missing-piece

Stylists all say the same thing: most closets are one piece away from twice the outfits. This skill
finds that piece for the user's own closet. It tries each staple against every outfit they can make,
for warm, mild, rainy and cold days, and picks the one that adds the most new and better outfits.
Then it finds three real ones to buy.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../closet/closet.py" missing --for "work, casual"
```

It's the `/closet` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/closet/closet.py`. The staples it weighs up are in `staples.json` in that folder
(shoes, tops, bottoms, dresses and layers, womenswear, menswear and both). It saves
`missing-piece.json` in `~/.claude/personal-stylist/`.

## 1. The closet

It needs their closet. Run `closet.py list`. Under about 12 pieces, do the `/closet` steps first:
the answer is only as good as the closet it's judged against. If `wears` isn't set (the `NOTE`
line), ask whether they wear womenswear, menswear or both, and set it with
`closet.py add --wears <theirs>`.

## 2. Run it

Ask what they dress for most, if they haven't said: work, weekends, nights out, weddings. Put it in
`--for` (their words work: "office, dinners"). Without it, it judges for everyday and smart casual.

It weighs warm, mild, rainy and cold days the same, for a piece that earns its keep all year. If they
live somewhere one kind of weather all year, add `--weather hot` (or `cold`). If they want something
to wear now, add the season where they live (`--weather cold` for a New York December). Either way,
say when the piece earns its keep: a trench in December is for spring, and often on sale now.

`MISSING PIECE` is the answer, `WHY` is the case for it, `WEAR IT` shows three outfits it makes with
what they own, and `RUNNERS-UP` are the next two.

## 3. Find three real ones

This needs web search. Without it, give them the answer and the `SEARCH` words, and say you can't
check prices today. Never price from memory.

Find three real ones at three prices: an affordable one, a mid-range one, and one worth investing
in. If they gave a budget below what the investment one usually costs, spread all three across their
budget instead and say so. Search with the `SEARCH` words in their country, then for each:

- **Open the product page** and use what it says: the name, today's price (and the usual price if
  it's on sale), the colours and the sizes. Search results and AI summaries are often months out of
  date, so never use their price. Check the page is their country's store, in their currency (some
  sites send you to another country's), and that the price is for the colour you're suggesting.
  If the page doesn't show which sizes are in stock, say "check your size on the page".
- **If a store's page won't open** (blocked, timed out), pick another store you can open rather than
  trusting the search result. If you can only confirm two, give two, and say so.
- **Check it really is the piece:** the same colour family, cut and dressiness as the answer. A
  "white sneaker" with a chunky sole or a logo down the side isn't the clean one that goes with
  everything. The one worth investing in should earn its price in fabric and make (a cotton trench,
  leather sneakers), not just the label. Skip anything out of stock or final sale, unless they ask.
- **Use real stores** they can buy from: the brand's own site and big department and high-street
  stores. On Amazon or marketplaces, only the brand's official storefront.

If they gave a budget, a size or a store, use it. Only list what you saw on a live page today, with
the exact price and that page's link.

## 4. What to hand back

1. **The one piece,** and why, in a line: "A beige trench coat. It goes with 16 of your 21 clothes and
   shoes, makes 65 new outfits, and helps most on rainy days, when nothing you own keeps the rain off."
   (`WHY` gives the numbers and where it helps most; say what that means for their closet.)
2. **Three outfits with it** from what they own.
3. **Three to buy,** one line each: the store, the name, the price and the link.
4. **The runners-up** in one line, in case they already have their eye on one.

Never buy anything or add it to a basket: they do that.

## The gate

The last line is the question: **want to see it on you before you buy?** If yes: add the one they
like to the wishlist (`closet.py add piece.json --wishlist`, with the product photo saved in their
folder), then `/try-on` with it and their own pieces.
