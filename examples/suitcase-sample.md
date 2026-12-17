# Sample run: /suitcase

A real run of `/suitcase` in Claude Code on December 17, 2026, for a made-up person, Maya, with a
made-up closet. The weather is the real Lisbon forecast that day, from Open-Meteo. Run it yourself
and you'll get your own closet and the forecast for your dates.

## What went in

Maya's closet was already on file from `/closet` (23 pieces):

```text
Tops      cream cable-knit sweater · white cotton t-shirt · black fitted bodysuit · navy and white
          striped long-sleeve top · sage linen shirt · burgundy satin blouse · grey marl hoodie
Bottoms   dark straight jeans · light-wash wide-leg jeans · black tailored trousers · green satin
          midi skirt · denim shorts
Dresses   black slip dress · floral midi sundress
Layers    camel wool coat · denim jacket · black leather jacket
Shoes     white leather sneakers · black ankle boots · tan leather sandals · brown suede loafers
Bags      black crossbody bag · straw tote
```

Then she typed:

```text
/suitcase Lisbon, Dec 26 to 30. One nice dinner, and we'll walk everywhere. Checked bag, no laundry.
```

## What the tool printed

```
WEATHER         Lisbon, Portugal · Dec 26 to Dec 30, 2026 (5 days)
SOURCE          the forecast · Open-Meteo.com
DAYS            highs 14-15°C (56-59°F) · lows 6-10°C (44-51°F) · rain on 2 of 5 days
PLUGS           type F (C works too): bring an adapter if yours are different
PACK            11 pieces of clothing and shoes, 6 outfits
TOPS (4)        t4 navy and white striped long-sleeve top · t3 black fitted bodysuit · t1 cream cable-knit sweater · t2 white cotton t-shirt
BOTTOMS (3)     b1 dark straight jeans · b4 green satin midi skirt · b2 light-wash wide-leg jeans
LAYERS (2)      o1 camel wool coat · o2 denim jacket
SHOES (2)       s1 white leather sneakers · s2 black ankle boots
BAGS            g1 black crossbody bag (days and evenings)
WEAR ON PLANE   s2 black ankle boots · o1 camel wool coat (the bulkiest, so they're not in the case)

DAY BY DAY      Day 1 · Dec 26 · 15°C (59°F): navy and white striped long-sleeve top · dark straight jeans · white leather sneakers  + camel wool coat
                Day 2 · Dec 27 · 15°C (59°F): white cotton t-shirt · light-wash wide-leg jeans · white leather sneakers  + denim jacket
                Day 3 · Dec 28 · 14°C (57°F): cream cable-knit sweater · dark straight jeans · white leather sneakers  + camel wool coat
                Day 4 · Dec 29 · 14°C (57°F), rain: navy and white striped long-sleeve top · light-wash wide-leg jeans · black ankle boots  + camel wool coat
                Day 5 · Dec 30 · 14°C (57°F), rain: black fitted bodysuit · light-wash wide-leg jeans · black ankle boots  + camel wool coat
                Dinner: black fitted bodysuit · green satin midi skirt · black ankle boots  + camel wool coat  (add tights)

EXTRAS          underwear ×6 · socks ×6 · sleepwear · a small umbrella · a scarf · phone charger · toiletries · any medicine you take · a type F plug adapter, if yours are different
NOTE            Nothing you're packing is waterproof: on the rainy days wear the camel wool coat and take the umbrella.
NOTE            Evenings get down to 6°C (43°F): take the camel wool coat when you go out at night.
SAVED           ~/.claude/personal-stylist/suitcase.md (a checklist)
```

## What Claude said

> **Lisbon, Dec 26 to 30:** highs of 14-15°C (56-59°F), down to 6°C (43°F) at night, with rain on the
> 29th and 30th. That's the real forecast from Open-Meteo, so run this again a few days before you
> fly.
>
> **Pack 11 pieces for 6 outfits:**
> - **Tops:** the striped long-sleeve top, the black bodysuit, the cream cable-knit, the white tee
> - **Bottoms:** dark straight jeans, light-wash wide-leg jeans, the green satin midi skirt
> - **Layers:** the camel coat and the denim jacket
> - **Shoes:** white sneakers and black ankle boots
> - **Bag:** the black crossbody, for the days and the dinner
>
> Wear the ankle boots and the camel coat on the plane. They're the bulkiest, and the case stays light.
>
> **The plan:**
> - **Day 1:** striped top, dark jeans, sneakers, camel coat
> - **Day 2:** white tee, wide-leg jeans, sneakers, denim jacket
> - **Day 3:** cream cable-knit, dark jeans, sneakers, camel coat
> - **Day 4 (rain):** striped top, wide-leg jeans, ankle boots, camel coat
> - **Day 5 (rain):** black bodysuit, wide-leg jeans, ankle boots, camel coat
> - **The nice dinner:** black bodysuit, green satin skirt, ankle boots and the camel coat. Add
>   tights: it's 6°C by then.
>
> The sneakers do the dry days, because Lisbon is all hills and cobbles. The boots take the rain.
>
> **Also bring:** a small umbrella, a scarf for the evenings, and a type F plug adapter if yours are
> different.
>
> **One honest note:** nothing you're packing is waterproof, so on the rainy days it's the wool coat
> and the umbrella. If wet trips come up a lot, `/missing-piece` will tell you the one piece that
> fixes it (for this closet, it's a trench coat).
>
> The checklist is saved as `suitcase.md`. Want me to copy it here so you can tick it off as you
> pack?
>
> **Want me to change anything, like fewer shoes or a dressier dinner?**
