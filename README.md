# The Personal Stylist skill

**Turn Claude into your own personal stylist. It builds outfits from the clothes you already own, and
shows you wearing them.** It's completely free, and it's not just one skill. It's 5 of them, and
every one does a different job:

- **Outfits from your own closet.** Send photos of your clothes once. For anywhere you're going and
  any weather, it picks the best outfits out of every combination in your closet, including ones
  you'd never think of.
- **See yourself wearing it.** One full-length photo of you, and it shows you in any outfit, or in
  that thing you're about to buy.
- **The one piece to buy.** It tries 47 wardrobe staples against everything you own and finds the one
  piece that goes with the most of it, then finds three real ones to buy.
- **Your suitcase, packed.** Any trip: it checks the real weather where you're going and plans an
  outfit for every day and every dinner, from the fewest pieces.
- **The outfit rater.** Send a mirror selfie before you leave the house, and it rates your outfit out
  of 10 and tells you exactly what to change.

Free and MIT. No signup, no API key. **Your photos stay in your chat, and nothing gets spent or
bought, until you say yes.**

## Install in 30 seconds

1. Open the **Claude desktop app** and choose **Code**. Under the message box, keep **Local** picked
   and choose a folder.
2. Paste this in and press Enter:

```
https://github.com/maverickmaltin/personal-stylist-skill
Install this skill, then confirm /closet works.
```

Just the link and "install this skill" works too. Then start a new Code chat and type `/closet`.

You need a paid Claude plan (Pro or higher), because the Code tab isn't on the Free plan. It has to
be **Code**: pasting the link into a normal chat doesn't install anything.

### What "install this skill" does

It puts the 5 skill folders in `~/.claude/skills/`, where Claude Code finds your skills in every
session. On a Mac, Linux, or Windows with Git Bash, that's one command, and it doesn't need Git:

```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills && curl -fsSL https://github.com/maverickmaltin/personal-stylist-skill/archive/refs/heads/main.tar.gz | tar -xz && cp -R personal-stylist-skill-main/skills/* . && rm -rf personal-stylist-skill-main && ls -d closet try-on missing-piece suitcase outfit-rater
```

It downloads this repo, copies the 5 skill folders across, deletes the download and lists what's
installed: `closet`, `try-on`, `missing-piece`, `suitcase` and `outfit-rater`. To check the tools
work:

```bash
python3 ~/.claude/skills/closet/closet.py list
```

A line that starts `CLOSET` means it worked. Claude, if you're installing this for someone: first
check whether `~/.claude/skills/` already has a folder with one of those 5 names that isn't from this
pack, and ask before replacing it. Then run those two commands, and tell them to type `/closet` in a
new Code chat, or `/reload-skills` in this one.

After that:

- **New skills show up in a new Code chat.** If typing `/clo` shows nothing, start one, or type
  `/reload-skills`.
- **Python 3 runs the tools.** Check with `python3 --version`. On a Mac, if it's missing, a box from
  Apple offers to install it for free. Click Install, wait, and try again.
- **To update**, run the same command again. Your closet, outfits and ratings in
  `~/.claude/personal-stylist/` are left alone.
- **To remove it all**, say "remove the personal stylist skills", or run
  `rm -rf ~/.claude/skills/{closet,try-on,missing-piece,suitcase,outfit-rater} ~/.claude/personal-stylist`
  (the last folder holds your closet and ratings: leave it off to keep them).

## The 5 skills

| Command | What it does |
| --- | --- |
| `/closet` | Reads photos of your clothes (a few to a photo is fine) and keeps your closet on file. Then, for wherever you're going and the day's weather, it scores every combination in your closet on colour, dressiness, weather and shape, and gives you the best ones with why they work. Also: "what do I wear with this?", a lookbook page with your photos, and a wishlist. |
| `/try-on` | Puts you in any outfit: one full-length photo of you, plus photos of the pieces, from your closet or a shop. Up to four outfits side by side. Your face and body stay exactly yours, only the clothes change. |
| `/missing-piece` | Tries 47 staples (white sneakers, a trench coat, a navy blazer, black loafers and more) against every outfit you can make, for warm, mild, rainy and cold days, and finds the one that adds the most new and better outfits. Then finds three real ones to buy, at three prices, checked on live store pages. |
| `/suitcase` | For any trip: the real forecast for your dates (or the typical weather, further out), an outfit for every day and every dinner, night out or event, from the fewest pieces in your closet. What to wear on the plane, the plug adapter, and a checklist. Carry-on only works too. |
| `/outfit-rater` | Send a mirror selfie and where you're going. It scores the outfit out of 10 on fit, proportion, colour, occasion, cohesion and finish, tells you what works, and gives exactly what to change, in the order that gains the most points, using your own clothes. It can show you the same selfie with the changes made. |

See it work first: [a sample `/suitcase` run](examples/suitcase-sample.md).

## Your first 15 minutes

1. **Install it** (above). One minute.
2. **Photograph your clothes.** Lay them on your bed, a few at a time, in daylight. Shoes too. Ten
   photos covers most closets.
3. **Build the closet.** In a new Code chat, drag the photos in and type `/closet`. Then ask it what
   to wear tomorrow.
4. **Take one full-length photo of you** against a plain wall, and type `/try-on` to see yourself in
   the outfit you like. With Higgsfield connected, it makes the picture right there. Without it, you
   get the prompt to paste into ChatGPT or Gemini.
5. **Before you go out,** send a mirror selfie and type `/outfit-rater`.
6. **Got a trip coming up?** Type `/suitcase`.

## Connect Higgsfield (once)

Everything works without it, but with it the try-on pictures get made right inside Claude. Without
it, you get the exact prompt to paste into ChatGPT or Gemini with your photos.

To connect it, go to [higgsfield.ai/mcp](https://higgsfield.ai/mcp) and click **Add Higgsfield to
Claude**. It opens Claude's add-connector form already filled in: click **Add**, then **Connect**,
and sign in to Higgsfield. (Or add it by hand: click **Plugins** in Claude's left sidebar, then
**Add**, then **Add custom connector**. Name it **Higgsfield**, paste `https://mcp.higgsfield.ai/mcp`
as the URL, click **Continue**, then **Add**, and sign in. On some accounts it's **Customize**, then
**Connectors**, then **+ Add**.) Test it by asking "What is my Higgsfield credit balance?" It needs a
paid Higgsfield plan, and each picture uses a few credits: the skills tell you the cost and wait for
your OK before making one.

## The fine print

**The pictures are previews.** They're made by AI from your photo. Real fabric drapes and creases in
its own way, and sizes vary by brand, so check the size guide and the return policy before you buy.

**You stay you.** Every picture is told to change the clothes and nothing else: not your face, not
your body, not your room. If a picture changes you anyway, the skill says so and doesn't pass it off
as the result.

**It rates the clothes, never your body.** The outfit rater talks about fit, colour, proportion and
the occasion. A piece can be too big or wrong for the night. Your body can't be wrong, and the rater
refuses words about weight, size or looking slimmer.

**Your photos stay yours.** Claude reads them in your chat, like any photo you send it. They only go
to Higgsfield if you say yes to making a picture. Use your own photos, or a friend's who said yes.
Pictures are for adults only.

**The weather is real.** It comes from Open-Meteo, free and with no key. Trips in the next 16 days get
the forecast. Further out, it's the typical weather for those dates from the last three years, and
it says so.

**The prices are real.** `/missing-piece` checks every option on a live store page on the day you ask,
with the price and a link. Prices change.

**Nothing happens without you.** It gives you links but never buys anything, and no credits get spent
until you say yes to the cost.

**Your files stay yours.** Everything the skills save is in `~/.claude/personal-stylist/`: your
closet, your outfits, your ratings and your packing list.

**Not made by them.** This isn't affiliated with any fashion brand or store, or with Higgsfield,
Open-Meteo, OpenAI or Google.

## For power users

- **As a plugin**, inside Claude Code:
  `/plugin marketplace add maverickmaltin/personal-stylist-skill`, then
  `/plugin install personal-stylist@personal-stylist-skill`. Plugin commands get a prefix:
  `/personal-stylist:outfit-rater`.
- **For one project only:** copy the `skills/` folders into that project's `.claude/skills/`.
- **No Claude Code?** Paste any single `SKILL.md` at the top of a chat and it runs as a mode. You
  lose the Python tools.
- **Your files somewhere else:** set `STYLIST_HOME` to a folder, and the closet, outfits and ratings
  go there instead of `~/.claude/personal-stylist/`.

The two tools run on plain Python 3.9 or newer with nothing else installed:

```bash
python3 skills/closet/closet.py example                    # the shape of a closet file
python3 skills/closet/closet.py outfits --occasion "dinner" --weather "14C rain"
python3 skills/closet/closet.py missing --for "work, weekends"
python3 skills/closet/closet.py pack --city Lisbon --from 2027-06-12 --to 2027-06-16 --plans "2 dinners, beach"
python3 skills/outfit-rater/rater.py rubric                # the six parts and what each score means
```

## License

MIT. Use it, change it, share it.
