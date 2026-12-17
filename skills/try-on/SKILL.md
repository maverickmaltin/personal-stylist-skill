---
name: try-on
description: "Show the user wearing any outfit before they put it on or buy it: a picture made from one full-length photo of them and photos of the clothes, for an outfit from /closet, a piece they're thinking of buying, or any mix, up to four outfits side by side. Their face and body stay exactly theirs. Use for /try-on, \"show me wearing this\", \"what would I look like in this\", \"virtual try-on\", \"try this outfit on me\", \"should I buy this\"."
argument-hint: "[a full-length photo of you, plus the outfit or the piece]"
---

# /try-on

The thing a stylist does that you can't do alone: show you in the outfit before you've put it on. This
skill takes one full-length photo of the user and photos of the clothes, and makes a picture of them
wearing it. Their face, body and room stay exactly the same, and only the clothes change.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../closet/closet.py" tryon --outfit 1,2 --photo me.jpg
```

It's the `/closet` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/closet/closet.py`. `tryon` prints, for each outfit, the images in order (their photo
is image 1, the clothes come after), the picture prompt and the file name to save it as. `page` puts
the pictures side by side.

How the pictures get made, and the rules on whose photo, are in `pictures.md` in this folder. Read it
before the first picture.

## 1. The photo of them

One full-length photo, head to feet:

- standing straight, arms a little away from the body, facing the camera;
- in daylight, against a plain wall or door;
- in fitted, plain clothes (not a big coat), so the picture keeps their real shape;
- phone at chest height: someone else takes it, or a timer, or a mirror selfie with the whole body
  in the mirror.

It's reused for every outfit, so it's worth getting right once. Ask them to save it somewhere they'll
find it, and use the same one next time.

## 2. Pick the outfit

- **From `/closet`:** `tryon --outfit 2` uses outfit 2 from the last outfits run. Up to four at once:
  `--outfit 1,2,3`.
- **Any pieces in the closet:** `tryon --items t3,b4,s2` (the ids from `closet.py list`).
- **Something they're thinking of buying:** save the product photo or a screenshot, add it to the
  wishlist with the `/closet` steps and `--wishlist`, then put its id in `--items` with the pieces
  they'd wear it with. Not sure what goes with it? `closet.py outfits --with <its id>` first.
- **No closet yet:** add just the pieces in this outfit (the `/closet` steps, from their photos),
  then run `tryon`.

Pieces with a photo go in as images, so the picture uses the real piece: its true colour, print and
length. Pieces without one get described in words. Photos make it much more accurate, so for
anything that matters, ask for a photo of the piece.

## 3. Make the pictures

Follow `pictures.md`. Use each prompt exactly as printed, with the images in the order printed. With
Higgsfield, price all the outfits and ask once. Without it, hand them the steps for ChatGPT or Gemini.
A coat for outside (an outfit that ends "coat over it") stays out of the picture, so the outfit shows.

## 4. Check every picture

Before you show a picture, check all of these:

- **The same person:** the face, the hair and the skin tone.
- **The same body:** the same size and shape, not slimmer, taller or curvier.
- **The same pose, background and light.**
- **The right clothes:** each piece matches its photo in colour, print, length and cut, and nothing
  extra was added.

If any of these is off, say so plainly, and offer another try (with Higgsfield, ask before spending
the credits). Never pass off a picture that changed their face or body.

## 5. What to hand back

1. **The page:** `closet.py page me.jpg tryon-1.png tryon-3.png --captions "|cream knit, dark
   jeans|green skirt, black boots"`, their photo first. Each picture is labelled from its file name
   (`tryon-3` is outfit 3), or set your own with `--labels "You,Date,Work"`. It's saved next to the
   pictures as `try-on.html` (or use `--file`). Open it with the `OPEN IT` line.
2. **An honest read,** the way a stylist would give it: which outfit works best on them and why
   (the fit, the colour near their face, the shape), and what you'd change. Talk about the clothes,
   never their body.
3. **For a piece they might buy:** whether it earns its place, and how many outfits it makes with
   what they own (`closet.py outfits --with <id> --count 3`).

## The gate

With Higgsfield, nothing is uploaded and no credits are spent until they say yes to the cost. Without
it, their photos only go where they upload them themselves. The last line is the question: **want to try another outfit, or rate the real thing with
`/outfit-rater` once it's on?**
