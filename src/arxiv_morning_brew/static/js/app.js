/* arXiv Morning Brew — progressive enhancements (vanilla JS, no dependencies) */
(function () {
  "use strict";

  /* --- theme toggle ---------------------------------------------- */
  var root = document.documentElement;
  var themeBtn = document.getElementById("theme-toggle");

  function effectiveTheme() {
    if (root.dataset.theme === "dark" || root.dataset.theme === "light") {
      return root.dataset.theme;
    }
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }

  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = effectiveTheme() === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try {
        localStorage.setItem("amb-theme", next);
      } catch (e) {
        /* storage unavailable: theme applies to this page view only */
      }
    });
  }

  /* --- fetch now loading state ----------------------------------- */
  var fetchForm = document.getElementById("fetch-form");
  var fetchBtn = document.getElementById("fetch-btn");
  var fetchStatus = document.getElementById("fetch-status");

  function showFetching() {
    if (fetchBtn) {
      fetchBtn.disabled = true;
      fetchBtn.innerHTML =
        '<span class="spinner" aria-hidden="true"></span> Fetching papers…';
    }
    if (fetchStatus) {
      fetchStatus.hidden = false;
    }
  }

  if (fetchForm) {
    fetchForm.addEventListener("submit", showFetching);
  }

  /* --- relative timestamps --------------------------------------- */
  function formatRelative(date) {
    var diffMs = Date.now() - date.getTime();
    var minutes = Math.round(diffMs / 60000);
    if (minutes < 1) return "just now";
    if (minutes < 60) return minutes + "m ago";
    var hours = Math.round(minutes / 60);
    if (hours < 24) return hours + "h ago";
    var days = Math.round(hours / 24);
    if (days < 7) return days + "d ago";
    return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
  }

  document.querySelectorAll(".relative-time").forEach(function (el) {
    var raw = el.getAttribute("datetime");
    if (!raw) return;
    var date = new Date(raw);
    if (isNaN(date.getTime())) return;
    if (!el.title) el.title = el.textContent.trim();
    el.textContent = formatRelative(date);
  });

  /* --- summary display polish (escaped first) -------------------- */
  /* Summaries are plain text with light markdown-ish markers
     (**bold**, "- " bullets). Escape everything, then map markers. */
  function escapeHtml(text) {
    return text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function beautifySummaries() {
    document.querySelectorAll(".summary:not(.summary-empty)").forEach(function (el) {
      var safe = escapeHtml(el.textContent);
      safe = safe.replace(/\*\*\*([^*]+)\*\*\*/g, "<strong>$1</strong>");
      safe = safe.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
      safe = safe.replace(/^(\s*)-\s+/gm, "$1• ");
      safe = safe.replace(
        /^(\s*)•\s+(Problem|Method|Results|Why it matters|Approach|Findings):/gm,
        "$1• <strong>$2:</strong>"
      );
      el.innerHTML = safe;
    });
  }

  beautifySummaries();

  /* --- category chips + text search (no page reload) ------------- */
  var filterButtons = document.querySelectorAll(".filter-chip");
  var paperCards = document.querySelectorAll(".paper");
  var searchInput = document.getElementById("paper-search");
  var noResults = document.getElementById("no-results");
  var activeFilter = "all";

  function cardMatches(card, query) {
    if (query && (card.getAttribute("data-search") || "").indexOf(query) === -1) {
      return false;
    }
    if (activeFilter === "all") return true;
    var cats = (card.getAttribute("data-categories") || "").split(/\s+/);
    return cats.indexOf(activeFilter) !== -1;
  }

  function applyFilters() {
    var query = ((searchInput && searchInput.value) || "").trim().toLowerCase();
    var visible = 0;
    paperCards.forEach(function (card) {
      var show = cardMatches(card, query);
      card.hidden = !show;
      if (show) visible += 1;
    });
    if (noResults) noResults.hidden = visible > 0;
  }

  filterButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      activeFilter = btn.getAttribute("data-filter") || "all";
      filterButtons.forEach(function (b) {
        var isActive = b === btn;
        b.classList.toggle("active", isActive);
        b.setAttribute("aria-pressed", isActive ? "true" : "false");
      });
      applyFilters();
    });
  });

  if (searchInput) searchInput.addEventListener("input", applyFilters);

  /* --- interests page helpers ----------------------------------- */
  var interestsForm = document.getElementById("interests-form");
  if (interestsForm) {
    var boxes = interestsForm.querySelectorAll('input[name="categories"]:not(:disabled)');
    var selectAllBtn = document.getElementById("select-all");
    var clearBtn = document.getElementById("clear-all");

    function setAll(checked) {
      boxes.forEach(function (box) {
        box.checked = checked;
      });
    }

    if (selectAllBtn) {
      selectAllBtn.addEventListener("click", function () {
        setAll(true);
      });
    }
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        setAll(false);
      });
    }
  }
})();
