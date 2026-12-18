/**
 * Motion & micro-interaction helpers: staggered entrances, count-up numbers, and chart reveals.
 */

export function applyStaggerAnimations(root) {
  const prefersReduced =
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced) return;

  const targets = root.querySelectorAll(
    '.hero-panel, .grid-4 > .card, .grid-3 > .card, .grid-2 > .card, .steps-grid > .step-card, .workflow-node, section.page-enter > .card'
  );
  targets.forEach((el, index) => {
    el.style.setProperty('--stagger-index', String(Math.min(index, 10)));
    el.classList.add('stagger-item');
  });
}

export function animateCountUps(root) {
  const prefersReduced =
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced) return;

  root.querySelectorAll('.kpi-value, .count-up').forEach((el) => {
    const raw = el.textContent.trim();
    const match = raw.match(/^([\d,]+(?:\.\d+)?)(%?)$/);
    if (!match) return;

    const hasCommas = match[1].includes(',');
    const numericStr = match[1].replace(/,/g, '');
    const target = parseFloat(numericStr);
    if (Number.isNaN(target)) return;

    const suffix = match[2] || '';
    const decimals = numericStr.includes('.') ? numericStr.split('.')[1].length : 0;
    const duration = 680;
    const start = performance.now();

    function tick(now) {
      const elapsed = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - elapsed, 3);
      const val = target * eased;
      if (hasCommas && decimals === 0) {
        el.textContent = `${Math.round(val).toLocaleString()}${suffix}`;
      } else {
        el.textContent = `${val.toFixed(decimals)}${suffix}`;
      }
      if (elapsed < 1) {
        requestAnimationFrame(tick);
      } else {
        el.textContent = raw;
      }
    }

    requestAnimationFrame(tick);
  });
}

export function animateChartElements(root) {
  requestAnimationFrame(() => {
    root.querySelectorAll('.donut-segment[data-target-offset]').forEach((seg) => {
      seg.style.strokeDashoffset = seg.getAttribute('data-target-offset');
    });

    root.querySelectorAll('[data-target-width]').forEach((bar) => {
      bar.style.width = `${bar.getAttribute('data-target-width')}%`;
    });
  });
}
