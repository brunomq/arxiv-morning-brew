/* arxiv-morning-brew — progressive enhancements (vanilla JS, no deps) */
(function () {
  "use strict";

  /* --- Fetch Now loading state ---------------------------------- */
  var fetchForm = document.getElementById("fetch-form");
  var fetchBtn = document.getElementById("fetch-btn");
  var fetchStatus = document.getElementById("fetch-status");
  var busy = fetchBtn && fetchBtn.disabled;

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

  /* If the server told us a digest is already running (pre-rendered
     disabled button), surface the live banner too. */
  if (busy && fetchStatus) {
    fetchStatus.hidden = false;
    fetchStatus.querySelector("span:last-child").textContent =
      "A digest is already running. Please wait — this page will refresh when it finishes.";
  }

  /* --- Summary display polish (display-only, HTML-escaped) ------- */
  /* The LLM emits lightweight markdown-ish markers (e.g. **bold**,
     * bullets). We render them without any library: escape first,
     then map markers to <strong>/• so pre-line layout is preserved. */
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
      safe = safe.replace(/^(\s*)\*\s+/gm, "$1• ");
      el.innerHTML = safe;
    });
  }

  beautifySummaries();

/* --- Interests page helpers ----------------------------------- */
  var interestsForm = document.getElementById("interests-form");
  if (interestsForm) {
    var boxes = interestsForm.querySelectorAll('input[name="categories"]');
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
