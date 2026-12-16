// Small calculators on the service pages. Each one is a [data-calc] block with
// [data-in] inputs and [data-out] outputs; numbers follow the page language.
(function () {
  var fi = document.documentElement.lang === 'fi';
  var money = new Intl.NumberFormat(fi ? 'fi-FI' : 'en-IE', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 });
  var number = new Intl.NumberFormat(fi ? 'fi-FI' : 'en-IE', { maximumFractionDigits: 1 });

  var formulas = {
    // Missed calls a week × share that would have booked × average spend, per month.
    missed: function (v) {
      return { lost: money.format((v.calls * v.share / 100) * v.spend * 52 / 12) };
    },
    // Platform commission per month, against our own ordering at €149 a month and €2,490 setup.
    commission: function (v) {
      var paid = v.orders * v.order * v.rate / 100;
      var saved = paid - 149;
      return {
        paid: money.format(paid),
        saved: money.format(Math.max(saved, 0)),
        payback: saved > 0 ? number.format(Math.ceil((2490 / saved) * 10) / 10) : '–'
      };
    }
  };

  document.querySelectorAll('[data-calc]').forEach(function (box) {
    var formula = formulas[box.getAttribute('data-calc')];
    if (!formula) return;
    function update() {
      var values = {};
      box.querySelectorAll('[data-in]').forEach(function (input) {
        var n = parseFloat(input.value);
        values[input.getAttribute('data-in')] = isFinite(n) && n > 0 ? n : 0;
      });
      var out = formula(values);
      Object.keys(out).forEach(function (key) {
        var el = box.querySelector('[data-out="' + key + '"]');
        if (el) el.textContent = out[key];
      });
    }
    box.addEventListener('input', update);
    update();
  });
})();
