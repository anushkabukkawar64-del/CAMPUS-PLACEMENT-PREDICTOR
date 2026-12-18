import { renderPlacementDonut } from '../components/charts.js';
import { icon } from '../components/icons.js';
import { HOW_IT_WORKS_STEPS } from '../data/projectData.js';

export function renderOverviewPage({ navigate, projectResults }) {
  const dataset = projectResults?.dataset;
  const models = projectResults?.models || [];
  const selectedModel = models.find((m) => m.selected) || models[0];

  const html = `
    <section class="page-enter">
      <!-- Hero Panel -->
      <div class="hero-panel">
        <div>
          <span class="hero-eyebrow">
            ${icon('sparkles', 14)}
            University Placement Decision Support
          </span>
          <h1 class="hero-title">Turning Student Readiness Into Placement Insights.</h1>
          <p class="hero-subtitle">
            Predict final-year student placement outcomes from CGPA, internships, projects, coding skills, and communication skills so the placement cell can support students who need extra training.
          </p>
          <div class="hero-actions">
            <button type="button" class="btn-hero-light" data-nav-target="predict">
              ${icon('sparkles', 16)}
              Predict Placement
              ${icon('arrowRight', 16)}
            </button>
            <button type="button" class="btn-hero-ghost" data-nav-target="insights">
              ${icon('barChart3', 16)}
              Explore Model Insights
            </button>
          </div>
        </div>

        <div class="hero-visual" aria-hidden="true">
          <svg class="hero-abstract-svg" viewBox="0 0 260 220" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect x="18" y="18" width="224" height="184" rx="28" fill="rgba(222,197,158,0.12)" stroke="rgba(222,197,158,0.34)" stroke-width="1.5"/>
            <circle cx="192" cy="64" r="36" fill="#DEC59E" fill-opacity="0.38"/>
            <circle cx="78" cy="148" r="44" fill="#C4866D" fill-opacity="0.36"/>
            <path d="M44 148C72 148 82 98 116 98C148 98 156 124 182 118C202 113 210 74 222 60" stroke="#FAF6EE" stroke-width="4" stroke-linecap="round"/>
            <circle class="hero-pulse-node" cx="116" cy="98" r="7" fill="#FAF6EE"/>
            <circle class="hero-pulse-node" style="animation-delay: 0.7s;" cx="182" cy="118" r="7" fill="#C4866D"/>
            <circle class="hero-pulse-node" style="animation-delay: 1.4s;" cx="222" cy="60" r="8" fill="#DEC59E"/>
            <rect x="44" y="46" width="84" height="12" rx="6" fill="rgba(222,197,158,0.55)"/>
            <rect x="44" y="66" width="56" height="8" rx="4" fill="rgba(250,246,238,0.32)"/>
          </svg>
        </div>
      </div>

      ${
        dataset && selectedModel
          ? `
        <!-- 4 Metric Cards -->
        <div class="grid-4" style="margin-bottom: 24px;">
          <article class="card card-lift kpi-card">
            <div class="kpi-accent-bar kpi-accent-kombu"></div>
            <div class="kpi-top">
              <div class="kpi-icon-wrap">${icon('users', 19)}</div>
              <span class="pill pill-brandy">Dataset</span>
            </div>
            <div class="kpi-value">${dataset.cleaned_records.toLocaleString()}</div>
            <div class="kpi-label">Student Records</div>
            <div class="kpi-meta">${dataset.total_columns} columns · ${dataset.selected_features.length} selected inputs</div>
          </article>

          <article class="card card-lift kpi-card">
            <div class="kpi-accent-bar kpi-accent-dingley"></div>
            <div class="kpi-top">
              <div class="kpi-icon-wrap">${icon('checkCircle', 19)}</div>
              <span class="pill pill-primary">${dataset.placed_pct.toFixed(1)}%</span>
            </div>
            <div class="kpi-value">${dataset.placed_count.toLocaleString()}</div>
            <div class="kpi-label">Placed Students</div>
            <div class="kpi-meta">Historical positive outcomes</div>
          </article>

          <article class="card card-lift kpi-card">
            <div class="kpi-accent-bar kpi-accent-copper"></div>
            <div class="kpi-top">
              <div class="kpi-icon-wrap">${icon('alertCircle', 19)}</div>
              <span class="pill pill-copper">${dataset.not_placed_pct.toFixed(1)}%</span>
            </div>
            <div class="kpi-value">${dataset.not_placed_count.toLocaleString()}</div>
            <div class="kpi-label">Not Placed Students</div>
            <div class="kpi-meta">Target group for mentoring</div>
          </article>

          <article class="card card-lift kpi-card">
            <div class="kpi-accent-bar kpi-accent-brandy"></div>
            <div class="kpi-top">
              <div class="kpi-icon-wrap">${icon('award', 19)}</div>
              <span class="pill pill-primary">Decision Matrix</span>
            </div>
            <div class="kpi-value">${models.length}</div>
            <div class="kpi-label">ML Algorithms Evaluated</div>
            <div class="kpi-meta">Selected: ${selectedModel.short_name} (${selectedModel.accuracy}%)</div>
          </article>
        </div>

        <!-- Placement Distribution & Selected Model Summary -->
        <div class="grid-2" style="margin-bottom: 24px;">
          <article class="card card-lift">
            <div class="card-header">
              <div>
                <h2 class="card-title">Placement Distribution</h2>
                <p class="card-desc">Outcome breakdown across all ${dataset.cleaned_records.toLocaleString()} records in ${dataset.source_name}.</p>
              </div>
              <span class="pill pill-brandy">Actual Dataset</span>
            </div>
            ${renderPlacementDonut(dataset.placed_count, dataset.not_placed_count)}
          </article>

          <article class="card card-lift card-tint" style="display: flex; flex-direction: column; justify-content: space-between;">
            <div>
              <div class="card-header">
                <div>
                  <h2 class="card-title">Selected Model: ${selectedModel.name}</h2>
                  <p class="card-desc">Chosen dynamically by the Decision Matrix (${selectedModel.decision_matrix.overall_score}/10 overall score).</p>
                </div>
                <span class="pill pill-primary">${selectedModel.short_name}</span>
              </div>
              <div class="grid-3" style="gap: 12px; margin-top: 8px;">
                <div style="background: var(--surface-card); padding: 14px; border-radius: var(--radius-sm); border: 1px solid var(--border-subtle);">
                  <div style="font-size: 0.76rem; color: var(--text-muted); font-weight: 600;">Accuracy</div>
                  <div style="font-family: var(--font-display); font-size: 1.35rem; font-weight: 800; color: var(--accent-primary); margin-top: 4px;">${selectedModel.accuracy}%</div>
                </div>
                <div style="background: var(--surface-card); padding: 14px; border-radius: var(--radius-sm); border: 1px solid var(--border-subtle);">
                  <div style="font-size: 0.76rem; color: var(--text-muted); font-weight: 600;">F1 Score</div>
                  <div style="font-family: var(--font-display); font-size: 1.35rem; font-weight: 800; margin-top: 4px;">${selectedModel.f1_score}%</div>
                </div>
                <div style="background: var(--surface-card); padding: 14px; border-radius: var(--radius-sm); border: 1px solid var(--border-subtle);">
                  <div style="font-size: 0.76rem; color: var(--text-muted); font-weight: 600;">ROC-AUC</div>
                  <div style="font-family: var(--font-display); font-size: 1.35rem; font-weight: 800; color: var(--accent-copper-text); margin-top: 4px;">${selectedModel.roc_auc}%</div>
                </div>
              </div>
            </div>

            <div style="margin-top: 20px; display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;">
              <span style="font-size: 0.85rem; color: var(--text-secondary);">Test a final-year student profile live</span>
              <button type="button" class="btn-primary" data-nav-target="predict">
                Open Predictor
                ${icon('arrowRight', 16)}
              </button>
            </div>
          </article>
        </div>
      `
          : `
        <article class="card" style="margin-bottom: 24px;">
          <h2 class="card-title">Backend Results Unavailable</h2>
          <p class="card-desc" style="margin-top: 6px;">
            Start the Python server (<code>python3 backend/server.py</code>) and ensure <code>python3 backend/train_model.py</code> has generated <code>models/evaluation_results.json</code>.
          </p>
        </article>
      `
      }

      <!-- How It Works -->
      <article class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">How It Works</h2>
            <p class="card-desc">A transparent three-step workflow from student attributes to placement prediction and coaching guidance.</p>
          </div>
        </div>

        <div class="steps-grid">
          ${HOW_IT_WORKS_STEPS.map(
            (step, index) => `
            <div class="step-card">
              <div class="step-num-row">
                <span class="step-num">${step.number}</span>
                ${
                  index < HOW_IT_WORKS_STEPS.length - 1
                    ? `<span class="step-connector">${icon('arrowRight', 18)}</span>`
                    : `<span class="step-connector">${icon(step.icon, 18)}</span>`
                }
              </div>
              <h3 class="step-title">${step.number} — ${step.title}</h3>
              <p class="step-desc">${step.description}</p>
            </div>
          `
          ).join('')}
        </div>
      </article>
    </section>
  `;

  return {
    html,
    mount(root) {
      root.querySelectorAll('[data-nav-target]').forEach((btn) => {
        btn.addEventListener('click', () => navigate(btn.getAttribute('data-nav-target')));
      });
    },
  };
}
