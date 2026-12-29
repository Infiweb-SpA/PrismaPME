(function () {
  var PREFIX = "prisma-pme-draft:";
  var SUBMITTED_KEY = "prisma-pme-submitted-draft";

  function storageGet(key) {
    try { return window.localStorage.getItem(PREFIX + key); } catch (e) { return null; }
  }
  function storageSet(key, value) {
    try { window.localStorage.setItem(PREFIX + key, value); } catch (e) {}
  }
  function storageRemove(key) {
    try { window.localStorage.removeItem(PREFIX + key); } catch (e) {}
  }

  function collect(form) {
    var values = {};
    var hasContent = false;
    Array.prototype.forEach.call(form.elements, function (el) {
      if (!el.name || el.name === "csrf_token") return;
      var type = (el.type || "").toLowerCase();
      if (type === "hidden" || type === "submit" || type === "button" || type === "reset" || type === "file") return;
      if (type === "checkbox" || type === "radio") {
        if (!values[el.name]) values[el.name] = [];
        if (el.checked) { values[el.name].push(el.value); hasContent = true; }
      } else {
        values[el.name] = el.value;
        if (el.value !== "") hasContent = true;
      }
    });
    return { values: values, hasContent: hasContent };
  }

  function save(form) {
    var key = form.getAttribute("data-draft-key");
    if (!key) return;
    var data = collect(form);
    if (!data.hasContent) { storageRemove(key); return; }
    storageSet(key, JSON.stringify(data.values));
  }

  function restore(form) {
    var key = form.getAttribute("data-draft-key");
    if (!key) return;
    var raw = storageGet(key);
    if (!raw) return;
    var values;
    try { values = JSON.parse(raw); } catch (e) { return; }
    var hasContent = false;
    Array.prototype.forEach.call(form.elements, function (el) {
      if (!el.name || !(el.name in values)) return;
      var type = (el.type || "").toLowerCase();
      if (type === "hidden" || type === "submit" || type === "button") return;
      if (type === "checkbox" || type === "radio") {
        var checkedValues = Array.isArray(values[el.name]) ? values[el.name] : [values[el.name]];
        el.checked = checkedValues.indexOf(el.value) !== -1;
        if (el.checked) hasContent = true;
      } else {
        el.value = values[el.name];
        if (el.value !== "") hasContent = true;
      }
    });
    if (hasContent) {
      var details = form.closest ? form.closest("details") : null;
      if (details) details.open = true;
    }
    // Include the saved values in subsequent saves even before user edits.
    save(form);
  }

  function init() {
    var forms = Array.prototype.slice.call(document.querySelectorAll("form[data-draft-key]"));
    if (!forms.length) return;

    var params = new URLSearchParams(window.location.search);
    var submitted = null;
    try { submitted = window.sessionStorage.getItem(SUBMITTED_KEY); } catch (e) {}
    if (submitted) {
      try { window.sessionStorage.removeItem(SUBMITTED_KEY); } catch (e) {}
      // Only clear the submitted form's draft when the server confirmed the save
      // (redirect with ?guardado=1). On a validation-error page the draft is kept.
      if (params.get("guardado") === "1") storageRemove(submitted);
    }

    forms.forEach(function (form) {
      restore(form);
      form.addEventListener("input", function () { save(form); });
      form.addEventListener("change", function () { save(form); });
      form.addEventListener("submit", function () {
        try { window.sessionStorage.setItem(SUBMITTED_KEY, form.getAttribute("data-draft-key")); } catch (e) {}
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
