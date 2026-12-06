import { bindDrag } from "@ui-sdk/core";
import { scrubTo, stepBy, stepFromKey } from "@ui-sdk/core/number";

const section = document.querySelector("#try");
const text = section.querySelector(".type-text");
const font = section.querySelector('[aria-label="Typeface"]');
const figures = section.querySelector('[aria-label="Figure spacing"]');
const autoOptical = section.querySelector(".optical-mode input");
const materialSettings = section.querySelector(".material-settings");
const exposureStyle = section.querySelector("#exposure-style");
const letterJoins = section.querySelector("#letter-joins");
const contact = section.querySelector("#viscous-contact");
const blur = contact.querySelector("feGaussianBlur");
const threshold = contact.querySelector("feFuncA");
let lastRadius;
const values = {};
const settings = [
  ["flare", "Flare", 0, 100, 100, "", "#ff9749"],
  ["length", "Flare length", 0, 100, 100, "", "#f0bf74"],
  ["cut", "Chisel", 0, 100, 100, "", "#32dfbb"],
  ["counter", "Counter tension", 0, 100, 50, "", "#dcab70"],
  ["balance", "Counter balance", 0, 100, 50, "", "#c6a9ec"],
  ["relief", "Shoulder relief", 0, 100, 50, "", "#95d4cb"],
  ["trap", "Ink traps", 0, 100, 0, "", "#dc9eff"],
  ["exposure", "Exposure", -100, 100, 0, "", "#f0ac86"],
  ["viscosity", "Viscosity", 0, 100, 0, "", "#dc9284"],
  ["weight", "Weight", 100, 900, 640, "", "#ff9749"],
  ["round", "Roundness", 0, 100, 33, "", "#32dfbb"],
  ["optical", "Optical size", 9, 32, 14, "", "#b19dff"],
  ["size", "Size", 8, 240, 104, "px", "#45a4ff"],
  ["height", "Line height", 80, 200, 98, "%", "#ff5376"],
  ["space", "Spacing", -8, 20, 0, "%", "#ffdc46"],
];

function applyType() {
  const original = font.value === "allo";
  const viscosity = exposureStyle.value === "manual" ? values.viscosity : Number(exposureStyle.value);
  document.documentElement.style.setProperty("--exposure", values.exposure);
  document.documentElement.style.setProperty("--viscosity", viscosity);
  text.style.fontFamily = original ? "AlloTester" : "Carved";
  text.style.fontWeight = values.weight;
  text.style.fontVariantNumeric = figures.querySelector(":checked").value;
  text.style.fontOpticalSizing = autoOptical.checked ? "auto" : "none";
  text.style.fontVariationSettings = '"ROND" ' + values.round +
    (original ? "" : ', "FLAR" ' + values.flare + ', "CHSL" ' + values.cut + ', "TRAP" ' + values.trap +
      ', "FLEN" ' + values.length + ', "EXPO" ' + values.exposure + ', "VISC" ' + viscosity + ', "CNTR" ' + values.counter + ', "CBAL" ' + values.balance + ', "SHLD" ' + values.relief) +
    (autoOptical.checked ? "" : ', "opsz" ' + values.optical);
  text.style.fontSize = values.size + "px";
  text.style.lineHeight = values.height / 100;
  text.style.letterSpacing = values.space / 100 + "em";
  text.style.fontKerning = "normal";
  text.style.fontFeatureSettings = original || letterJoins.value === "native"
    ? '"calt", "liga"' : '"calt", "liga", "rclt" 0';

  // Shape the actual laid-out ink once, including kerning and tracking.
  // Increasing the alpha slope with the blur keeps the new edge narrow.
  const dark = Math.max(0, (-values.exposure - 35) / 65);
  const radius = !original && letterJoins.value === "spacing" ? values.size * .08 * dark * viscosity / 100 : 0;
  if (radius === lastRadius) return;
  lastRadius = radius;
  if (radius > 0) {
    const slope = Math.max(1, 2.5 * radius);
    blur.setAttribute("stdDeviation", radius);
    threshold.setAttribute("slope", slope);
    threshold.setAttribute("intercept", .5 - .5 * slope);
  }
  text.style.filter = radius > 0 ? "url(#viscous-contact)" : "none";
}

for (const [id, label, min, max, initial, unit, color] of settings) {
  const group = document.createElement("div");
  group.className = "dial-group";
  group.dataset.axis = id;
  const dial = document.createElement("div");
  dial.className = "dial";
  dial.tabIndex = 0;
  dial.setAttribute("role", "slider");
  dial.setAttribute("aria-label", label);
  dial.setAttribute("aria-valuemin", min);
  dial.setAttribute("aria-valuemax", max);
  dial.style.setProperty("--accent", color);
  group.append(dial, label);
  if (id === "balance") {
    const endpoints = document.createElement("small");
    endpoints.textContent = "0 inner · 50 both · 100 outer";
    group.append(endpoints);
  }
  if (id === "viscosity") {
    const hint = document.createElement("small");
    hint.id = "viscosity-range";
    hint.textContent = "Peaks at −100 Exposure";
    group.append(hint);
    dial.setAttribute("aria-describedby", hint.id);
  }
  section.querySelector(".dials").append(group);
  const range = { min, max, step: 1 };
  function set(value) {
    values[id] = value;
    dial.textContent = value + (unit === "%" ? unit : "");
    dial.setAttribute("aria-valuenow", value);
    dial.setAttribute("aria-valuetext", id === "balance"
      ? ({ 0: "0, inner", 50: "50, balanced", 100: "100, outer" }[value] || value + " on the inner-to-outer scale")
      : value + unit);
    dial.style.setProperty("--angle", (value - min) / (max - min) * 270 + "deg");
  }
  set(initial);
  dial.onkeydown = event => {
    const move = stepFromKey(event);
    if (!move || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    set(stepBy(values[id], move, range));
    applyType();
  };
  dial.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0) return;
    dial.focus();
    const start = values[id];
    bindDrag(dial, event, {
      cancelOnEscape: true,
      onMove({ y }) {
        set(scrubTo(start + (event.clientY - y) * (max - min) / 160, range).value);
        applyType();
      },
      onEnd(_, canceled) { if (canceled) { set(start); applyType(); } }
    });
  };
}
function updateControls() {
  const original = font.value === "allo";
  materialSettings.hidden = original;
  for (const group of section.querySelectorAll(".dial-group")) {
    const axis = group.dataset.axis;
    group.hidden = (original && ["flare", "length", "cut", "trap", "counter", "balance", "relief", "exposure", "viscosity"].includes(axis)) ||
      (axis === "viscosity" && exposureStyle.value !== "manual") ||
      (axis === "optical" && autoOptical.checked);
  }
  applyType();
}
font.onchange = updateControls;
figures.onchange = applyType;
autoOptical.onchange = updateControls;
exposureStyle.onchange = updateControls;
letterJoins.onchange = applyType;
updateControls();

const samples = {
  Headline: "Ensor",
  Counters: "Ensor · minimum · success\nOMEGA · Форма · 14:47\n8088 · ⅜ · €68 · [±] →\n@ © ® ¶ & § ∞",
  Joins: "corner · minimum · g æ ß\n12345 6789 · @ & § ∞\n$15.50 · €27 · ₹34 · ₿0.38\nQ ẞ Я я · бв · KMNWY",
  Contact: "●•●   oOo   )(\n::   ••   ..\n@8   88   ++",
  Pangram: "Sphinx of black quartz, judge my vow.",
  Numbers: "0123456789\n147.25  ·  2 + 2 = 4",
  Clock: "11:11\n08:08\n£101.10",
  Symbols: "8 + 8 = 16   8 ÷ 2 = 4\n− × ± ≠   € £ $ ¥\n% & @ # ! ?   (8) [8] {8}   ← ↑ → ↓",
  Body: "In the soft light of the studio, every letter casts a different shadow. A curve widens, a corner catches the light, and the word takes shape."
};
const sampleGroup = section.querySelector('[aria-label="Sample"]');
function mark(group, selected) {
  for (const button of group.children) button.setAttribute("aria-pressed", button === selected);
}
mark(sampleGroup, sampleGroup.firstElementChild);
sampleGroup.onclick = event => {
  const button = event.target.closest("button");
  if (!button) return;
  text.textContent = samples[button.textContent];
  mark(sampleGroup, button);
};
text.oninput = () => mark(sampleGroup, null);
const align = section.querySelector(".align");
for (const [direction, offset] of [["left", 2], ["center", 5], ["right", 8]]) {
  const button = document.createElement("button");
  button.setAttribute("aria-label", "Align " + direction);
  button.setAttribute("aria-pressed", direction === "center");
  button.innerHTML = '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18"><path fill="none" stroke="currentColor" stroke-width="1.6" d="M2 3h14 M' + offset + ' 7h8 M2 11h14 M' + offset + ' 15h8"/></svg>';
  button.onclick = () => { text.style.textAlign = direction; mark(align, button); };
  align.append(button);
}
