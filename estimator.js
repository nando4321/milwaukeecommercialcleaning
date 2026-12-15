(() => {
  'use strict';
  const field = id => document.getElementById('budget-' + id);
  const area = field('area');
  const frequency = field('frequency');
  const facility = field('type');
  const usd = new Intl.NumberFormat('en-US', {style: 'currency', currency: 'USD', maximumFractionDigits: 0});
  // Cents per cleanable square foot for one full visit, as listed in the guide.
  const rates = {Office: [8, 20], 'Medical / Dental': [14, 28]};

  function squareFeet() {
    const raw = area.value.trim();
    if (!/^(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(raw)) return 0;
    const value = Number(raw.replace(/,/g, ''));
    return value >= 1 && value <= 1000000 ? value : 0;
  }

  function render() {
    const sqft = squareFeet();
    const cents = rates[facility.value];
    area.setAttribute('aria-invalid', String(!sqft));
    field('numbers').hidden = !sqft || !cents;
    field('use').textContent = sqft ? 'Use details in quote form' : 'Request a custom quote';
    if (!sqft || !cents) {
      field('note').textContent = !sqft
        ? 'Enter a whole number from 1 to 1,000,000 square feet. For larger sites, request a custom quote.'
        : 'Industrial cleaning needs a walkthrough. Floor equipment, shift access and the mix of offices and warehouse space affect the price.';
      return;
    }
    const visits = frequency.value === 'One-time' ? 0 : Number(frequency.value);
    const range = factor => cents.map(rate => usd.format(sqft * rate * factor / 100)).join('–');
    field('visit').textContent = range(1);
    field('recurring').hidden = !visits;
    field('month').textContent = visits ? range(visits * 52 / 12) : '';
    const unit = cents.map(rate => '$' + (rate / 100).toFixed(2)).join('–');
    field('note').textContent = `Budget estimate, not a quote. ${unit} per sq ft for a full visit.` +
      (visits ? ` Monthly average: ${visits} × 52 weeks ÷ 12 months. Flat contracts can cost less.` : '');
  }

  field('use').addEventListener('click', () => {
    const sqft = squareFeet();
    const form = document.querySelector('#quote .quote-form');
    if (!form || !sqft) return;
    form.elements['Square Feet'].value = String(sqft);
    form.elements['Days Per Week'].value = frequency.value;
    form.elements['Building Type'].value = facility.value;
  });
  area.addEventListener('input', render);
  frequency.addEventListener('change', render);
  facility.addEventListener('change', render);
  window.addEventListener('pageshow', render);
  render();
})();
