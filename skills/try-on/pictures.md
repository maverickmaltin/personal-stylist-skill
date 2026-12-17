# Making the pictures

`/try-on` and `/outfit-rater` (for its after picture) make pictures the same way. Read this before
the first one. The tools print the prompts and the images to send. This is how to turn them into a
picture, and how to check it.

## Whose photo

- **Their own photo, or a friend's who said yes.** If it isn't clear, ask once: "Is this you, or
  someone who's OK with it?"
- **Adults only, for pictures.** If the person looks or says they're under 18, give the outfit advice
  in words, but don't make pictures.
- **Never use a photo of a celebrity,** or of anyone who didn't say yes, and never change a face or
  body to look like someone else. The clothes change. The person never does.

## Photos that work

The person: full-length, head to feet, standing straight, in daylight, against a plain background,
in fitted clothes. The clothes: flat on a bed or on a hanger, in daylight, the whole piece in the
frame. Product photos from a store's website work well too.

A `.HEIC` from an iPhone: convert it first with `sips -s format jpeg photo.HEIC --out photo.jpg` on a
Mac. Get the size for the aspect ratio: `sips -g pixelWidth -g pixelHeight photo.jpg`.

## With Higgsfield

Use this when the Higgsfield connector is connected (its tools include `generate_image`,
`media_upload` and `estimate_image_cost`).

1. **Pick the model.** Run `models_explore` with action `list` and type `image`. Take the one whose
   purpose is *an edit of a supplied image that keeps everything else unchanged, including faces on
   real photos*, and that takes several reference images. Check its reference roles, its limit on
   images and its aspect ratios with action `get`. The person's photo always goes first.
2. **Price it, then ask.** Run `estimate_image_cost` for the number of pictures, then ask: **"Make
   [the pictures] with Higgsfield? It costs about N credits."** Nothing is uploaded or spent until
   they say yes. If Higgsfield asks which balance to pay from, ask them that too.
3. **Upload the photos.** For each image the tool listed, run `media_upload` with the filename, then
   `curl -X PUT -T photo.jpg "<upload_url>"` with the content type it gives, then `media_confirm`.
   Upload a photo once, even when two pieces share it.
4. **Make it.** Call `generate_image` with these params:
   - the model;
   - the prompt exactly as the tool printed it;
   - `medias`: the images in the order the tool printed, the person first;
   - `count` 1;
   - the aspect ratio closest to the person's photo;
   - `use_case` `ugc`.

   For several outfits on the same photo, use `generate_image_batch`, one item per outfit, each from
   the original photo, never from each other. When a job finishes (`jobs_wait`), download the image
   into the folder they're working in, with the file name the tool gave:
   `curl -fsSL "<image url>" -o tryon-1.jpg`.
5. **Look at every picture before you show it.** The checks are in the skill: the same person, the
   same body, the same pose and background, and the right clothes. If one fails, say so plainly. Ask
   before spending credits on another try, with "keep the person exactly the same" put first in the
   prompt. Never pass off a picture that changed them.
6. **Show it side by side.** Run
   `python3 "<closet folder>/closet.py" page me.jpg tryon-1.jpg tryon-3.jpg`, their photo first (each
   picture is labelled from its file name). It writes `try-on.html` next to the pictures. Open it with
   the `OPEN IT` line it prints.

## Without Higgsfield

They make the pictures in ChatGPT or Gemini themselves. Hand them plain steps, one outfit at a time:

1. Open ChatGPT (or Gemini) and start a new chat for this outfit.
2. Attach these photos, in this order: the `IMAGES` list in plain words, with each file's name and
   folder ("1, your photo: me.jpg in Desktop/closet; 2, the green skirt: skirt.jpg").
3. Paste this and send: the prompt, exactly as printed, in a code block.
4. Save the picture in the same folder as `tryon-1` (keep the .png or .jpg it comes as), then tell me.

If a piece has no photo and it matters (the exact denim, the exact shoes), say a photo of it makes the
picture match. When the pictures are back, check each one (step 4 of the skill) and make the page
(step 5). If they'd like it done right here next time, point them to the Higgsfield part of the README.

## What to tell them about the pictures

It's a preview, made by AI from their photo. Real fabric drapes, stretches and creases in its own
way, and sizes vary by brand: check the size guide and the return policy before buying.
