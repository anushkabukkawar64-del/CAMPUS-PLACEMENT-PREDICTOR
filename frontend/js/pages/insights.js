import {
  animateHorizontalBars,
  renderHorizontalBarComparison,
  renderRocCurveSvg,
} from '../components/charts.js';
import { icon } from '../components/icons.js';

const METRIC_OPTIONS = [
  { key: 'accuracy', label: 'Accuracy' },
  { key: 'precision', label: 'Precision' },
  { key: 'recall', label: 'Recall' },
  { key: 'f1_score', label: 'F1 Score' },
  { key: 'roc_auc', label: 'ROC-AUC' },
  { key: 'cv_mean', label: 'CV Mean' },
];

function renderModelDiagnostics(model) {
  const cm = model.confusion_matrix;
  const rep = model.classification_report || {};
  const reportRows = ['Not Placed', 'Placed', 'macro avg', 'weighted avg'].filter((k) => rep[k]);

  return `
    <div class="grid-2" style="gap: 20px;">
      <div>
        <div style="font-size: 0.84rem; font-weight: 700; color: var(--text-primary); margin-bottom: 10px;">
          Confusion Matrix — ${model.name}
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Actual \\ Predicted</th>
                <th>Not Placed</th>
                <th>Placed</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Not Placed</strong></td>
                <td><strong>${cm.tn.toLocaleString()}</strong> <span style="font-size: 0.74rem; color: var(--text-muted);">(TN)</span></td>
                <td>${cm.fp.toLocaleString()} <span style="font-size: 0.74rem; color: var(--text-muted);">(FP)</span></td>
              </tr>
              <tr class="is-highlighted">
                <td><strong>Placed</strong></td>
                <td>${cm.fn.toLocaleString()} <span style="font-size: 0.74rem; color: var(--text-muted);">(FN)</span></td>
                <td><strong>${cm.tp.toLocaleString()}</strong> <span style="font-size: 0.74rem; color: var(--text-muted);">(TP)</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div>
        <div style="font-size: 0.84rem; font-weight: 700; color: var(--text-primary); margin-bottom: 10px;">
          Classification Report — ${model.name}
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Class / Avg</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>F1</th>
                <th>Support</th>
              </tr>
            </thead>
            <tbody>
              ${reportRows
                .map(
                  (label) => `
                <tr>
                  <td><strong>${label}</strong></td>
                  <td>${rep[label].precision.toFixed(2)}%</td>
                  <td>${rep[label].recall.toFixed(2)}%</td>
                  <td>${rep[label].f1_score.toFixed(2)}%</td>
                  <td>${rep[label].support.toLocaleString()}</td>
                </tr>
              `
                )
                .join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

export function renderInsightsPage({ projectResults }) {
  if (!projectResults || !Array.isArray(projectResults.models)) {
    return {
      html: `
        <section class="page-enter">
          <div class="page-header">
            <div>
              <span class="page-eyebrow">${icon('barChart3', 14)} Model Evaluation</span>
              <h1 class="page-title">Model Insights &amp; Decision Matrix</h1>
            </div>
          </div>
          <article class="card">
            <h2 class="card-title">Evaluation Results Not Loaded</h2>
            <p class="card-desc" style="margin-top: 8px;">
              Run <code>python3 backend/train_model.py</code> and ensure the Python server is running so real evaluation metrics can be loaded from <code>/api/results</code>.
            </p>
          </article>
        </section>
      `,
    };
  }

  const models = projectResults.models;
  const best = models.find((m) => m.selected) || models[0];
  const splitInfo = projectResults.split_info;
  const drivers = projectResults.feature_drivers || [];
  let activeMetric = 'accuracy';
  let activeDiagModelId = best.id;

  const html = `
    <section class="page-enter">
      <div class="page-header">
        <div>
          <span class="page-eyebrow">${icon('barChart3', 14)} Evaluation Benchmark</span>
          <h1 class="page-title">Model Insights &amp; Performance</h1>
          <p class="page-subtitle">
            Real evaluation results for all four classification algorithms trained on ${splitInfo.train_size.toLocaleString()} students and tested on ${splitInfo.test_size.toLocaleString()} held-out records.
          </p>
        </div>
        <span class="pill pill-primary">
          ${icon('award', 14)}
          Selected: ${best.name} (${best.decision_matrix.overall_score}/10)
        </span>
      </div>

      <!-- Final Selection Banner -->
      <article class="card card-tint" style="margin-bottom: 24px;">
        <div class="card-header" style="margin-bottom: 12px;">
          <div>
            <span class="pill pill-primary" style="margin-bottom: 8px;">Decision Matrix Winner</span>
            <h2 class="card-title" style="font-size: 1.24rem;">Why ${best.name} Was Selected</h2>
            <p class="card-desc" style="max-width: 78ch;">
              ${projectResults.selection_rationale}
            </p>
          </div>
        </div>
        <div class="grid-4" style="gap: 12px; margin-top: 12px;">
          <div style="background: var(--surface-card); border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); padding: 14px;">
            <div style="font-size: 0.76rem; color: var(--text-muted); font-weight: 600;">Test Accuracy</div>
            <div style="font-family: var(--font-display); font-size: 1.45rem; font-weight: 800; color: var(--accent-primary);">${best.accuracy}%</div>
          </div>
          <div style="background: var(--surface-card); border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); padding: 14px;">
            <div style="font-size: 0.76rem; color: var(--text-muted); font-weight: 600;">F1 Score</div>
            <div style="font-family: var(--font-display); font-size: 1.45rem; font-weight: 800;">${best.f1_score}%</div>
          </div>
          <div style="background: var(--surface-card); border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); padding: 14px;">
            <div style="font-size: 0.76rem; color: var(--text-muted); font-weight: 600;">ROC-AUC</div>
            <div style="font-family: var(--font-display); font-size: 1.45rem; font-weight: 800; color: var(--accent-copper-text);">${best.roc_auc}%</div>
          </div>
          <div style="background: var(--surface-card); border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); padding: 14px;">
            <div style="font-size: 0.76rem; color: var(--text-muted); font-weight: 600;">Repeated CV</div>
            <div style="font-family: var(--font-display); font-size: 1.25rem; font-weight: 800;">${best.cv_mean}% ± ${best.cv_std}%</div>
          </div>
        </div>
      </article>

      <!-- Visual Comparison + Advantages/Limitations -->
      <div class="grid-2" style="margin-bottom: 24px;">
        <article class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Visual Metric Comparison</h2>
              <p class="card-desc">Switch metrics to compare all four algorithms on actual Python results.</p>
            </div>
          </div>

          <div class="metric-tabs" id="metricTabs" style="margin-bottom: 20px;">
            ${METRIC_OPTIONS.map(
              (m) => `
              <button type="button" class="metric-tab ${m.key === activeMetric ? 'is-active' : ''}" data-metric="${m.key}">
                ${m.label}
              </button>
            `
            ).join('')}
          </div>

          <div id="metricChartContainer">
            ${renderHorizontalBarComparison(models, activeMetric)}
          </div>
        </article>

        <article class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Advantages &amp; Limitations</h2>
              <p class="card-desc">Plain-language strengths, trade-offs, and selection outcomes.</p>
            </div>
          </div>

          <div style="display: flex; flex-direction: column; gap: 12px;">
            ${models
              .map(
                (m) => `
              <div style="padding: 13px 15px; border-radius: var(--radius-sm); background: ${
                m.selected ? 'var(--surface-tint)' : 'var(--surface-elevated)'
              }; border: 1px solid ${m.selected ? 'var(--border-accent)' : 'var(--border-subtle)'};">
                <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 5px;">
                  <strong style="font-family: var(--font-display); font-size: 0.94rem;">${m.name}</strong>
                  ${m.selected ? '<span class="pill pill-primary">Selected</span>' : `<span style="font-size: 0.78rem; font-weight: 700; color: var(--text-muted);">${m.decision_matrix.overall_score}/10</span>`}
                </div>
                <p style="font-size: 0.81rem; color: var(--text-secondary);"><strong>Pros:</strong> ${m.advantages}</p>
                <p style="font-size: 0.81rem; color: var(--text-muted); margin-top: 3px;"><strong>Limits:</strong> ${m.limitations}</p>
              </div>
            `
              )
              .join('')}
          </div>
        </article>
      </div>

      <!-- Full Model Comparison Table -->
      <article class="card" style="margin-bottom: 24px;">
        <div class="card-header">
          <div>
            <h2 class="card-title">Complete Model Comparison</h2>
            <p class="card-desc">Actual held-out test metrics, repeated cross-validation stability, and wall-clock execution timings.</p>
          </div>
          <span class="pill pill-brandy">${splitInfo.test_size.toLocaleString()} Test Records</span>
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Algorithm</th>
                <th>Accuracy</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>F1 Score</th>
                <th>ROC-AUC</th>
                <th>Repeated CV</th>
                <th>Train Time</th>
                <th>Predict Time</th>
              </tr>
            </thead>
            <tbody>
              ${models
                .map(
                  (m) => `
                <tr class="${m.selected ? 'is-highlighted' : ''}">
                  <td>
                    <strong style="font-family: var(--font-display);">${m.short_name}</strong>
                    ${m.selected ? '<span class="pill pill-primary" style="margin-left: 6px;">Selected</span>' : ''}
                  </td>
                  <td><strong>${m.accuracy.toFixed(2)}%</strong></td>
                  <td>${m.precision.toFixed(2)}%</td>
                  <td>${m.recall.toFixed(2)}%</td>
                  <td>${m.f1_score.toFixed(2)}%</td>
                  <td><strong>${m.roc_auc.toFixed(2)}%</strong></td>
                  <td>${m.cv_mean.toFixed(2)}% ± ${m.cv_std.toFixed(2)}%</td>
                  <td>${m.train_time_sec.toFixed(3)}s</td>
                  <td>${m.predict_time_sec.toFixed(3)}s</td>
                </tr>
              `
                )
                .join('')}
            </tbody>
          </table>
        </div>
      </article>

      <!-- ROC Curves & Stability Analysis -->
      <div class="grid-2" style="margin-bottom: 24px;">
        <article class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">ROC Curve Comparison</h2>
              <p class="card-desc">True Positive Rate vs False Positive Rate across probability thresholds.</p>
            </div>
            <span class="pill pill-copper">Test Split</span>
          </div>
          ${renderRocCurveSvg(models)}
        </article>

        <article class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Validation &amp; Model Stability</h2>
              <p class="card-desc">Why a 1–2% accuracy gap does not automatically prove one model is superior.</p>
            </div>
            <span class="pill pill-brandy">5×2 Stratified CV</span>
          </div>

          <div style="display: flex; flex-direction: column; gap: 12px;">
            <div style="padding: 13px 15px; border-radius: var(--radius-sm); background: var(--surface-elevated); border: 1px solid var(--border-subtle);">
              <div style="font-size: 0.82rem; font-weight: 700; color: var(--text-primary);">Train-Test Split &amp; CV Protocol</div>
              <p style="font-size: 0.82rem; color: var(--text-secondary); margin-top: 4px;">
                Stratified 80/20 split (${splitInfo.train_size.toLocaleString()} train / ${splitInfo.test_size.toLocaleString()} test) paired with ${splitInfo.cv_strategy}.
              </p>
            </div>
            <div style="padding: 13px 15px; border-radius: var(--radius-sm); background: var(--surface-tint); border: 1px solid var(--border-accent);">
              <div style="font-size: 0.82rem; font-weight: 700; color: var(--text-primary);">Interpreting 1–2% Accuracy Differences</div>
              <p style="font-size: 0.82rem; color: var(--text-secondary); margin-top: 4px;">
                ${splitInfo.accuracy_difference_note}
              </p>
            </div>
          </div>
        </article>
      </div>

      <!-- Confusion Matrix & Classification Report -->
      <article class="card" style="margin-bottom: 24px;">
        <div class="card-header">
          <div>
            <h2 class="card-title">Confusion Matrix &amp; Classification Report</h2>
            <p class="card-desc">Inspect per-class precision, recall, F1, and prediction counts for each algorithm.</p>
          </div>
          <div class="metric-tabs" id="diagModelTabs">
            ${models
              .map(
                (m) => `
              <button type="button" class="metric-tab ${m.id === activeDiagModelId ? 'is-active' : ''}" data-model-id="${m.id}">
                ${m.short_name}
              </button>
            `
              )
              .join('')}
          </div>
        </div>

        <div id="diagContainer">
          ${renderModelDiagnostics(best)}
        </div>
      </article>

      <!-- Final Model Decision Matrix -->
      <article class="card" style="margin-bottom: 24px;">
        <div class="card-header">
          <div>
            <h2 class="card-title">Final Model Selection Decision Matrix</h2>
            <p class="card-desc">Objective 0–10 scoring across performance (35%), stability (20%), speed (20%), interpretability (15%), and compute efficiency (10%).</p>
          </div>
          <span class="pill pill-primary">Data-Driven Choice</span>
        </div>

        <div class="table-scroll" style="margin-bottom: 16px;">
          <table class="data-table">
            <thead>
              <tr>
                <th>Algorithm</th>
                <th>Performance</th>
                <th>Stability</th>
                <th>Speed</th>
                <th>Interpretability</th>
                <th>Compute</th>
                <th>Total Score</th>
              </tr>
            </thead>
            <tbody>
              ${[...models]
                .sort((a, b) => b.decision_matrix.overall_score - a.decision_matrix.overall_score)
                .map(
                  (m) => `
                <tr class="${m.selected ? 'is-highlighted' : ''}">
                  <td>
                    <strong style="font-family: var(--font-display);">${m.short_name}</strong>
                    ${m.selected ? '<span class="pill pill-primary" style="margin-left: 6px;">Winner</span>' : ''}
                  </td>
                  <td>${m.decision_matrix.predictive_performance.toFixed(2)}</td>
                  <td>${m.decision_matrix.stability.toFixed(2)}</td>
                  <td>${m.decision_matrix.speed.toFixed(2)}</td>
                  <td>${m.decision_matrix.interpretability.toFixed(2)}</td>
                  <td>${m.decision_matrix.computational_efficiency.toFixed(2)}</td>
                  <td><strong>${m.decision_matrix.overall_score.toFixed(2)} / 10</strong></td>
                </tr>
              `
                )
                .join('')}
            </tbody>
          </table>
        </div>

        <div class="grid-2" style="gap: 12px;">
          ${models
            .map(
              (m) => `
            <div style="padding: 13px 15px; border-radius: var(--radius-sm); background: ${
              m.selected ? 'var(--surface-tint)' : 'var(--surface-elevated)'
            }; border: 1px solid ${m.selected ? 'var(--border-accent)' : 'var(--border-subtle)'};">
              <div style="font-size: 0.84rem; font-weight: 700; color: var(--text-primary);">${m.name}</div>
              <p style="font-size: 0.8rem; color: var(--text-secondary); margin-top: 4px;">${m.selection_summary}</p>
            </div>
          `
            )
            .join('')}
        </div>
      </article>

      <!-- Selected Model Feature Drivers -->
      ${
        drivers.length > 0
          ? `
        <article class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Selected Model Feature Weights</h2>
              <p class="card-desc">Learned standardized contributions from the winning ${best.name} pipeline.</p>
            </div>
            <span class="pill pill-brandy">5 Inputs</span>
          </div>

          <div class="grid-2" style="gap: 16px;">
            ${drivers
              .map(
                (driver) => `
              <div class="hbar-row" style="padding: 14px 16px; border-radius: var(--radius-md); background: var(--surface-elevated); border: 1px solid var(--border-subtle);">
                <div class="hbar-meta">
                  <span class="hbar-name">${driver.label}</span>
                  <span class="pill pill-primary">${driver.weight >= 0 ? `+${driver.weight.toFixed(4)}` : driver.weight.toFixed(4)}</span>
                </div>
                <div class="hbar-track" style="height: 9px; margin-top: 6px;">
                  <div class="hbar-fill" data-target-width="${driver.strength_pct}" style="background: var(--grad-primary);"></div>
                </div>
              </div>
            `
              )
              .join('')}
          </div>
        </article>
      `
          : ''
      }
    </section>
  `;

  return {
    html,
    mount(root) {
      const chartBox = root.querySelector('#metricChartContainer');
      const diagBox = root.querySelector('#diagContainer');
      animateHorizontalBars(root);

      root.querySelectorAll('#metricTabs .metric-tab').forEach((btn) => {
        btn.addEventListener('click', () => {
          activeMetric = btn.getAttribute('data-metric');
          root.querySelectorAll('#metricTabs .metric-tab').forEach((b) => {
            b.classList.toggle('is-active', b === btn);
          });
          chartBox.innerHTML = renderHorizontalBarComparison(models, activeMetric);
          animateHorizontalBars(chartBox);
        });
      });

      root.querySelectorAll('#diagModelTabs .metric-tab').forEach((btn) => {
        btn.addEventListener('click', () => {
          activeDiagModelId = btn.getAttribute('data-model-id');
          root.querySelectorAll('#diagModelTabs .metric-tab').forEach((b) => {
            b.classList.toggle('is-active', b === btn);
          });
          const chosen = models.find((m) => m.id === activeDiagModelId) || best;
          diagBox.innerHTML = renderModelDiagnostics(chosen);
        });
      });
    },
  };
}
