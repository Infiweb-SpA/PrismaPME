(function () {
  // Formatea numeros enteros con separador de miles "." (1000 -> 1.000).
  // El servidor acepta el texto ya formateado y lo vuelve a convertir a entero.
  function formatThousands(raw) {
    var digits = String(raw || "").replace(/\D+/g, "");
    if (digits === "") return "";
    var negative = false;
    if (String(raw || "").trim().charAt(0) === "-") negative = true;
    digits = digits.replace(/^0+(?=\d)/, "");
    var grouped = digits.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return (negative ? "-" : "") + grouped;
  }

  function apply(el) {
    var formatted = formatThousands(el.value);
    if (el.value !== formatted) el.value = formatted;
  }

  function init() {
    var inputs = Array.prototype.slice.call(document.querySelectorAll("input[data-thousands]"));
    inputs.forEach(function (el) {
      apply(el);
      el.addEventListener("input", function () {
        // Conserva la posicion del cursor contando los digitos a su izquierda.
        var pos = el.selectionStart || el.value.length;
        var digitsBefore = el.value.slice(0, pos).replace(/\D+/g, "").length;
        apply(el);
        var count = 0;
        var newPos = el.value.length;
        for (var i = 0; i < el.value.length; i++) {
          if (/\d/.test(el.value.charAt(i))) count++;
          if (count >= digitsBefore) { newPos = i + 1; break; }
        }
        try { el.setSelectionRange(newPos, newPos); } catch (e) {}
      });
      el.addEventListener("blur", function () { apply(el); });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
