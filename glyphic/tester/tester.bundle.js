(() => {
  var __getOwnPropNames = Object.getOwnPropertyNames;
  var __esm = (fn, res, err) => function __init() {
    if (err) throw err[0];
    try {
      return fn && (res = (0, fn[__getOwnPropNames(fn)[0]])(fn = 0)), res;
    } catch (e) {
      throw err = [e], e;
    }
  };

  // node_modules/@ui-sdk/core/dist/foundation/kernel/events.js
  function isComposing(event) {
    const key = "nativeEvent" in event ? event.nativeEvent : event;
    return key.isComposing === true || key.keyCode === 229;
  }
  var init_events = __esm({
    "node_modules/@ui-sdk/core/dist/foundation/kernel/events.js"() {
    }
  });

  // node_modules/@ui-sdk/core/dist/foundation/drag-and-drop/pointer.js
  function bindDrag(el, down, options) {
    followed.add(down);
    const view = el.ownerDocument.defaultView ?? window;
    const pointerId = down.pointerId;
    let frame = 0;
    let hasPending = false;
    const pending = {
      x: 0,
      y: 0,
      movementX: 0,
      movementY: 0,
      locked: false,
      event: down
    };
    let lastX = down.clientX;
    let lastY = down.clientY;
    let started = !options.threshold && !options.onStart;
    let dragged = false;
    const capture = () => {
      try {
        el.setPointerCapture(pointerId);
      } catch {
      }
    };
    if (!options.threshold) {
      capture();
    }
    const locked = () => el.ownerDocument.pointerLockElement === el;
    const flush = () => {
      frame = 0;
      if (!hasPending) {
        return;
      }
      hasPending = false;
      options.onMove(pending);
      pending.movementX = 0;
      pending.movementY = 0;
    };
    const onMove = (event) => {
      if (event.pointerId !== pointerId) {
        return;
      }
      if (event.pointerType === "mouse" && event.buttons === 0) {
        return end(event, false);
      }
      if (!started) {
        const threshold2 = options.threshold ?? 0;
        const dx = Math.abs(event.clientX - down.clientX);
        const dy = Math.abs(event.clientY - down.clientY);
        if (threshold2 && dx < threshold2 && dy < threshold2) {
          return;
        }
        started = true;
        if (options.onStart?.(event) === false) {
          return stop();
        }
        if (threshold2) {
          capture();
        }
        if (options.cancelOnEscape) {
          el.ownerDocument.addEventListener("keydown", onEscape, true);
        }
      }
      if (!dragged && isDrag(event.clientX - down.clientX, event.clientY - down.clientY)) {
        dragged = true;
        if (options.lock && down.pointerType === "mouse") {
          requestLock(el);
        }
      }
      const isLocked = locked();
      pending.movementX += isLocked ? event.movementX : event.clientX - lastX;
      pending.movementY += isLocked ? event.movementY : event.clientY - lastY;
      pending.x = lastX = event.clientX;
      pending.y = lastY = event.clientY;
      pending.locked = isLocked;
      pending.event = event;
      hasPending = true;
      frame ||= view.requestAnimationFrame(flush);
    };
    const onUp = (event) => {
      if (event.pointerId !== pointerId) {
        return;
      }
      if (dragged) {
        swallowNextClick(el.ownerDocument);
      }
      end(event, false);
    };
    const onCancel = (event) => {
      if (event.pointerId === pointerId) {
        end(event, true);
      }
    };
    const onEscape = (event) => {
      if (event.key !== "Escape") {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      if (dragged) {
        swallowNextClick(el.ownerDocument, true, pointerId);
      }
      end(pending.event, true);
    };
    const listeners = [
      ["pointermove", onMove],
      ["pointerup", onUp],
      ["pointercancel", onCancel]
    ];
    for (const [type, listener] of listeners) {
      el.ownerDocument.addEventListener(type, listener);
    }
    if (started && options.cancelOnEscape) {
      el.ownerDocument.addEventListener("keydown", onEscape, true);
    }
    function stop() {
      if (frame) {
        view.cancelAnimationFrame(frame);
      }
      frame = 0;
      for (const [type, listener] of listeners) {
        el.ownerDocument.removeEventListener(type, listener);
      }
      el.ownerDocument.removeEventListener("keydown", onEscape, true);
      if (el.hasPointerCapture?.(pointerId)) {
        el.releasePointerCapture(pointerId);
      }
      if (locked()) {
        el.ownerDocument.exitPointerLock();
      }
    }
    function end(event, canceled) {
      flush();
      stop();
      options.onEnd(event, canceled);
    }
    return stop;
  }
  function isDrag(dx, dy) {
    return Math.abs(dx) >= dragThreshold || Math.abs(dy) >= dragThreshold;
  }
  function requestLock(el) {
    if (typeof el.requestPointerLock !== "function") {
      return;
    }
    try {
      const result = el.requestPointerLock();
      if (result instanceof Promise) {
        result.catch(() => {
        });
      }
    } catch {
    }
  }
  function swallowNextClick(doc, untilRelease = false, pointerId) {
    const view = doc.defaultView ?? window;
    const ours = (event) => pointerId === void 0 || !("pointerId" in event) || event.pointerId === pointerId;
    const swallow = (event) => {
      if (!ours(event)) {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      doc.removeEventListener("click", swallow, true);
      doc.removeEventListener("auxclick", swallow, true);
    };
    const forget = () => {
      doc.removeEventListener("click", swallow, true);
      doc.removeEventListener("auxclick", swallow, true);
      doc.removeEventListener("pointerdown", press, true);
      doc.removeEventListener("pointerup", release, true);
      doc.removeEventListener("pointercancel", release, true);
    };
    const press = (event) => ours(event) && forget();
    const release = (event) => ours(event) && view.setTimeout(forget);
    doc.addEventListener("click", swallow, true);
    doc.addEventListener("auxclick", swallow, true);
    doc.addEventListener("pointerdown", press, true);
    if (!untilRelease) {
      return view.setTimeout(forget);
    }
    doc.addEventListener("pointerup", release, true);
    doc.addEventListener("pointercancel", release, true);
  }
  var followed, dragThreshold;
  var init_pointer = __esm({
    "node_modules/@ui-sdk/core/dist/foundation/drag-and-drop/pointer.js"() {
      followed = /* @__PURE__ */ new WeakSet();
      dragThreshold = 3;
    }
  });

  // node_modules/@ui-sdk/core/dist/index.js
  init_pointer();

  // node_modules/@ui-sdk/core/dist/foundation/number/steps.js
  function clamp(value, min, max) {
    return Math.min(Math.max(value, min), max);
  }
  function decimalsOf(value) {
    if (!Number.isFinite(value) || Number.isInteger(value)) {
      return 0;
    }
    const [mantissa, exponent] = String(value).toLowerCase().split("e");
    const decimals = (mantissa.split(".")[1] ?? "").length;
    return Math.max(0, decimals - Number(exponent ?? 0));
  }
  function roundTo(value, decimals) {
    return Number(value.toFixed(Math.min(decimals, 100)));
  }
  function stepCount(distance, step) {
    return Number((distance / step).toPrecision(15));
  }
  function stepBase(range) {
    return Number.isFinite(range.min) ? range.min : 0;
  }
  function precisionOf(range) {
    return Math.max(decimalsOf(range.step), decimalsOf(stepBase(range)));
  }
  function maxOnGrid(range) {
    if (!Number.isFinite(range.max) || !(range.step > 0)) {
      return range.max;
    }
    const base = stepBase(range);
    const steps = Math.floor(stepCount(range.max - base, range.step));
    return roundTo(base + steps * range.step, precisionOf(range));
  }
  function onGrid(value, range, round = Math.round) {
    if (!(range.step > 0)) {
      return value;
    }
    const base = stepBase(range);
    return roundTo(
      base + round(stepCount(value - base, range.step)) * range.step,
      precisionOf(range)
    );
  }
  function snapToStep(value, range) {
    if (!(range.step > 0)) {
      return clamp(value, range.min, range.max);
    }
    return roundTo(
      clamp(onGrid(value, range), range.min, maxOnGrid(range)),
      precisionOf(range)
    );
  }
  function stepValue(value, steps, range) {
    if (!(range.step > 0)) {
      return clamp(value + steps, range.min, range.max);
    }
    const base = stepBase(range);
    const position = stepCount(value - base, range.step);
    const onGrid2 = Number.isInteger(position);
    const from = onGrid2 ? position : steps > 0 ? Math.floor(position) : Math.ceil(position);
    const next = base + (from + steps) * range.step;
    return roundTo(clamp(next, range.min, maxOnGrid(range)), precisionOf(range));
  }
  function stepOnGrid(value, move, range) {
    if (move.size === "large") {
      return snapToStep(
        clamp(
          value + move.direction * (range.largeStep ?? range.step * 10),
          range.min,
          range.max
        ),
        range
      );
    }
    if (move.size === "small" && range.smallStep) {
      return stepValue(value, move.direction, { ...range, step: range.smallStep });
    }
    return stepValue(value, move.direction, range);
  }
  function stepBy(value, move, range, { snap = true } = {}) {
    if ("bound" in move) {
      return move.bound === "min" ? range.min : maxOnGrid(range);
    }
    const next = stepOnGrid(value, move, range);
    if (!snap || !range.snap) {
      return next;
    }
    const { points, threshold: threshold2 } = range.snap;
    const direction = move.direction;
    let stop;
    for (const point of points) {
      const ahead = (point - value) * direction > 0;
      const reached = (next + direction * threshold2 - point) * direction >= 0;
      if (ahead && reached && (stop === void 0 || (point - stop) * direction < 0)) {
        stop = point;
      }
    }
    return stop === void 0 ? next : clamp(stop, range.min, range.max);
  }
  function scrubTo(value, range, {
    snap = true,
    ease
  } = {}) {
    let nearest;
    const threshold2 = range.snap?.threshold ?? 0;
    if (snap && range.snap) {
      for (const point2 of range.snap.points) {
        if (Math.abs(point2 - value) <= threshold2 && (nearest === void 0 || Math.abs(point2 - value) < Math.abs(nearest - value))) {
          nearest = point2;
        }
      }
    }
    if (nearest === void 0) {
      return { value: snapToStep(value, range), point: void 0 };
    }
    const point = clamp(nearest, range.min, range.max);
    if (!ease || !(threshold2 > 0)) {
      return { value: point, point };
    }
    const closeness = 1 - Math.abs(point - value) / threshold2;
    const pull = ease === true ? closeness : ease(closeness);
    return {
      value: clamp(value + (point - value) * pull, range.min, range.max),
      point
    };
  }

  // node_modules/@ui-sdk/core/dist/foundation/number/keys.js
  init_events();
  function stepFromKey(event, {
    orientation = "horizontal",
    dir = "ltr",
    arrows = "all"
  } = {}) {
    if (isComposing(event)) {
      return null;
    }
    if (event.key === "Home") {
      return { bound: "min" };
    }
    if (event.key === "End") {
      return { bound: "max" };
    }
    if (event.key === "PageUp" || event.key === "PageDown") {
      return {
        direction: event.key === "PageUp" ? 1 : -1,
        size: "large"
      };
    }
    const flip = dir === "rtl" && orientation === "horizontal" ? -1 : 1;
    const vertical = arrows === "horizontal" ? 0 : event.key === "ArrowUp" ? 1 : event.key === "ArrowDown" ? -1 : 0;
    const horizontal = arrows === "vertical" ? 0 : event.key === "ArrowRight" ? flip : event.key === "ArrowLeft" ? -flip : 0;
    const direction = vertical || horizontal;
    if (!direction) {
      return null;
    }
    return {
      direction,
      size: event.shiftKey ? "large" : event.altKey ? "small" : "step"
    };
  }

  // tester.js
  var section = document.querySelector("#try");
  var text = section.querySelector(".type-text");
  var font = section.querySelector('[aria-label="Typeface"]');
  var figures = section.querySelector('[aria-label="Figure spacing"]');
  var autoOptical = section.querySelector(".optical-mode input");
  var materialSettings = section.querySelector(".material-settings");
  var exposureStyle = section.querySelector("#exposure-style");
  var letterJoins = section.querySelector("#letter-joins");
  var contact = section.querySelector("#viscous-contact");
  var blur = contact.querySelector("feGaussianBlur");
  var threshold = contact.querySelector("feFuncA");
  var lastRadius;
  var values = {};
  var settings = [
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
    ["space", "Spacing", -8, 20, 0, "%", "#ffdc46"]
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
    text.style.fontVariationSettings = '"ROND" ' + values.round + (original ? "" : ', "FLAR" ' + values.flare + ', "CHSL" ' + values.cut + ', "TRAP" ' + values.trap + ', "FLEN" ' + values.length + ', "EXPO" ' + values.exposure + ', "VISC" ' + viscosity + ', "CNTR" ' + values.counter + ', "CBAL" ' + values.balance + ', "SHLD" ' + values.relief) + (autoOptical.checked ? "" : ', "opsz" ' + values.optical);
    text.style.fontSize = values.size + "px";
    text.style.lineHeight = values.height / 100;
    text.style.letterSpacing = values.space / 100 + "em";
    text.style.fontKerning = "normal";
    text.style.fontFeatureSettings = original || letterJoins.value === "native" ? '"calt", "liga"' : '"calt", "liga", "rclt" 0';
    const dark = Math.max(0, (-values.exposure - 35) / 65);
    const radius = !original && letterJoins.value === "spacing" ? values.size * 0.08 * dark * viscosity / 100 : 0;
    if (radius === lastRadius) return;
    lastRadius = radius;
    if (radius > 0) {
      const slope = Math.max(1, 2.5 * radius);
      blur.setAttribute("stdDeviation", radius);
      threshold.setAttribute("slope", slope);
      threshold.setAttribute("intercept", 0.5 - 0.5 * slope);
    }
    text.style.filter = radius > 0 ? "url(#viscous-contact)" : "none";
  }
  for (const [id, label, min, max, initial, unit, color] of settings) {
    let set = function(value) {
      values[id] = value;
      dial.textContent = value + (unit === "%" ? unit : "");
      dial.setAttribute("aria-valuenow", value);
      dial.setAttribute("aria-valuetext", id === "balance" ? { 0: "0, inner", 50: "50, balanced", 100: "100, outer" }[value] || value + " on the inner-to-outer scale" : value + unit);
      dial.style.setProperty("--angle", (value - min) / (max - min) * 270 + "deg");
    };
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
      endpoints.textContent = "0 inner \xB7 50 both \xB7 100 outer";
      group.append(endpoints);
    }
    if (id === "viscosity") {
      const hint = document.createElement("small");
      hint.id = "viscosity-range";
      hint.textContent = "Peaks at \u2212100 Exposure";
      group.append(hint);
      dial.setAttribute("aria-describedby", hint.id);
    }
    section.querySelector(".dials").append(group);
    const range = { min, max, step: 1 };
    set(initial);
    dial.onkeydown = (event) => {
      const move = stepFromKey(event);
      if (!move || event.ctrlKey || event.metaKey) return;
      event.preventDefault();
      set(stepBy(values[id], move, range));
      applyType();
    };
    dial.onpointerdown = (event) => {
      if (!event.isPrimary || event.button !== 0) return;
      dial.focus();
      const start = values[id];
      bindDrag(dial, event, {
        cancelOnEscape: true,
        onMove({ y }) {
          set(scrubTo(start + (event.clientY - y) * (max - min) / 160, range).value);
          applyType();
        },
        onEnd(_, canceled) {
          if (canceled) {
            set(start);
            applyType();
          }
        }
      });
    };
  }
  function updateControls() {
    const original = font.value === "allo";
    materialSettings.hidden = original;
    for (const group of section.querySelectorAll(".dial-group")) {
      const axis = group.dataset.axis;
      group.hidden = original && ["flare", "length", "cut", "trap", "counter", "balance", "relief", "exposure", "viscosity"].includes(axis) || axis === "viscosity" && exposureStyle.value !== "manual" || axis === "optical" && autoOptical.checked;
    }
    applyType();
  }
  font.onchange = updateControls;
  figures.onchange = applyType;
  autoOptical.onchange = updateControls;
  exposureStyle.onchange = updateControls;
  letterJoins.onchange = applyType;
  updateControls();
  var samples = {
    Headline: "Ensor",
    Counters: "Ensor \xB7 minimum \xB7 success\nOMEGA \xB7 \u0424\u043E\u0440\u043C\u0430 \xB7 14:47\n8088 \xB7 \u215C \xB7 \u20AC68 \xB7 [\xB1] \u2192\n@ \xA9 \xAE \xB6 & \xA7 \u221E",
    Joins: "corner \xB7 minimum \xB7 g \xE6 \xDF\n12345 6789 \xB7 @ & \xA7 \u221E\n$15.50 \xB7 \u20AC27 \xB7 \u20B934 \xB7 \u20BF0.38\nQ \u1E9E \u042F \u044F \xB7 \u0431\u0432 \xB7 KMNWY",
    Contact: "\u25CF\u2022\u25CF   oOo   )(\n::   \u2022\u2022   ..\n@8   88   ++",
    Pangram: "Sphinx of black quartz, judge my vow.",
    Numbers: "0123456789\n147.25  \xB7  2 + 2 = 4",
    Clock: "11:11\n08:08\n\xA3101.10",
    Symbols: "8 + 8 = 16   8 \xF7 2 = 4\n\u2212 \xD7 \xB1 \u2260   \u20AC \xA3 $ \xA5\n% & @ # ! ?   (8) [8] {8}   \u2190 \u2191 \u2192 \u2193",
    Body: "In the soft light of the studio, every letter casts a different shadow. A curve widens, a corner catches the light, and the word takes shape."
  };
  var sampleGroup = section.querySelector('[aria-label="Sample"]');
  function mark(group, selected) {
    for (const button of group.children) button.setAttribute("aria-pressed", button === selected);
  }
  mark(sampleGroup, sampleGroup.firstElementChild);
  sampleGroup.onclick = (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    text.textContent = samples[button.textContent];
    mark(sampleGroup, button);
  };
  text.oninput = () => mark(sampleGroup, null);
  var align = section.querySelector(".align");
  for (const [direction, offset] of [["left", 2], ["center", 5], ["right", 8]]) {
    const button = document.createElement("button");
    button.setAttribute("aria-label", "Align " + direction);
    button.setAttribute("aria-pressed", direction === "center");
    button.innerHTML = '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 18 18"><path fill="none" stroke="currentColor" stroke-width="1.6" d="M2 3h14 M' + offset + " 7h8 M2 11h14 M" + offset + ' 15h8"/></svg>';
    button.onclick = () => {
      text.style.textAlign = direction;
      mark(align, button);
    };
    align.append(button);
  }
})();
