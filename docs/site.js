// Picks the right installer for the visitor's system and fills in the version and file sizes
// from the latest GitHub release. Without JavaScript the page still works: every button
// already points at releases/latest/download/<file>.
(function () {
  "use strict";

  var config = JSON.parse(document.getElementById("app-config").textContent);
  var primary = document.getElementById("primary");
  var meta = document.getElementById("meta");
  var osNote = document.getElementById("os-note");
  var base = "https://github.com/" + config.owner + "/" + config.repo + "/releases";

  function detectOs() {
    var ua = navigator.userAgent;
    if (/Android/i.test(ua)) return "android";
    if (/iPhone|iPad|iPod/i.test(ua)) return "ios";
    if (/Mac/i.test(ua)) return navigator.maxTouchPoints > 1 ? "ios" : "mac";
    if (/Win/i.test(ua)) return "windows";
    if (/Linux|CrOS/i.test(ua)) return "linux";
    return null;
  }

  var names = { mac: "a Mac", windows: "Windows", linux: "Linux", android: "Android", ios: "an iPhone or iPad" };
  var os = detectOs();
  var match = config.downloads.filter(function (d) { return d.os === os; })[0];

  if (match) {
    primary.href = base + "/latest/download/" + match.file;
    primary.querySelector("span").textContent = "Download for " + match.short;
  } else if (os) {
    var supported = config.downloads.map(function (d) { return d.short; });
    supported = supported.filter(function (s, i) { return supported.indexOf(s) === i; });
    osNote.textContent =
      config.name + " runs on " + supported.join(" and ") + ", so it will not install on " + names[os] + ".";
  }

  function formatSize(bytes) {
    var mb = bytes / 1e6;
    return mb >= 1000 ? (mb / 1000).toFixed(1) + " GB" : Math.max(1, Math.round(mb)) + " MB";
  }

  function formatDate(iso) {
    try {
      return new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
    } catch (e) {
      return "";
    }
  }

  function markUnreleased() {
    meta.textContent = "No installer has been published yet.";
    document.querySelectorAll("a[data-file], #primary").forEach(function (a) {
      a.href = base;
      a.setAttribute("aria-disabled", "true");
    });
  }

  if (!window.fetch) return;
  fetch("https://api.github.com/repos/" + config.owner + "/" + config.repo + "/releases/latest", {
    headers: { Accept: "application/vnd.github+json" },
  })
    .then(function (res) {
      if (res.status === 404) {
        markUnreleased();
        return null;
      }
      return res.ok ? res.json() : null;
    })
    .then(function (release) {
      if (!release) return;
      var version = String(release.tag_name || "").replace(/^v/, "");
      var parts = [];
      if (version) parts.push("Version " + version);
      if (release.published_at) parts.push(formatDate(release.published_at));
      parts.push("Free");
      meta.innerHTML = '<span class="live" aria-hidden="true"></span>';
      meta.appendChild(document.createTextNode(parts.join(" · ")));

      var assets = {};
      (release.assets || []).forEach(function (a) { assets[a.name] = a; });
      document.querySelectorAll("[data-size]").forEach(function (el) {
        var asset = assets[el.getAttribute("data-size")];
        el.textContent = asset ? formatSize(asset.size) : "Not in the latest release";
      });
      document.querySelectorAll("a[data-file]").forEach(function (a) {
        if (!assets[a.getAttribute("data-file")]) {
          a.href = base;
          a.setAttribute("aria-disabled", "true");
        }
      });
    })
    .catch(function () {
      // Offline or rate limited: the static links still work.
    });
})();
