# Spec format (`spec.json`)

Start from `specs/who-sits-where.json`. Coordinates come in two kinds:

- **Photo coordinates** (`cx`, anchors): fractions 0..1 of the photo, read off the grid in `masks/preview.jpg`.
- **Design pixels** (doodle offsets, sizes, `lift`, `line_y`): pixels on a 1080x1920 frame. The 4:5 render scales
  them automatically.

## Top level

| field | meaning |
|---|---|
| `title` | free text |
| `transition` | seconds of overlap between shots (0.6 approved) |
| `shots` | list of shots, in play order |
| `end` | end card: `dur`, `l1`, `l2` (two-line payoff in caps), `address`, `hours`, `url` |

## Shot

| field | meaning | approved value |
|---|---|---|
| `id` | photo stem, e.g. `IMG_0514` (must have masks + depth) | |
| `cx` | horizontal centre of the 9:16 crop (0..1 of photo width). Put the sofa across the frame. | 0.2-0.45 |
| `cy` | vertical centre (optional) | 0.5 |
| `zoom` | crop zoom start/end | `[1.0, 1.07]` |
| `tz` | depth dolly start/end (parallax strength) | `[0.0, 0.2]` |
| `tx`, `ty` | sideways/vertical drift start/end (optional) | `[0.02, -0.02]` |
| `dur` | seconds including the transition in | 4.2 first shot, 3.8 others |
| `top` | optional small green line above the headline (first shot only) | |
| `lines` | 2 headline lines, ALL CAPS, short | |
| `size` | headline font px (auto-shrinks to fit the width) | 270-300 |
| `lift` | raise the headline px if too much hides behind the sofa | 0-95 |
| `occlude` | `false` = headline sits over the photo instead of behind the sofa | true |
| `line_y` | explicit headline y positions (use with `occlude: false`) | |
| `dim` | number = even dim of the whole photo instead of the dark-wall grade | (unset) |
| `anchors` | name -> `[x, y]` photo fraction, or `"RED"` = centre of the red pixels (red bow pillows) | |
| `doodles` | list, see below | |

## Doodles

Every doodle has `k` (kind), `a` (anchor name), `t` (start second within the shot) and `d` (draw duration).
Offsets are from the anchor's on-screen position, so marks stay glued to the furniture during the push.
Start doodles at ~1.0-1.6 s (after the headline lands) and finish by ~2.8 s.

| kind | extra fields | look |
|---|---|---|
| `circle` | `rx`, `ry` | green marker loop drawn around the anchor |
| `arrow` | `p0`, `c`, `p1` | green curved arrow from p0 through control point c to p1, head at p1 |
| `note` | `txt` (use `\n`), `dx`, `dy` (top-left of text), `size` (>= 52), `rot` (degrees) | white marker handwriting that writes on left to right |
| `star` | `dx`, `dy`, `r` | green doodled star |
| `sparkle` | `pts` (list of `[dx, dy]`) | small white twinkles |
| `zzz` | `dx`, `dy` | three green z's floating up |

Typical shot: headline behind the sofa; a circle or arrow on one real detail; one note below the sofa on the
floor (y about 1300-1550 on the 1080x1920 frame) with an arrow from the note to the detail.
