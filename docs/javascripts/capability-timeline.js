// Draws one timeline row per capability, from the JSON block that capability_hooks.py writes.
(function () {
  var COLORS = {Anthropic: "#d97757", OpenAI: "#10a37f", Google: "#4285f4", Meta: "#8b5cf6"};
  var NS = "http://www.w3.org/2000/svg";

  function el(name, attrs, text) {
    var n = document.createElementNS(NS, name);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (text != null) n.textContent = text;
    return n;
  }

  function draw(box, data, lane) {
    var W = 900, left = 16, right = 16, cy = 52, H = 96;
    var t0 = new Date("2023-07-01"), t1 = new Date("2027-01-01");
    var x = function (d) { return left + (new Date(d) - t0) / (t1 - t0) * (W - left - right); };
    var svg = el("svg", {viewBox: "0 0 " + W + " " + H, width: W, role: "img", "aria-label": lane + " timeline"});
    for (var y = 2024; y <= 2026; y++) {
      [["01", "cap-grid"], ["07", "cap-grid-minor"]].forEach(function (m) {
        var gx = x(y + "-" + m[0] + "-01");
        svg.appendChild(el("line", {x1: gx, x2: gx, y1: 14, y2: H - 4, class: m[1]}));
        if (m[0] === "01") svg.appendChild(el("text", {x: gx + 3, y: 11, class: "cap-year"}, String(y)));
      });
    }
    svg.appendChild(el("line", {x1: left, x2: W - right, y1: cy, y2: cy, class: "cap-axis"}));
    var evs = data.events.filter(function (e) { return e.lane === lane; })
                         .sort(function (a, b) { return a.date < b.date ? -1 : 1; });
    // each label takes the first slot (above, below, further above, further below) where it fits
    var slots = [-12, 22, -26, 36], taken = slots.map(function () { return []; });
    evs.forEach(function (e) {
      var cx = x(e.date), w = e.label.length * 6.2 + 8, k = 0;
      var tx = Math.min(Math.max(cx, left + w / 2), W - right - w / 2);  // keep labels inside the chart
      for (; k < slots.length - 1; k++) {
        var clash = taken[k].some(function (r) { return tx - w / 2 < r[1] && tx + w / 2 > r[0]; });
        if (!clash) break;
      }
      taken[k].push([tx - w / 2, tx + w / 2]);
      var ly = cy + slots[k];
      var a = el("a", {href: e.source, target: "_blank", rel: "noopener"});
      var g = el("g", {class: "cap-event"});
      g.appendChild(el("title", {}, e.detail + " (" + e.date + ", " + e.source_name + ")"));
      g.appendChild(el("circle", {cx: cx, cy: cy, r: 6, fill: COLORS[e.company] || "#888"}));
      if (Math.abs(slots[k]) > 20) g.appendChild(el("line", {x1: cx, x2: cx, y1: cy, y2: ly + (slots[k] < 0 ? 3 : -11), class: "cap-axis"}));
      g.appendChild(el("text", {x: tx, y: ly, class: "cap-label", "text-anchor": "middle"}, e.label));
      a.appendChild(g);
      svg.appendChild(a);
    });
    box.appendChild(svg);
  }

  function key(box) {
    Object.keys(COLORS).forEach(function (c) {
      var s = document.createElement("span");
      s.className = "cap-key-item";
      var dot = document.createElement("span");
      dot.className = "cap-dot";
      dot.style.background = COLORS[c];
      s.appendChild(dot);
      s.appendChild(document.createTextNode(c));
      box.appendChild(s);
    });
  }

  function init() {
    var src = document.querySelector(".cap-timeline-data");
    if (!src) return;
    var data = JSON.parse(src.textContent);
    document.querySelectorAll(".cap-key").forEach(function (b) { if (!b.firstChild) key(b); });
    document.querySelectorAll(".cap-timeline").forEach(function (box) {
      if (!box.firstChild) draw(box, data, box.getAttribute("data-lane"));
    });
  }
  if (typeof document === "undefined") return;
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
