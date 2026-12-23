// Draws the capabilities timeline from the JSON block that capability_hooks.py writes.
(function () {
  var COLORS = {Anthropic: "#d97757", OpenAI: "#10a37f", Google: "#4285f4", Meta: "#8b5cf6"};
  var NS = "http://www.w3.org/2000/svg";

  function el(name, attrs, text) {
    var n = document.createElementNS(NS, name);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (text != null) n.textContent = text;
    return n;
  }

  function draw(box, data) {
    var laneH = 80, left = 240, right = 30, top = 34, W = 1100;
    var H = top + data.lanes.length * laneH + 30;
    var t0 = new Date("2023-07-01"), t1 = new Date("2027-01-01");
    var x = function (d) { return left + (new Date(d) - t0) / (t1 - t0) * (W - left - right); };
    var svg = el("svg", {viewBox: "0 0 " + W + " " + H, width: W, role: "img",
                         "aria-label": "Timeline of when each company gave users each capability"});
    for (var y = 2024; y <= 2026; y++) {
      for (var q = 0; q < 12; q += 6) {
        var gx = x(y + "-" + (q ? "07" : "01") + "-01");
        svg.appendChild(el("line", {x1: gx, x2: gx, y1: top - 10, y2: H - 24, class: q ? "cap-grid-minor" : "cap-grid"}));
        if (!q) svg.appendChild(el("text", {x: gx, y: top - 16, class: "cap-year", "text-anchor": "middle"}, String(y)));
      }
    }
    data.lanes.forEach(function (lane, i) {
      var cy = top + i * laneH + laneH / 2;
      svg.appendChild(el("text", {x: left - 12, y: cy + 4, class: "cap-lane", "text-anchor": "end"}, lane));
      svg.appendChild(el("line", {x1: left, x2: W - right, y1: cy, y2: cy, class: "cap-axis"}));
      var evs = data.events.filter(function (e) { return e.lane === lane; })
                           .sort(function (a, b) { return a.date < b.date ? -1 : 1; });
      // put each label in the first slot (above, below, further above, further below) where it fits
      var slots = [-12, 22, -26, 36], taken = slots.map(function () { return []; });
      evs.forEach(function (e) {
        var cx = x(e.date), w = e.label.length * 6.2 + 8, k = 0;
        for (; k < slots.length - 1; k++) {
          var clash = taken[k].some(function (r) { return cx - w / 2 < r[1] && cx + w / 2 > r[0]; });
          if (!clash) break;
        }
        taken[k].push([cx - w / 2, cx + w / 2]);
        var ly = cy + slots[k];
        var a = el("a", {href: e.source, target: "_blank", rel: "noopener"});
        var g = el("g", {class: "cap-event"});
        g.appendChild(el("title", {}, e.detail + " (" + e.date + ", " + e.source_name + ")"));
        g.appendChild(el("circle", {cx: cx, cy: cy, r: 6, fill: COLORS[e.company] || "#888"}));
        if (Math.abs(slots[k]) > 20) g.appendChild(el("line", {x1: cx, x2: cx, y1: cy, y2: ly + (slots[k] < 0 ? 3 : -11), class: "cap-axis"}));
        g.appendChild(el("text", {x: cx, y: ly, class: "cap-label", "text-anchor": "middle"}, e.label));
        a.appendChild(g);
        svg.appendChild(a);
      });
    });
    var lx = left;
    Object.keys(COLORS).forEach(function (c) {
      svg.appendChild(el("circle", {cx: lx, cy: H - 10, r: 5, fill: COLORS[c]}));
      svg.appendChild(el("text", {x: lx + 10, y: H - 6, class: "cap-key"}, c));
      lx += 110;
    });
    box.appendChild(svg);
  }

  function init() {
    document.querySelectorAll(".cap-timeline").forEach(function (box) {
      var src = box.parentNode.querySelector(".cap-timeline-data");
      if (src && !box.firstChild) draw(box, JSON.parse(src.textContent));
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
