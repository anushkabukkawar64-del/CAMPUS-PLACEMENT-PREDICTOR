/**
 * Reusable animated SVG charts driven by real backend evaluation data.
 */

const BAR_GRADIENTS = [
  'linear-gradient(90deg, var(--bar-1-start) 0%, var(--bar-1-end) 100%)',
  'linear-gradient(90deg, var(--bar-2-start) 0%, var(--bar-2-end) 100%)',
  'linear-gradient(90deg, var(--bar-3-start) 0%, var(--bar-3-end) 100%)',
  'linear-gradient(90deg, var(--bar-4-start) 0%, var(--bar-4-end) 100%)',
];

const ROC_STROKE_COLORS = [
  'var(--chart-placed-start)',
  'var(--accent-secondary)',
  'var(--accent-copper)',
  'var(--text-muted)',
];

export function renderPlacementDonut(placed = 0, notPlaced = 0) {
  const total = Math.max(placed + notPlaced, 1);
  const placedPct = ((placed / total) * 100).toFixed(1);
  const notPlacedPct = ((notPlaced / total) * 100).toFixed(1);

  const radius = 72;
  const circumference = 2 * Math.PI * radius;
  const placedArc = (placed / total) * circumference;
  const notPlacedArc = circumference - placedArc;
  const totalText = total.toLocaleString();
  const centerFontSize = totalText.length >= 6 ? 20 : 26;

  return `
    <div class="donut-wrap">
      <svg class="donut-svg" viewBox="0 0 180 180" role="img" aria-label="Placement distribution: ${placed.toLocaleString()} Placed, ${notPlaced.toLocaleString()} Not Placed">
        <defs>
          <linearGradient id="placedGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" style="stop-color: var(--chart-placed-start)" />
            <stop offset="100%" style="stop-color: var(--chart-placed-end)" />
          </linearGradient>
          <linearGradient id="notPlacedGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" style="stop-color: var(--chart-notplaced-start)" />
            <stop offset="100%" style="stop-color: var(--chart-notplaced-end)" />
          </linearGradient>
        </defs>
        <circle cx="90" cy="90" r="${radius}" fill="none" stroke="var(--chart-track)" stroke-width="20" />
        <circle
          class="donut-segment"
          cx="90"
          cy="90"
          r="${radius}"
          fill="none"
          stroke="url(#notPlacedGrad)"
          stroke-width="20"
          stroke-dasharray="${notPlacedArc} ${circumference}"
          stroke-dashoffset="${notPlacedArc}"
          data-target-offset="${-placedArc}"
          transform="rotate(-90 90 90)"
        />
        <circle
          class="donut-segment"
          cx="90"
          cy="90"
          r="${radius}"
          fill="none"
          stroke="url(#placedGrad)"
          stroke-width="20"
          stroke-dasharray="${placedArc} ${circumference}"
          stroke-dashoffset="${circumference}"
          data-target-offset="0"
          stroke-linecap="round"
          transform="rotate(-90 90 90)"
        />
        <text x="90" y="85" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="${centerFontSize}" font-weight="800" fill="var(--text-primary)">${totalText}</text>
        <text x="90" y="105" text-anchor="middle" font-family="Inter, sans-serif" font-size="11.5" font-weight="600" fill="var(--text-muted)">Students</text>
      </svg>

      <div class="legend-list">
        <div class="legend-item">
          <div class="legend-left">
            <span class="legend-swatch" style="background: linear-gradient(135deg, var(--chart-placed-start), var(--chart-placed-end));"></span>
            <div>
              <div style="font-weight: 600; font-size: 0.9rem;">Placed</div>
              <div style="font-size: 0.76rem; color: var(--text-muted);">${placedPct}% of records</div>
            </div>
          </div>
          <span class="legend-val" style="color: var(--accent-primary);">${placed.toLocaleString()}</span>
        </div>

        <div class="legend-item">
          <div class="legend-left">
            <span class="legend-swatch" style="background: linear-gradient(135deg, var(--chart-notplaced-start), var(--chart-notplaced-end));"></span>
            <div>
              <div style="font-weight: 600; font-size: 0.9rem;">Not Placed</div>
              <div style="font-size: 0.76rem; color: var(--text-muted);">${notPlacedPct}% of records</div>
            </div>
          </div>
          <span class="legend-val" style="color: var(--accent-copper-text);">${notPlaced.toLocaleString()}</span>
        </div>
      </div>
    </div>
  `;
}

export function renderHorizontalBarComparison(models, metricKey = 'accuracy') {
  const sorted = [...models].sort((a, b) => Number(b[metricKey] || 0) - Number(a[metricKey] || 0));

  return `
    <div class="hbar-list">
      ${sorted
        .map((model, idx) => {
          const val = Number(model[metricKey] || 0);
          const grad = BAR_GRADIENTS[idx % BAR_GRADIENTS.length];
          return `
          <div class="hbar-row">
            <div class="hbar-meta">
              <span class="hbar-name">
                ${model.name}
                ${model.selected ? '<span class="pill pill-primary">Selected</span>' : ''}
              </span>
              <span class="hbar-score">${val.toFixed(2)}%</span>
            </div>
            <div class="hbar-track">
              <div
                class="hbar-fill"
                data-target-width="${Math.max(0, Math.min(100, val))}"
                style="background: ${grad};"
              ></div>
            </div>
          </div>
        `;
        })
        .join('')}
    </div>
  `;
}

export function renderRocCurveSvg(models) {
  const padL = 42;
  const padR = 16;
  const padT = 16;
  const padB = 34;
  const w = 360;
  const h = 240;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const toX = (fpr) => (padL + fpr * plotW).toFixed(1);
  const toY = (tpr) => (padT + (1 - tpr) * plotH).toFixed(1);

  const gridLines = [0.25, 0.5, 0.75, 1.0]
    .map((v) => {
      const x = toX(v);
      const y = toY(v);
      return `
        <line x1="${padL}" y1="${y}" x2="${w - padR}" y2="${y}" stroke="var(--border-subtle)" stroke-width="1" />
        <line x1="${x}" y1="${padT}" x2="${x}" y2="${h - padB}" stroke="var(--border-subtle)" stroke-width="1" />
      `;
    })
    .join('');

  const paths = models
    .map((m, idx) => {
      const pts = Array.isArray(m.roc_curve) ? m.roc_curve : [];
      if (pts.length === 0) return '';
      const d = pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${toX(p.fpr)} ${toY(p.tpr)}`).join(' ');
      const stroke = ROC_STROKE_COLORS[idx % ROC_STROKE_COLORS.length];
      return `<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${m.selected ? 2.8 : 2}" stroke-linecap="round" />`;
    })
    .join('');

  return `
    <div>
      <svg viewBox="0 0 ${w} ${h}" style="width: 100%; height: auto; display: block;" role="img" aria-label="ROC curve comparison across all four models">
        ${gridLines}
        <rect x="${padL}" y="${padT}" width="${plotW}" height="${plotH}" fill="none" stroke="var(--border-strong)" stroke-width="1" />
        <line x1="${padL}" y1="${h - padB}" x2="${w - padR}" y2="${padT}" stroke="var(--text-muted)" stroke-dasharray="4 4" stroke-width="1.2" opacity="0.7" />
        ${paths}
        <text x="${padL + plotW / 2}" y="${h - 6}" text-anchor="middle" font-family="Inter, sans-serif" font-size="10.5" fill="var(--text-muted)">False Positive Rate</text>
        <text x="14" y="${padT + plotH / 2}" text-anchor="middle" font-family="Inter, sans-serif" font-size="10.5" fill="var(--text-muted)" transform="rotate(-90 14 ${padT + plotH / 2})">True Positive Rate</text>
      </svg>
      <div style="display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px;">
        ${models
          .map(
            (m, idx) => `
          <span style="display: inline-flex; align-items: center; gap: 6px; font-size: 0.78rem; color: var(--text-secondary);">
            <span style="width: 10px; height: 10px; border-radius: 3px; background: ${ROC_STROKE_COLORS[idx % ROC_STROKE_COLORS.length]};"></span>
            <strong>${m.short_name}:</strong> ${m.roc_auc.toFixed(2)}% AUC
          </span>
        `
          )
          .join('')}
      </div>
    </div>
  `;
}

export function animateHorizontalBars(root = document) {
  requestAnimationFrame(() => {
    root.querySelectorAll('.hbar-fill[data-target-width]').forEach((el) => {
      const target = el.getAttribute('data-target-width');
      el.style.width = `${target}%`;
    });
  });
}
