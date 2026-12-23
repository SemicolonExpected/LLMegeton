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

  var MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  var END = new Date(Date.UTC(2027, 0, 1));  // every row ends here, so right edges line up

  function monthStart(d) { return new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1)); }
  function addMonths(d, n) { return new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + n, 1)); }

  // Each row starts a little before its own first event: about a tenth of its span, at least one month.
  function rowStart(first) {
    var months = (END.getUTCFullYear() - first.getUTCFullYear()) * 12 + END.getUTCMonth() - first.getUTCMonth();
    return addMonths(monthStart(first), -Math.max(1, Math.round(months / 10)));
  }

  // Tick step by span: years for long rows, quarters for medium, months for short.
  function ticks(t0) {
    var months = (END.getUTCFullYear() - t0.getUTCFullYear()) * 12 + END.getUTCMonth() - t0.getUTCMonth();
    var step = months > 30 ? 12 : months > 10 ? 3 : 1, out = [];
    var d = monthStart(t0);
    while (d.getUTCMonth() % step) d = addMonths(d, 1);
    for (; d <= END; d = addMonths(d, step)) {
      var jan = d.getUTCMonth() === 0;
      out.push({d: d, major: jan || step === 1,
                text: step === 12 ? String(d.getUTCFullYear())
                    : jan || out.length === 0 ? MON[d.getUTCMonth()] + " " + d.getUTCFullYear()
                    : MON[d.getUTCMonth()]});
    }
    return out;
  }

  function draw(box, data, lane) {
    var W = 900, left = 16, right = 16, cy = 56, H = 100;
    var evs = data.events.filter(function (e) { return e.lane === lane; })
                         .sort(function (a, b) { return a.date < b.date ? -1 : 1; });
    if (!evs.length) return;
    var t0 = rowStart(new Date(evs[0].date + "T00:00:00Z"));
    var x = function (d) { return left + (d - t0) / (END - t0) * (W - left - right); };
    var svg = el("svg", {viewBox: "0 0 " + W + " " + H, width: W, role: "img",
                         "aria-label": lane + " timeline, " + MON[t0.getUTCMonth()] + " " + t0.getUTCFullYear() + " to Dec 2026"});
    // the row's own start is always labelled, so a shorter scale is never mistaken for a longer one
    svg.appendChild(el("text", {x: left, y: 12, class: "cap-year cap-start"}, MON[t0.getUTCMonth()] + " " + t0.getUTCFullYear()));
    ticks(t0).forEach(function (t, i, all) {
      var gx = x(t.d);
      svg.appendChild(el("line", {x1: gx, x2: gx, y1: 16, y2: H - 4, class: t.major ? "cap-grid" : "cap-grid-minor"}));
      if (i < all.length - 1 && gx - left > 64) svg.appendChild(el("text", {x: gx + 3, y: 12, class: "cap-year"}, t.text));
    });
    svg.appendChild(el("line", {x1: left, x2: W - right, y1: cy, y2: cy, class: "cap-axis"}));
    // each label takes the first slot (above, below, further above, further below) where it fits
    var slots = [-12, 22, -26, 36], taken = slots.map(function () { return []; });
    evs.forEach(function (e) {
      var cx = x(new Date(e.date + "T00:00:00Z")), w = e.label.length * 6.2 + 8, k = 0;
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
