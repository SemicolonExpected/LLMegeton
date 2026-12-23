// Prompt diffs page: compares two snapshots section by section, from the
// sections.json the build writes and the raw prompt files it points to.
(function () {
  function h(tag, attrs, kids) {
    var n = document.createElement(tag);
    for (var k in (attrs || {})) {
      if (k === "text") n.textContent = attrs[k]; else n.setAttribute(k, attrs[k]);
    }
    (kids || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  }

  // Line diff by longest common subsequence. Returns [[op, text]], op is " ", "-" or "+".
  function diff(a, b) {
    var n = a.length, m = b.length, w = m + 1, L = new Uint32Array((n + 1) * w);
    for (var i = n - 1; i >= 0; i--)
      for (var j = m - 1; j >= 0; j--)
        L[i * w + j] = a[i] === b[j] ? L[(i + 1) * w + j + 1] + 1 : Math.max(L[(i + 1) * w + j], L[i * w + j + 1]);
    var out = [], x = 0, y = 0;
    while (x < n && y < m) {
      if (a[x] === b[y]) { out.push([" ", a[x]]); x++; y++; }
      else if (L[(x + 1) * w + y] >= L[x * w + y + 1]) out.push(["-", a[x++]]);
      else out.push(["+", b[y++]]);
    }
    while (x < n) out.push(["-", a[x++]]);
    while (y < m) out.push(["+", b[y++]]);
    return out;
  }

  // Keep changed lines and a few lines of context around them.
  function hunks(ops, ctx) {
    var keep = ops.map(function () { return false; });
    ops.forEach(function (o, i) {
      if (o[0] !== " ") for (var k = Math.max(0, i - ctx); k <= Math.min(ops.length - 1, i + ctx); k++) keep[k] = true;
    });
    var out = [], gap = false;
    ops.forEach(function (o, i) {
      if (keep[i]) { out.push(o); gap = false; } else if (!gap) { out.push(["…", ""]); gap = true; }
    });
    return out;
  }

  function units(text, ignoreWraps) {
    if (!ignoreWraps) return text.split("\n");
    return text.split(/\n\s*\n/).map(function (p) { return p.replace(/\s+/g, " ").trim(); })
               .filter(function (p) { return p; });
  }

  function init(root) {
    var base = root.getAttribute("data-base");
    var files = {};
    function getFile(rel) {
      if (!files[rel]) files[rel] = fetch(base + rel).then(function (r) {
        if (!r.ok) throw new Error(rel + ": " + r.status);
        return r.text();
      }).then(function (t) { return t.split("\n"); });
      return files[rel];
    }
    fetch(base + "sections.json").then(function (r) { return r.json(); }).then(function (data) {
      var byId = {};
      data.snapshots.forEach(function (s) { byId[s.id] = s; });
      var agents = [];
      data.snapshots.forEach(function (s) { if (agents.indexOf(s.agent) < 0) agents.push(s.agent); });
      var agentSel = h("select", {"aria-label": "Agent"}), aSel = h("select", {"aria-label": "Older snapshot"}),
          bSel = h("select", {"aria-label": "Newer snapshot"});
      var wraps = h("input", {type: "checkbox", id: "pd-wraps"}), same = h("input", {type: "checkbox", id: "pd-same"});
      var out = h("div", {class: "pd-out"});
      agents.forEach(function (a) { agentSel.appendChild(h("option", {value: a, text: a})); });
      root.appendChild(h("div", {class: "pd-controls"}, [
        h("label", {}, [document.createTextNode("Agent "), agentSel]),
        h("label", {}, [document.createTextNode("From "), aSel]),
        h("label", {}, [document.createTextNode("To "), bSel]),
        h("label", {}, [wraps, document.createTextNode(" Ignore line wraps")]),
        h("label", {}, [same, document.createTextNode(" Show unchanged")])
      ]));
      root.appendChild(out);

      function fill() {
        var snaps = data.snapshots.filter(function (s) { return s.agent === agentSel.value; })
                                  .sort(function (x, y) { return x.date < y.date ? 1 : -1; });
        [aSel, bSel].forEach(function (sel) {
          sel.innerHTML = "";
          snaps.forEach(function (s) {
            sel.appendChild(h("option", {value: s.id, text: s.label + (s.harness ? " · " + s.harness : "")}));
          });
        });
        bSel.selectedIndex = 0;
        aSel.selectedIndex = Math.min(1, snaps.length - 1);
        run();
      }

      function sectionsOf(id) {
        var count = {}, list = [];
        data.sections.forEach(function (s) {
          if (s.snapshot !== id) return;
          count[s.key] = (count[s.key] || 0) + 1;
          list.push({key: s.key + (count[s.key] > 1 ? " #" + count[s.key] : ""), sec: s});
        });
        return list;
      }

      function textOf(snap, sec) {
        return Promise.all(sec.ranges.map(function (r) {
          return getFile(snap.files[r.file]).then(function (lines) { return lines.slice(r.lines[0] - 1, r.lines[1]).join("\n"); });
        })).then(function (parts) { return parts.join("\n").replace(/^\n+|\n+$/g, ""); });
      }

      function run() {
        var A = byId[aSel.value], B = byId[bSel.value];
        out.innerHTML = "";
        if (!A || !B) return;
        if (aSel.options.length < 2) { out.appendChild(h("p", {text: "Only one snapshot of this agent so far."})); return; }
        if (A.id === B.id) { out.appendChild(h("p", {text: "Pick two different snapshots."})); return; }
        var sa = sectionsOf(A.id), sb = sectionsOf(B.id), mapA = {}, mapB = {}, keys = [];
        sa.forEach(function (x) { mapA[x.key] = x.sec; keys.push(x.key); });
        sb.forEach(function (x) { mapB[x.key] = x.sec; if (!(x.key in mapA)) keys.push(x.key); });
        var rows = keys.map(function (k) {
          var a = mapA[k], b = mapB[k];
          var status = !a ? "added" : !b ? "removed" : a.hash === b.hash ? "unchanged" : "changed";
          return {key: k, a: a, b: b, status: status};
        });
        var counts = {changed: 0, added: 0, removed: 0, unchanged: 0};
        rows.forEach(function (r) { counts[r.status]++; });
        out.appendChild(h("p", {class: "pd-summary", text: counts.changed + " changed, " + counts.added + " only in the newer, " +
          counts.removed + " only in the older, " + counts.unchanged + " unchanged."}));
        rows.forEach(function (r) {
          if (r.status === "unchanged" && !same.checked) return;
          var title = h("summary", {}, [h("span", {class: "pd-badge pd-" + r.status, text: r.status}),
                                        document.createTextNode(" " + r.key + " (" + (r.a || r.b).group + ")")]);
          var body = h("pre", {class: "pd-diff"});
          var det = h("details", {class: "pd-row"}, [title, body]);
          det.addEventListener("toggle", function () {
            if (!det.open || body.dataset.done) return;
            body.dataset.done = "1";
            body.textContent = "Loading…";
            Promise.all([r.a ? textOf(A, r.a) : "", r.b ? textOf(B, r.b) : ""]).then(function (t) {
              body.textContent = "";
              var ops = diff(r.a ? units(t[0], wraps.checked) : [], r.b ? units(t[1], wraps.checked) : []);
              if (r.status === "changed") ops = hunks(ops, 3);
              if (r.status === "changed" && !ops.some(function (o) { return o[0] === "-" || o[0] === "+"; }))
                body.appendChild(h("span", {class: "pd-ctx", text: "Only line wraps or blank lines differ.\n"}));
              ops.forEach(function (o) {
                var cls = o[0] === "-" ? "pd-del" : o[0] === "+" ? "pd-add" : "pd-ctx";
                body.appendChild(h("span", {class: cls, text: (o[0] === "…" ? "⋯" : o[0] + " " + o[1]) + "\n"}));
              });
            }).catch(function (e) { body.textContent = "Couldn't load the files: " + e.message; });
          });
          out.appendChild(det);
        });
      }

      agentSel.addEventListener("change", fill);
      [aSel, bSel, wraps, same].forEach(function (el) { el.addEventListener("change", run); });
      fill();
    }).catch(function (e) {
      root.appendChild(h("p", {text: "Couldn't load sections.json: " + e.message}));
    });
  }

  function start() {
    var root = document.getElementById("prompt-diff");
    if (root && !root.dataset.ready) { root.dataset.ready = "1"; init(root); }
  }
  if (typeof document !== "undefined") {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
    else start();
  }
  if (typeof module !== "undefined") module.exports = {diff: diff, hunks: hunks, units: units};
})();
