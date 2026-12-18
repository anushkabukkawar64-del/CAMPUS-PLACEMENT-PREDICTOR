import { renderPlacementDonut } from '../components/charts.js';
import { icon } from '../components/icons.js';
import { animateChartElements } from '../components/motion.js';
import { PREDICTION_SCHEMA } from '../data/projectData.js';

export function renderAnalyticsPage({ projectResults }) {
  const dataset = projectResults?.dataset;

  function renderPlotCards(plots) {
    return plots
      .map(
        (plot) => `
        <article class="card card-lift">
          <div class="card-header">
            <div>
              <h3 class="card-title">${plot.title}</h3>
              <p class="card-desc">${plot.description}</p>
            </div>
            <span class="pill ${plot.available ? 'pill-primary' : 'pill-copper'}">
              ${plot.available ? 'EDA Asset' : 'Awaiting Plot'}
            </span>
          </div>

          ${
            plot.available
              ? `
                <div class="eda-frame">
                  <img class="eda-image" src="${plot.image_url}" alt="${plot.title}" loading="lazy" />
                </div>
              `
              : `
                <div class="eda-empty">
                  <div style="color: var(--accent-copper-text);">${icon('image', 28)}</div>
                  <div class="eda-empty-title">Plot Not Generated Yet</div>
                  <p class="eda-empty-desc">
                    Run <code>python3 backend/train_model.py</code> to generate <code>${plot.expected_filename}</code> directly from the dataset.
                  </p>
                </div>
              `
          }
        </article>
      `
      )
      .join('');
  }

  if (!dataset) {
    return {
      html: `
        <section class="page-enter">
          <div class="page-header">
            <div>
              <span class="page-eyebrow">${icon('database', 14)} Exploratory Data Analysis</span>
              <h1 class="page-title">Dataset &amp; Analytics</h1>
            </div>
          </div>
          <article class="card">
            <h2 class="card-title">Dataset Summary Unavailable</h2>
            <p class="card-desc" style="margin-top: 8px;">
              Start the Python server and run <code>python3 backend/train_model.py</code> to populate verified statistics from <code>dataset/student_placement_prediction_dataset_2026.csv</code>.
            </p>
          </article>
        </section>
      `,
    };
  }

  const schemaMaxByKey = Object.fromEntries(PREDICTION_SCHEMA.inputs.map((f) => [f.key, f.max]));
  const internRates = dataset.internship_placement_rates || {};
  const projRates = dataset.project_placement_rates || {};

  const html = `
    <section class="page-enter">
      <div class="page-header">
        <div>
          <span class="page-eyebrow">${icon('database', 14)} Dataset Audit &amp; EDA</span>
          <h1 class="page-title">Dataset &amp; Analytics</h1>
          <p class="page-subtitle">
            Verified profile, data cleaning audit, preprocessing pipeline, and exploratory plots from ${dataset.source_name}.
          </p>
        </div>
        <span class="pill pill-brandy">${dataset.source_name}</span>
      </div>

      <!-- Dataset Overview Cards -->
      <div class="grid-4" style="margin-bottom: 24px;">
        <article class="card card-lift kpi-card">
          <div class="kpi-accent-bar kpi-accent-kombu"></div>
          <div class="kpi-value">${dataset.cleaned_records.toLocaleString()}</div>
          <div class="kpi-label">Total Records</div>
          <div class="kpi-meta">Missing values: ${dataset.missing_values_total} · Duplicates: ${dataset.duplicate_rows}</div>
        </article>

        <article class="card card-lift kpi-card">
          <div class="kpi-accent-bar kpi-accent-brandy"></div>
          <div class="kpi-value">${dataset.total_columns}</div>
          <div class="kpi-label">Total Columns</div>
          <div class="kpi-meta">${dataset.selected_features.length} selected features + target</div>
        </article>

        <article class="card card-lift kpi-card">
          <div class="kpi-accent-bar kpi-accent-dingley"></div>
          <div class="kpi-value">${dataset.placed_count.toLocaleString()}</div>
          <div class="kpi-label">Placed (${dataset.placed_pct.toFixed(2)}%)</div>
          <div class="kpi-meta">Target: ${dataset.target_variable} = Placed</div>
        </article>

        <article class="card card-lift kpi-card">
          <div class="kpi-accent-bar kpi-accent-copper"></div>
          <div class="kpi-value">${dataset.not_placed_count.toLocaleString()}</div>
          <div class="kpi-label">Not Placed (${dataset.not_placed_pct.toFixed(2)}%)</div>
          <div class="kpi-meta">Target: ${dataset.target_variable} = Not Placed</div>
        </article>
      </div>

      <!-- Placement Distribution & Cohort Score Comparison -->
      <div class="grid-2" style="margin-bottom: 24px;">
        <article class="card card-lift">
          <div class="card-header">
            <div>
              <h2 class="card-title">Placement Distribution</h2>
              <p class="card-desc">Actual class balance across all ${dataset.cleaned_records.toLocaleString()} student records.</p>
            </div>
            <span class="pill pill-primary">Verified</span>
          </div>
          ${renderPlacementDonut(dataset.placed_count, dataset.not_placed_count)}
        </article>

        <article class="card card-lift">
          <div class="card-header" style="margin-bottom: 14px;">
            <div>
              <h2 class="card-title">Cohort Score Comparison</h2>
              <p class="card-desc">Observed means for Placed vs Not Placed across the 5 selected features.</p>
            </div>
            <span class="pill pill-brandy">${dataset.cleaned_records.toLocaleString()} Rows</span>
          </div>

          <div style="display: flex; flex-direction: column; gap: 12px;">
            ${(dataset.cohort_averages || [])
              .map((item) => {
                const scaleMax = schemaMaxByKey[item.key] || 100;
                const placedPct = Math.min(100, (item.placed_mean / scaleMax) * 100);
                const notPlacedPct = Math.min(100, (item.not_placed_mean / scaleMax) * 100);
                return `
                <div class="cohort-row">
                  <div style="font-size: 0.8rem; font-weight: 600; color: var(--text-primary);">${item.label}</div>
                  <div class="cohort-bars">
                    <div class="cohort-bar-line">
                      <span style="color: var(--accent-primary); font-weight: 600;">Placed</span>
                      <div class="cohort-track">
                        <div class="cohort-fill-placed" data-target-width="${placedPct.toFixed(1)}"></div>
                      </div>
                      <span style="text-align: right; font-weight: 700; font-variant-numeric: tabular-nums;">${item.placed_mean.toFixed(2)}</span>
                    </div>
                    <div class="cohort-bar-line">
                      <span style="color: var(--accent-copper-text); font-weight: 600;">Not Placed</span>
                      <div class="cohort-track">
                        <div class="cohort-fill-other" data-target-width="${notPlacedPct.toFixed(1)}"></div>
                      </div>
                      <span style="text-align: right; font-weight: 600; color: var(--text-muted); font-variant-numeric: tabular-nums;">${item.not_placed_mean.toFixed(2)}</span>
                    </div>
                  </div>
                </div>
              `;
              })
              .join('')}
          </div>

          <div class="rate-pill-grid">
            <div class="rate-mini-card">
              <div style="font-size: 0.72rem; color: var(--text-muted); font-weight: 600;">0 Internships Placed Rate</div>
              <strong style="font-family: var(--font-display); font-size: 1rem; color: var(--accent-copper-text);">${internRates['0'] ?? '—'}%</strong>
            </div>
            <div class="rate-mini-card">
              <div style="font-size: 0.72rem; color: var(--text-muted); font-weight: 600;">4+ Internships Placed Rate</div>
              <strong style="font-family: var(--font-display); font-size: 1rem; color: var(--accent-primary);">${internRates['4'] ?? '—'}%</strong>
            </div>
            <div class="rate-mini-card">
              <div style="font-size: 0.72rem; color: var(--text-muted); font-weight: 600;">0 Projects Placed Rate</div>
              <strong style="font-family: var(--font-display); font-size: 1rem; color: var(--accent-copper-text);">${projRates['0'] ?? '—'}%</strong>
            </div>
            <div class="rate-mini-card">
              <div style="font-size: 0.72rem; color: var(--text-muted); font-weight: 600;">5+ Projects Placed Rate</div>
              <strong style="font-family: var(--font-display); font-size: 1rem; color: var(--accent-primary);">${projRates['5'] ?? '—'}%</strong>
            </div>
          </div>
        </article>
      </div>

      <!-- Data Cleaning, Audit & Preprocessing Details -->
      <div class="grid-2" style="margin-bottom: 24px;">
        <article class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Schema, Cleaning &amp; Audit</h2>
              <p class="card-desc">Actual inspection results from ${dataset.source_name}.</p>
            </div>
            <span class="pill pill-primary">0 Missing · 0 Dupes</span>
          </div>

          <p style="font-size: 0.86rem; color: var(--text-secondary); margin-bottom: 14px;">
            ${dataset.cleaning_summary}
          </p>

          <div style="display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px;">
            <div style="font-size: 0.78rem; font-weight: 700; color: var(--text-primary);">Selected Model Input Features (5)</div>
            <div style="display: flex; flex-wrap: wrap; gap: 7px;">
              ${dataset.selected_features.map((f) => `<span class="pill pill-primary"><code>${f}</code></span>`).join('')}
            </div>
          </div>

          <div style="display: flex; flex-direction: column; gap: 8px;">
            <div style="font-size: 0.78rem; font-weight: 700; color: var(--text-primary);">Excluded Columns</div>
            ${dataset.excluded_columns
              .map(
                (col) => `
              <div style="font-size: 0.8rem; color: var(--text-secondary); padding: 9px 12px; border-radius: var(--radius-sm); background: var(--surface-elevated); border: 1px solid var(--border-subtle);">
                <code>${col.name}</code> — ${col.reason}
              </div>
            `
              )
              .join('')}
          </div>
        </article>

        <article class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Data Preprocessing Pipeline</h2>
              <p class="card-desc">Leakage-free preparation applied consistently across all four models.</p>
            </div>
            <span class="pill pill-copper">Scikit-learn</span>
          </div>

          <ul style="margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 10px; font-size: 0.86rem; color: var(--text-secondary);">
            ${dataset.preprocessing_steps.map((step) => `<li>${step}</li>`).join('')}
          </ul>
        </article>
      </div>

      <!-- Real EDA & Evaluation Plots -->
      <div id="edaPlotsGrid" class="grid-2">
        <article class="card"><p class="card-desc">Loading generated Matplotlib/Seaborn plots…</p></article>
      </div>
    </section>
  `;

  return {
    html,
    async mount(root) {
      animateChartElements(root);
      const grid = root.querySelector('#edaPlotsGrid');
      try {
        const res = await fetch('/api/analytics');
        if (!res.ok) return;
        const data = await res.json();
        if (Array.isArray(data.plots) && data.plots.length > 0) {
          grid.innerHTML = renderPlotCards(data.plots);
        }
      } catch (_err) {
        // Leave clean notice if server is unreachable
      }
    },
  };
}
