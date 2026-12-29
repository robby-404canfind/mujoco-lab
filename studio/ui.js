"use strict";
const $ = id => document.getElementById(id);
const fmt = (x, unit, digits = 2) => Number(x.toFixed(digits)).toFixed(digits) + " " + unit;
const eye = () => ({az: 0, el: 0, zoom: 1});
let cam = eye(), target = 0, remaining = 0, playing = false, drag = null;
let pending = null, timer = 0, previous = null, busy = false;

function toggle(running) {
  playing = running;
  clearTimeout(timer);
  $("play").textContent = playing ? "Ⅱ Pause" : "▶ Play";
}

function busyState(state, text = "Running the simulation…") {
  $("loading").textContent = text;
  $("loading").hidden = !state;
  for (const b of document.querySelectorAll(".transport button, #angle, .presets button")) {
    b.disabled = state;
  }
}

function metrics(info) {
  $("clock").textContent = fmt(info.t, "s");
  const rows = [
    ["Actual angle", fmt(info.q, "rad", 3)],
    ["Angular velocity", fmt(info.v, "rad/s")],
    ["Target − actual", fmt(target - info.q, "rad", 3)],
  ];
  $("values").replaceChildren();
  for (const [label, value] of rows) {
    const line = document.createElement("div"), v = document.createElement("strong");
    line.className = "metric";
    line.textContent = label;
    v.textContent = value;
    line.append(v);
    $("values").append(line);
  }
}

async function request(extra = {}) {
  clearTimeout(timer);
  const packet = {target, ...cam, steps: 0, ...extra};
  if (busy) {
    // Merge high-frequency camera events without dropping a queued reset.
    if (pending && !packet.reset) {
      packet.reload = pending.reload;
      packet.reset = pending.reset;
      packet.steps = Math.min(500, packet.steps + pending.steps);
    }
    pending = packet;
    return;
  }
  busy = true;
  const start = performance.now();
  try {
    const response = await fetch("/frame", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(packet)
    });
    if (!response.ok) throw Error((await response.json()).error || "Check the settings.");
    const data = JSON.parse(response.headers.get("X-Lab"));
    const url = URL.createObjectURL(await response.blob());
    $("frame").src = url;
    $("frame").hidden = false;
    if (previous) URL.revokeObjectURL(previous);
    previous = url;
    if (!pending) {
      busyState(false);
      metrics(data);
    }
  } catch (error) {
    toggle(false);
    remaining = 0;
    busyState(true, error.message + "  Select the first joint again.");
  } finally {
    busy = false;
    if (pending) {
      const next = pending;
      pending = null;
      request(next);
    } else if (playing || remaining > 0) {
      timer = setTimeout(tick, Math.max(0, 40 - (performance.now() - start)));
    }
  }
}

function tick() {
  if (!playing && remaining <= 0) return;
  if (remaining > 0) remaining--;
  request({steps: 20});
}

function angle(x) {
  target = x / 100;
  $("angle").value = x;
  $("target").textContent = fmt(target, "rad");
  for (const b of document.querySelectorAll("[data-q]")) {
    b.setAttribute("aria-pressed", Number(b.dataset.q) === x);
  }
}

function setTarget(x) {
  angle(x);
  remaining = 25;
  tick();
}

function reset(reload = false) {
  toggle(false);
  remaining = 0;
  angle(0);
  if (reload) {
    cam = eye();
    busyState(true);
  }
  request({reload, reset: true});
}

$("angle").oninput = e => setTarget(Number(e.target.value));
document.querySelectorAll("[data-q]").forEach(b => b.onclick = () => setTarget(Number(b.dataset.q)));
$("tabs").firstElementChild.onclick = () => reset(true);
$("play").onclick = () => {
  if (playing || remaining > 0) {
    remaining = 0;
    toggle(false);
  } else {
    toggle(true);
    tick();
  }
};
$("reset").onclick = () => reset();
$("step").onclick = () => {
  toggle(false);
  remaining = 0;
  request({steps: 20});
};
$("home").onclick = () => { cam = eye(); request(); };
function zoom(r) {
  cam.zoom = Math.min(2.3, Math.max(.55, cam.zoom * r));
  request();
}
$("in").onclick = () => zoom(.84);
$("out").onclick = () => zoom(1.19);
$("view").onwheel = e => {
  if ($("home").disabled) return;
  e.preventDefault();
  zoom(e.deltaY > 0 ? 1.1 : .91);
};
$("view").onpointerdown = e => {
  if ($("home").disabled) return;
  drag = [e.clientX, e.clientY, cam.az, cam.el];
  $("view").setPointerCapture(e.pointerId);
};
$("view").onpointermove = e => {
  if (!drag) return;
  cam.az = (drag[2] - (e.clientX - drag[0]) * .52) % 360;
  cam.el = Math.max(-90, Math.min(90, drag[3] - (e.clientY - drag[1]) * .35));
  request();
};
$("view").onlostpointercapture = () => drag = null;

async function start() {
  busyState(true);
  const config = await (await fetch("/config")).json();
  $("env").textContent = "Container " + config.system + " · " + config.machine + " · MuJoCo " + config.version;
  reset(true);
}
start().catch(() => busyState(true, "Run docker compose up -d in the terminal and reload."));
