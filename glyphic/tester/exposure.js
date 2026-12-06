// H stem widths measured at 416 px/em in the text and display optical masters.
const stems = [
  [100, 10, 9], [250, 24, 22], [400, 38, 35], [640, 56, 57], [900, 81, 85],
];

function stemWidth(weight, opticalSize) {
  const optical = Math.max(0, Math.min(1, (opticalSize - 9) / 23));
  const high = stems.findIndex(row => row[0] >= weight);
  const a = stems[Math.max(high - 1, 0)], b = stems[high];
  const fraction = a === b ? 0 : (weight - a[0]) / (b[0] - a[0]);
  const text = a[1] + fraction * (b[1] - a[1]);
  const display = a[2] + fraction * (b[2] - a[2]);
  return text + optical * (display - text);
}

export function applyExposure(text, filter, exposure, weight, size, opticalSize) {
  if (exposure === 0) {
    text.style.filter = "";
    return;
  }
  const amount = Math.abs(exposure) / 100;
  const stem = stemWidth(weight, opticalSize);
  const ratio = stem / stemWidth(400, opticalSize);
  const guard = Math.min(1, ratio);
  let radius = (.4 + 3.6 * amount) * guard;
  let threshold = .5 + .26 * exposure / 100;
  if (exposure < 0) {
    const tail = Math.max(0, (amount - .4) / .6) ** 2;
    radius += 5 * tail;
    threshold -= .15 * tail;
  } else if (exposure > 30) {
    const t = (amount - .3) / .7;
    const blend = t * t * (3 - 2 * t);
    const heavy = Math.max(0, Math.min(1, (ratio - 1.65) / .75));
    radius += blend * ((.45 + .04 * heavy) * stem / 4 - 4 * guard);
    threshold += .02 * blend;
  }

  // Ease from the original antialiasing into the optical mask near neutral.
  const onset = Math.min(1, amount * 10);
  const slope = 1 + onset * 59;
  filter.querySelector("feGaussianBlur").setAttribute("stdDeviation", radius * size / 104 * onset);
  const alpha = filter.querySelector("feFuncA");
  alpha.setAttribute("slope", slope);
  alpha.setAttribute("intercept", .5 - threshold * slope);

  // Union with the source on the dark side, so thin strokes retain their ink.
  const keep = exposure < 0 ? onset : 0;
  const union = filter.querySelector('[result="ink"]');
  union.setAttribute("k1", -keep);
  union.setAttribute("k2", keep);
  text.style.filter = "url(#exposure-filter)";
}
