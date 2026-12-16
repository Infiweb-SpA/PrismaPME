(function () {
  function closeAll(exceptTooltip) {
    document.querySelectorAll('.info-tooltip').forEach(function (tip) {
      if (tip !== exceptTooltip) {
        tip.classList.add('hidden');
      }
    });
    document.querySelectorAll('.info-btn').forEach(function (btn) {
      var tip = btn.parentElement.querySelector('.info-tooltip');
      if (tip !== exceptTooltip) {
        btn.setAttribute('aria-expanded', 'false');
      }
    });
  }

  document.addEventListener('click', function (event) {
    var btn = event.target.closest('.info-btn');
    if (btn) {
      event.preventDefault();
      var tooltip = btn.parentElement.querySelector('.info-tooltip');
      if (!tooltip) {
        return;
      }
      var willOpen = tooltip.classList.contains('hidden');
      closeAll(willOpen ? tooltip : null);
      tooltip.classList.toggle('hidden', !willOpen);
      btn.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
      return;
    }
    if (!event.target.closest('.info-wrap')) {
      closeAll(null);
    }
  });

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') {
      closeAll(null);
    }
  });
})();
