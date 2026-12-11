(function () {
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var num = function (v) { return parseInt(v, 10) || 0; };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };

  // Modèle construit à partir des cartes HTML (aucun JSON)
  var model = $$("[data-project]").map(function (el) {
    return { el: el, key: el.dataset.name, title: $("h3", el).textContent.trim(), status: el.dataset.status, label: $(".status", el).textContent.trim(),
      progress: num(el.dataset.progress), members: num(el.dataset.members), files: num(el.dataset.files), months: num(el.dataset.months),
      comments: num(el.dataset.comments), url: $("a.btn", el).getAttribute("href") };
  });

  var st = new Set(), pr = new Set(), sort = { key: "title", dir: 1 };

  function toggle(set, v) { set.has(v) ? set.delete(v) : set.add(v); update(); }

  function renderProjList() {
    var q = $("#f-q").value.trim().toLowerCase();
    var items = model.filter(function (m) { return m.key.indexOf(q) !== -1; });
    $("#f-proj").innerHTML = items.length ? items.map(function (m) {
      return '<li tabindex="0" data-val="' + esc(m.key) + '" class="' + (pr.has(m.key) ? "on" : "") + '"><span>' + esc(m.title) + "</span></li>";
    }).join("") : '<li class="none">Aucun résultat</li>';
  }

  function renderStatusChart(vis) {
    var defs = [["cours", "En cours"], ["ok", "Terminé"], ["attente", "En attente"]];
    $("#chart-status").innerHTML = defs.map(function (d) {
      var n = vis.filter(function (m) { return m.status === d[0]; }).length, p = vis.length ? n * 100 / vis.length : 0;
      return '<div class="st-row s-' + d[0] + '"><span>' + d[1] + '</span><div class="st-track"><div class="st-fill" style="width:' + p + '%"></div></div><b class="text-end">' + n + "</b></div>";
    }).join("");
  }

  function renderBars(vis) {
    var box = $("#chart-bars");
    if (!vis.length) { box.innerHTML = '<div class="empty">Aucune donnée</div>'; return; }
    box.innerHTML = '<div class="grid"></div><div class="cols">' + vis.map(function (m) {
      return '<div class="col-b s-' + m.status + '" title="' + esc(m.title) + '"><div class="val" style="bottom:calc(42px + 140px * ' + m.progress / 100 + ' + 4px)">' + m.progress + '</div>' +
          '<div class="bar" style="height:calc(140px * ' + m.progress / 100 + ')"></div><div class="lbl">' + esc(m.title) + "</div></div>";
    }).join("") + "</div>";
  }

  function renderTable(vis) {
    var k = sort.key, d = sort.dir;
    var rows = vis.slice().sort(function (a, b) {
      return (typeof a[k] === "number" ? a[k] - b[k] : String(a[k]).localeCompare(String(b[k]), "fr")) * d;
    });
    $("#rows").innerHTML = rows.map(function (m) {
      return '<tr><td class="fw-semibold">' + esc(m.title) + "</td>" +
          "<td>" + m.members + "</td><td>" + m.files + "</td>" +
          '<td class="text-end"><a href="' + esc(m.url) + '" class="btn btn-primary btn-sm"><i class="bi bi-box-arrow-up-right me-2"></i>Accéder</a></td></tr>';
    }).join("");
    $("#no-rows").classList.toggle("d-none", rows.length > 0);
    $$("th[data-sort]").forEach(function (th) {
      var on = th.dataset.sort === k;
      th.classList.toggle("sorted", on);
      $("i", th).className = "bi " + (on ? (d > 0 ? "bi-arrow-up" : "bi-arrow-down") : "bi-arrow-down-up");
    });
  }

  function update() {
    var vis = visible();
    model.forEach(function (m) { m.el.classList.toggle("d-none", vis.indexOf(m) === -1); });
    renderProjList();

    var done = vis.filter(function (m) { return m.status === "ok"; }).length;
    $("#k-total").textContent = vis.length;
    $("#k-done").textContent = done;
    $("#k-rate").textContent = (vis.length ? done * 100 / vis.length : 0).toLocaleString("fr-FR", { maximumFractionDigits: 1 }) + " %";
    $("#no-cards").classList.toggle("d-none", vis.length > 0);

    var n = pr.size, badge = $("#sel-count");
    badge.textContent = n; badge.classList.toggle("d-none", n === 0);

    renderStatusChart(vis); renderBars(vis); renderTable(vis);
  }

function reset() { pr.clear(); $("#f-q").value = ""; update(); }


  // Interactions
  function bindList(sel, set) {
    var ul = $(sel);
    ul.addEventListener("click", function (e) { var li = e.target.closest("li[data-val]"); if (li) toggle(set, li.dataset.val); });
    ul.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { var li = e.target.closest("li[data-val]"); if (li) { e.preventDefault(); toggle(set, li.dataset.val); } } });
  }
  bindList("#f-proj", pr);
  $("#f-q").addEventListener("input", renderProjList);
  $("#btn-reset").addEventListener("click", reset);
  $("#btn-sel").addEventListener("click", reset);
  $("#btn-filters").addEventListener("click", function () { $("#filters").classList.toggle("d-none"); });

  $$("[data-tab]").forEach(function (b) {
    b.addEventListener("click", function () {
      $$("[data-tab]").forEach(function (x) { x.classList.toggle("active", x === b); });
      $("#tab-overview").classList.toggle("d-none", b.dataset.tab !== "overview");
      $("#tab-list").classList.toggle("d-none", b.dataset.tab !== "list");
    });
  });

  $$("th[data-sort]").forEach(function (th) {
    th.addEventListener("click", function () {
      sort = { key: th.dataset.sort, dir: sort.key === th.dataset.sort ? -sort.dir : 1 };
      renderTable(visible());
    });
  });

  // Export CSV (séparateur « ; » pour Excel en français)
  $("#btn-export").addEventListener("click", function () {
    var head = ["Projet", "Membres", "Fichiers"];
    var lines = [head].concat(visible().map(function (m) { return [m.title, m.members, m.files]; }));
    var csv = lines.map(function (r) { return r.map(function (c) { return '"' + String(c).replace(/"/g, '""') + '"'; }).join(";"); }).join("\r\n");
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" }));
    a.download = "projets.csv"; a.click(); URL.revokeObjectURL(a.href);
  });

  // Notifications : compteur de non lues, « tout marquer comme lu », clic sur un élément
  function refreshBell() {
    var nN = $$("#pane-notif .unread").length, nM = $$("#pane-msg .unread").length;
    [["#c-notif", nN], ["#c-msg", nM]].forEach(function (x) { var el = $(x[0]); el.textContent = x[1] || ""; el.classList.toggle("z", !x[1]); });
    $("#bell-dot").classList.toggle("d-none", nN + nM === 0);
    $("#bell").setAttribute("aria-label", "Notifications" + (nN + nM ? " (" + (nN + nM) + " non lues)" : ""));
  }
  $("#mark-read").addEventListener("click", function () {
    $$(".pm-item.unread").forEach(function (i) { i.classList.remove("unread"); });
    refreshBell();
  });
  $$(".pm-item").forEach(function (item) {
    item.addEventListener("click", function (e) {
      if (item.getAttribute("href") === "#") e.preventDefault();   // supprimer cette ligne une fois de vrais liens en place
      item.classList.remove("unread");
      refreshBell();
    });
  });
  refreshBell();

  update();
})();