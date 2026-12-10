/**
 * Cuts the hero character out of art/hero-reference.png (a flat image) and
 * splits it into transparent layers so the hands and the sweat drop can be
 * animated on their own:
 *
 *   public/hero/char-base.webp        body, head, laptop; hands and drop removed and filled in
 *   public/hero/char-hand-left.webp   left fingers + palm
 *   public/hero/char-hand-right.webp  right fingers + palm
 *   public/hero/char-front.webp       ears/sleeves next to the palms, so palms slide *behind* them
 *   public/hero/char-drop.webp        the sweat drop
 *   public/hero/char-pupils.webp      both pupils (moved to follow message bubbles)
 *   public/hero/char-eyes-mask.png    the eye openings, used as a CSS mask so pupils stay inside
 *
 * All layers share one canvas (CROP), so they stack exactly with no offsets.
 * Run: npm run art:character
 */
import sharp from "sharp";

const SRC = "art/hero-reference.png";
const OUT = "public/hero";
const CROP = { left: 480, top: 430, width: 800, height: 457 };
const LETTER_MAX_Y = 572; // cream headline letters only reach this far down behind the head

// Regions in source-image coordinates, read off zoomed, gridded crops.
const FINGERS_LEFT = [[768, 480], [818, 480], [818, 570], [768, 570]];
const FINGERS_RIGHT = [[955, 480], [1005, 480], [1005, 568], [955, 568]];
// Palms stop a few px short of the ears on purpose: the strip left behind stays
// static in the front layer, and the moving palm slides under it.
const PALM_LEFT = [[733, 560], [788, 560], [788, 572], [776, 582], [776, 652], [733, 652]];
const PALM_RIGHT = [[1000, 562], [1042, 562], [1042, 640], [1018, 640], [1013, 612], [1013, 584], [1003, 578], [1000, 570]];
const DROP_BOX = [[960, 550], [988, 550], [988, 594], [960, 594]];
const EYE_LEFT = [[819, 586], [873, 586], [873, 615], [819, 615]];
const EYE_RIGHT = [[901, 586], [957, 586], [957, 615], [901, 615]];
const PUPIL_LEFT = [[835, 589], [860, 589], [860, 614], [835, 614]];
const PUPIL_RIGHT = [[914, 589], [940, 589], [940, 614], [914, 614]];

const { data: rgb, info } = await sharp(SRC).extract(CROP).removeAlpha().raw().toBuffer({ resolveWithObject: true });
const W = info.width;
const H = info.height;
const N = W * H;
const at = (x, y) => y * W + x;
const px = (i) => [rgb[i * 3], rgb[i * 3 + 1], rgb[i * 3 + 2]];
const srcY = (i) => Math.floor(i / W) + CROP.top;
const toLocal = (poly) => poly.map(([x, y]) => [x - CROP.left, y - CROP.top]);

// ---------- colour classes ----------
const isRed = ([r, g, b]) => r > 120 && g < 80 && b < 85 && r - g > 90;
const isPureRed = ([r, g, b]) => r > 150 && g < 28 && b < 40; // background only; lips are never this flat
const LAPTOP_TOP_Y = 780; // the red "?!" on the laptop must stay
const isLetter = ([r, g, b]) => r > 222 && g > 192 && b > 155 && r - b < 80;
const isSkin = ([r, g, b]) => r > 175 && g > 95 && g < 186 && b > 55 && b < 175 && r - g > 35;
const isEyeWhite = ([r, g, b]) => r > 200 && g > 178 && b > 140;
const isDark = ([r, g, b]) => r + g + b < 260;
const isDropTone = ([r, g, b]) => r > 218 && g > 180 && b > 140;

// ---------- mask helpers (Uint8Array, 1 = in) ----------
function floodFrom(seeds, passable) {
  const m = new Uint8Array(N);
  const stack = [];
  for (const i of seeds) if (passable(i) && !m[i]) { m[i] = 1; stack.push(i); }
  while (stack.length) {
    const i = stack.pop();
    const x = i % W, y = (i / W) | 0;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nx = x + dx, ny = y + dy;
      if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
      const j = at(nx, ny);
      if (!m[j] && passable(j)) { m[j] = 1; stack.push(j); }
    }
  }
  return m;
}
function dilate(m, r) {
  let cur = m;
  for (let k = 0; k < r; k++) {
    const next = cur.slice();
    for (let i = 0; i < N; i++) {
      if (!cur[i]) continue;
      const x = i % W, y = (i / W) | 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const nx = x + dx, ny = y + dy;
        if (nx >= 0 && ny >= 0 && nx < W && ny < H) next[at(nx, ny)] = 1;
      }
    }
    cur = next;
  }
  return cur;
}
function polygon(poly) {
  const m = new Uint8Array(N);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let inside = false;
    for (let a = 0, b = poly.length - 1; a < poly.length; b = a++) {
      const [xa, ya] = poly[a], [xb, yb] = poly[b];
      if (ya > y !== yb > y && x < ((xb - xa) * (y - ya)) / (yb - ya) + xa) inside = !inside;
    }
    if (inside) m[at(x, y)] = 1;
  }
  return m;
}
const and = (a, b) => a.map((v, i) => v & b[i]);
const or = (a, b) => a.map((v, i) => v | b[i]);
const not = (a) => a.map((v) => 1 - v);
const where = (m, test) => m.map((v, i) => (v && test(px(i)) ? 1 : 0));
/** Fill holes: everything not reachable from the canvas edge without crossing the shape. */
function fillHoles(m) {
  const border = [];
  for (let x = 0; x < W; x++) border.push(at(x, 0), at(x, H - 1));
  for (let y = 0; y < H; y++) border.push(at(0, y), at(W - 1, y));
  return not(floodFrom(border, (i) => !m[i]));
}
/** Largest 4-connected component of a mask. */
function largest(m) {
  const seen = new Uint8Array(N);
  let best = null, bestSize = 0;
  for (let i = 0; i < N; i++) {
    if (!m[i] || seen[i]) continue;
    const comp = floodFrom([i], (j) => m[j] && !seen[j]);
    let size = 0;
    for (let j = 0; j < N; j++) if (comp[j]) { seen[j] = 1; size++; }
    if (size > bestSize) { bestSize = size; best = comp; }
  }
  return best ?? new Uint8Array(N);
}

// ---------- 1. background (red + cream letters) ----------
const isBg = (i) => isRed(px(i)) || (srcY(i) <= LETTER_MAX_Y && isLetter(px(i)));
const borderSeeds = [];
for (let x = 0; x < W; x++) borderSeeds.push(at(x, 0), at(x, H - 1));
for (let y = 0; y < H; y++) borderSeeds.push(at(0, y), at(W - 1, y));
const outerBg = floodFrom(borderSeeds, isBg);
// Red pockets enclosed by arms and hood are background too.
const pockets = new Uint8Array(N);
{
  const red = new Uint8Array(N);
  for (let i = 0; i < N; i++) red[i] = !outerBg[i] && srcY(i) < LAPTOP_TOP_Y && isPureRed(px(i)) ? 1 : 0;
  const seen = new Uint8Array(N);
  for (let i = 0; i < N; i++) {
    if (!red[i] || seen[i]) continue;
    const comp = floodFrom([i], (j) => red[j]);
    let size = 0;
    for (let j = 0; j < N; j++) if (comp[j]) { seen[j] = 1; size++; }
    if (size > 200) for (let j = 0; j < N; j++) if (comp[j]) pockets[j] = 1;
  }
}
/** Morphological opening: removes lines thinner than ~3px (letter outlines touching the fingers). */
function open(m) {
  const eroded = not(dilate(not(m), 1));
  return and(dilate(eroded, 1), m);
}
// Keep only the figure itself: drops stray letter-edge fragments and hairlines above the head.
const fgRaw = largest(not(or(outerBg, dilate(pockets, 1).map((v, i) => (v && (pockets[i] || isRed(px(i))) ? 1 : 0)))));
const isTop = (i) => srcY(i) <= LETTER_MAX_Y;
const opened = open(fgRaw);
const fg = largest(fgRaw.map((v, i) => (isTop(i) ? opened[i] : v)));
const bg = not(fg);

// Alpha: solid inside; edge pixels get partial alpha by how close they are to the background colour.
const alpha = new Uint8Array(N);
const edge = and(fg, dilate(bg, 1));
for (let i = 0; i < N; i++) {
  if (!fg[i]) continue;
  if (!edge[i]) { alpha[i] = 255; continue; }
  const [r, g, b] = px(i);
  const redness = Math.max(0, r - Math.max(g, b)); // ~180 on the red background, ~0-80 on the figure
  const light = srcY(i) <= LETTER_MAX_Y ? Math.max(0, (Math.min(r, g, b) - 120) / 1.2) : 0; // letter fringe
  alpha[i] = Math.max(60, Math.min(255, 255 - Math.max(redness - 70, 0) * 1.4 - light));
}

// ---------- 2. hand + drop masks ----------
const region = (poly) => polygon(toLocal(poly));
const drop = dilate(fillHoles(largest(where(and(region(DROP_BOX), fg), isDropTone))), 1);

// Everything below the drop is rebuilt from skin tones only (no dark hair bleeding in), so when
// the drop fades out the temple and fingertip underneath look whole. All other layers use this
// cleaned image; only the drop layer keeps the original pixels.
const original = Buffer.from(rgb);
{
  const cleaned = inpaint(dilate(drop, 2), (i) => isSkin(px(i)));
  for (let i = 0; i < N; i++) for (let c = 0; c < 3; c++) rgb[i * 3 + c] = cleaned[i * 4 + c];
}

// Pupils: dark blob (plus its highlight) in each eye. The eye whites underneath are
// rebuilt from eye-white pixels only, so the pupils can move without leaving a hole.
const eyes = or(region(EYE_LEFT), region(EYE_RIGHT));
const pupilIn = (poly) => and(dilate(fillHoles(largest(where(and(region(poly), fg), isDark))), 1), eyes);
const pupils = or(pupilIn(PUPIL_LEFT), pupilIn(PUPIL_RIGHT));
const eyeOpening = and(fillHoles(or(and(where(eyes, isEyeWhite), eyes), pupils)), eyes);
{
  const cleaned = inpaint(dilate(pupils, 1), (i) => eyes[i] && isEyeWhite(px(i)));
  for (let i = 0; i < N; i++) for (let c = 0; c < 3; c++) rgb[i * 3 + c] = cleaned[i * 4 + c];
}

const skin = where(fg, isSkin);
const fingers = (poly) => and(dilate(fillHoles(largest(and(region(poly), skin))), 1), fg);
// Palm = skin inside the region, holes filled, plus its 1px outline; never the black sleeve or hair.
const palm = (poly) => and(dilate(fillHoles(and(region(poly), skin)), 1), and(region(poly), fg));

const handLeft = or(fingers(FINGERS_LEFT), palm(PALM_LEFT));
const handRight = or(fingers(FINGERS_RIGHT), palm(PALM_RIGHT));
const hands = or(handLeft, handRight);
const palms = or(palm(PALM_LEFT), palm(PALM_RIGHT));

// ---------- 3. fill in what the moving parts covered (onion-peel diffusion) ----------
/** Fills holeMask from its surroundings; only pixels passing canSource are used as colour sources. */
function inpaint(holeMask, canSource = () => true) {
  // premultiplied RGBA, so transparent neighbours pull the fill towards transparent
  const buf = new Float32Array(N * 4);
  for (let i = 0; i < N; i++) {
    const a = alpha[i] / 255;
    buf[i * 4] = rgb[i * 3] * a; buf[i * 4 + 1] = rgb[i * 3 + 1] * a; buf[i * 4 + 2] = rgb[i * 3 + 2] * a; buf[i * 4 + 3] = a;
  }
  const known = holeMask.map((h, i) => (!h && canSource(i) ? 1 : 0));
  let grew = true;
  while (grew) {
    grew = false;
    const add = [];
    for (let i = 0; i < N; i++) {
      if (known[i] || !holeMask[i]) continue;
      const x = i % W, y = (i / W) | 0;
      const acc = [0, 0, 0, 0]; let n = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const nx = x + dx, ny = y + dy;
        if ((dx || dy) && nx >= 0 && ny >= 0 && nx < W && ny < H && known[at(nx, ny)]) {
          const j = at(nx, ny); for (let c = 0; c < 4; c++) acc[c] += buf[j * 4 + c]; n++;
        }
      }
      if (n) { add.push([i, acc.map((v) => v / n)]); grew = true; }
    }
    for (const [i, v] of add) { for (let c = 0; c < 4; c++) buf[i * 4 + c] = v[c]; known[i] = 1; }
  }
  for (let pass = 0; pass < 4; pass++) {
    const copy = buf.slice();
    for (let i = 0; i < N; i++) {
      if (!holeMask[i]) continue;
      const x = i % W, y = (i / W) | 0;
      const acc = [0, 0, 0, 0]; let n = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const nx = x + dx, ny = y + dy;
        if (nx >= 0 && ny >= 0 && nx < W && ny < H && (holeMask[at(nx, ny)] || canSource(at(nx, ny)))) { const j = at(nx, ny); for (let c = 0; c < 4; c++) acc[c] += copy[j * 4 + c]; n++; }
      }
      if (n) for (let c = 0; c < 4; c++) buf[i * 4 + c] = acc[c] / n;
    }
  }
  const out = Buffer.alloc(N * 4);
  for (let i = 0; i < N; i++) {
    const a = buf[i * 4 + 3];
    out[i * 4 + 3] = Math.round(a * 255);
    for (let c = 0; c < 3; c++) out[i * 4 + c] = a > 0.004 ? Math.min(255, Math.round(buf[i * 4 + c] / a)) : 0;
  }
  return out;
}

/** Pixels of src where mask is set, transparent elsewhere. */
function layer(mask, src = rgb) {
  const out = Buffer.alloc(N * 4);
  for (let i = 0; i < N; i++) {
    if (!mask[i]) continue;
    out[i * 4] = src[i * 3]; out[i * 4 + 1] = src[i * 3 + 1]; out[i * 4 + 2] = src[i * 3 + 2]; out[i * 4 + 3] = alpha[i];
  }
  return out;
}

const base = inpaint(dilate(hands, 2));
// Front: what sits in front of the palms (ears, face edge, sleeve cuffs), in its original place.
const front = and(and(dilate(palms, 7), not(hands)), fg);

const save = (buf, name) =>
  sharp(buf, { raw: { width: W, height: H, channels: 4 } })
    .webp({ quality: 90, alphaQuality: 100, effort: 6 })
    .toFile(`${OUT}/${name}.webp`);

await Promise.all([
  save(base, "char-base"),
  save(layer(handLeft), "char-hand-left"),
  save(layer(handRight), "char-hand-right"),
  save(layer(front), "char-front"),
  save(layer(drop, original), "char-drop"),
  save(layer(pupils, original), "char-pupils"),
  sharp(Buffer.from(Array.from(eyeOpening).flatMap((v) => [255, 255, 255, v ? 255 : 0])), { raw: { width: W, height: H, channels: 4 } })
    .png({ compressionLevel: 9 })
    .toFile(`${OUT}/char-eyes-mask.png`),
]);

const count = (m) => m.reduce((s, v) => s + v, 0);
console.log(`canvas ${W}x${H}; hand L ${count(handLeft)}px, hand R ${count(handRight)}px, drop ${count(drop)}px, front ${count(front)}px`);
