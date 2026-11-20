---
name: photo-reels
description: Turn a batch of LQ Furniture showroom photos into a short, cinematic, entertaining social video (Reels, TikTok, Facebook) in the client-approved "Who sits where?" style - the real photos stay intact with a slow depth push, a huge two-line headline tucked BEHIND the sofa, hand-drawn marker notes and arrows that draw themselves on and track the furniture, warm-light transitions, and the LQ end card. Use when the user shares store photos (often a Google Drive folder link) and wants an attention-grabbing, non-salesy video, a "picture video", an animated post, or "another one like the who sits where video". Do not use AI video/image generation for this.
version: 1.0.0
---

# LQ photo reels

This is the format the client approved on Nov 20, 2026 ("YESSSS this is fire") after eight rejected attempts.
`specs/who-sits-where.json` is the exact spec of that video; copy it as the template for every new one.

**The recipe:** 6 real photos x ~3.2 s each + a 3.8 s end card = about 23 s, silent (the client adds a voiceover
or music). Each shot: one hero sofa, the wall darkened so the sofa pops, a slow push into the photo with depth
parallax, a two-line Bebas Neue headline that rises from behind the sofa, then green marker circles/arrows and
white marker notes that write themselves on with a joke about who sits there. Shots change through a soft warm
wash of light (never a double-exposure dissolve). The last shot is a "there's more" closer (the wall of racks).
The end card is the LQ logo, a payoff line, address, hours, website.

## Hard rules (each one is a lesson the client paid for)

- **Real photos only. No AI video or AI images.** Higgsfield/Kling/Seedance image-to-video between photos invented
  hallways, carpet, extra dining sets and warped lights, and hard-cut or ghost-blended mid-shot; the client called
  it "a fever dream" and "nothing like the room". AI-generated "ceiling drone" stills of the store were "completely
  wrong". PRODUCT.md: the client rejects anything that looks AI. The only models used here (Mask2Former, Depth
  Anything) measure the photo; they never draw pixels.
- **Slow and smooth, for a 25-year-old and a 65-year-old.** No speed ramps, whip pans, fast cuts or frame
  interpolation (all read as "fast and jarring" or "frame rate dropping"). One push per shot, ~3.2 s per shot,
  every headline and note on screen 2+ s, notes at least 52 px (1080x1920).
- **Entertaining, not salesy.** Jokes about the family roles people tag each other in. No prices, no "shop now",
  no sale language. LQ only appears on the end card. Caption ends with a question.
- **Silent master.** No sound effects or music unless asked (sound effects were rejected).
- **Evergreen copy unless the post date makes a holiday line land.** (A Thanksgiving version was dropped because it
  posted later.) Ask the posting date.
- **Brand copy rules (PRODUCT.md):** no em dashes, never say "leather" or name a material, only name what the photo
  proves, never imply online buying or that LQ delivers, never fake scarcity. Read PRODUCT.md "Brand Commitments"
  before writing lines.
- **Formats that were tried and rejected - do not offer again:** a flat Ken Burns slideshow of real photos ("don't
  like this"), cut-out sofas stacked with physics ("don't like this"), panorama pans, any "one continuous drone
  take" built from stills (consecutive photos barely overlap; a fly-through cannot be faked honestly).

## Workflow

Work in a scratch directory (call it `$W`); scripts are in this skill's `scripts/` folder (`$K/scripts`).
CPU-only is fine: masks ~1 min, depth ~30 s, each render ~2 min on 4 cores.

1. **Get the photos.** For a Drive folder link, list it with the Google Drive `search_files` tool,
   query `parentId = '<folder id>'` (the result is often saved to a file because it is large), then
   `python3 $K/scripts/fetch_drive.py <that file> $W/raw`. The folder must be shared "anyone with the link".
2. **Setup:** `bash $K/scripts/setup.sh $W`
3. **Prepare:** `python3 $K/scripts/prepare.py $W/raw $W` then look at every `$W/sheets/sheet_*.jpg`.
4. **Pick 6 photos** (5 roles + 1 closer). A good shot has ONE hero sofa or sectional, seen mostly from the front,
   against a wall or open space so the headline has room above its back; the sofa spans most of a 9:16 crop;
   no customers, scooters, or readable national mattress brands. The closer is a wide shot of many sofas
   (the rack wall worked). Prefer distinct colors so the six shots don't look alike. Note fun details to point
   at: bow pillows, cup holders, a striped ottoman, a chaise.
5. **Write the concept and lines.** One headline per shot (2 short lines, ALL CAPS) and one or two marker notes
   (lowercase, conversational). Default concept "Who sits where?" (seating roles: game watchers, the company couch,
   the nap spot, the kids' table). Fresh concepts that fit the same machine: "Which one is your mom?", "Couches as
   your friends", "Rate my setup", "The group chat as couches". Run new lines past the user before rendering.
6. **Outline the sofas:** `python3 $K/scripts/masks.py $W IMG_0514,IMG_0490,...` then view `$W/masks/preview.jpg`.
   Pink must cover the hero sofa (pillows included) and not the wall; if it grabbed the wrong sofa, pick another photo.
   Read `cx` (crop centre) and anchor points (0..1 photo coordinates) straight off its 0.1 grid.
7. **Depth:** `python3 $K/scripts/depth.py $W IMG_0514,IMG_0490,...`
8. **Write the spec:** copy `specs/who-sits-where.json` to `$W/spec.json`, change ids, `cx`, lines, anchors and
   doodle text. Field reference: `reference/spec-format.md`.
9. **Lay out:** `PLAN=1 python3 $K/scripts/render.py $W $W/spec.json /dev/null` (prints headline positions, anchor
   screen positions and voiceover cues) and `DESIGN=1 ...` (writes `$W/design/<id>.jpg` with a 100 px grid and the
   anchors circled). Fix any anchor that is not on its detail before rendering.
10. **Render 9:16:** `python3 $K/scripts/render.py $W $W/spec.json $W/reel_9x16.mp4`
11. **QA (always, before showing the user):** `python3 $K/scripts/qa.py $W/reel_9x16.mp4 $W/qa.jpg`, then look at
    full-resolution frames at each shot's settled moment (shot start + 2.6 s) and at each transition midpoint.
    Check: headline readable (no more than ~30% hidden behind the sofa; raise it with `"lift"`); every circle/arrow
    on its detail; notes over calm areas, not patterned pillows; nothing important in the top ~120 px or bottom
    ~300 px (Reels/TikTok UI); no frozen frames; biggest frame change under ~30 except the fade into the end card.
12. **Render 4:5** for the Facebook/Instagram feed: `FRAME_H=1350 python3 $K/scripts/render.py $W $W/spec.json $W/reel_4x5.mp4`
    and QA it the same way (the crop is wider; notes are auto-enlarged).
13. **Cover:** `ffmpeg -ss 2.9 -i $W/reel_9x16.mp4 -frames:v 1 -q:v 2 $W/cover.jpg` (first shot fully revealed).
14. **Deliver:** send the 9:16 video (render), the 4:5 video and cover (attach); give the voiceover cue table
    from PLAN with an optional line per cue (~2.5 s of speech each), and a caption that ends in a question.
    Masters are ~180 MB because of the film grain; `bash $K/scripts/share_encode.sh in.mp4 out.mp4` makes an
    identical-looking ~50 MB copy. The Google Drive connector only accepts files up to about 3 MB per call, so
    videos cannot be pushed to Drive from a session; tell the user to download from the chat cards.
    Remind them the session workspace is temporary.

## Knobs that matter

- Wall darkness: `photo()` grade (0.52 brightness on everything outside the sofa mask). Per shot `"dim": 0.6` turns
  this into an even dim with no sofa cut-out (used for the rack wall, together with `"occlude": false`).
- Push strength: `"zoom": [1.0, 1.07]`, `"tz": [0.0, 0.2]` (depth dolly). More than tz 0.25 starts to stretch edges.
- Transition: `"transition": 0.6` s; the swap happens under the brightest point of the warm wash.
- Film grain: on by default (cinematic); `GRAIN=0` for small share copies.
