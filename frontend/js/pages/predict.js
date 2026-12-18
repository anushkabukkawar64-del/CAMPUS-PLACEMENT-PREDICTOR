import { icon } from '../components/icons.js';
import { PREDICTION_SCHEMA, PROFILE_PRESETS } from '../data/projectData.js';

function createInitialFormState() {
  const state = {};
  PREDICTION_SCHEMA.inputs.forEach((f) => {
    state[f.key] = f.defaultValue;
  });
  return state;
}

function toNormalizedPct(field, rawValue) {
  const val = Math.max(field.min, Math.min(field.max, Number(rawValue) || 0));
  return ((val - field.min) / (field.max - field.min)) * 100;
}

function computeReadinessIndex(formState) {
  const total = PREDICTION_SCHEMA.inputs.reduce((acc, f) => acc + toNormalizedPct(f, formState[f.key]), 0);
  return total / PREDICTION_SCHEMA.inputs.length;
}

function formatFieldValue(field, rawValue) {
  const num = Number(rawValue);
  if (Number.isNaN(num)) return String(rawValue);
  const formatted = field.decimals === 0 ? String(Math.round(num)) : num.toFixed(field.decimals);
  return `${formatted}${field.unit ? ` ${field.unit}` : ''}`;
}

export function renderPredictPage({ projectResults }) {
  let formState = createInitialFormState();
  let lastResult = null;
  let isSubmitting = false;

  const selectedModelName = projectResults?.selected_model_name || 'Selected ML Pipeline';
  const ringRadius = 34;
  const ringCircumference = 2 * Math.PI * ringRadius;

  function renderSliderTrackBackground(field, val) {
    const pct = Math.max(0, Math.min(100, toNormalizedPct(field, val)));
    return `linear-gradient(90deg, var(--slider-fill-start) 0%, var(--slider-fill-end) ${pct}%, var(--slider-track) ${pct}%)`;
  }

  function validateForm() {
    const errors = {};
    PREDICTION_SCHEMA.inputs.forEach((f) => {
      const raw = formState[f.key];
      const val = Number(raw);
      if (raw === '' || raw === null || Number.isNaN(val)) {
        errors[f.key] = `Enter a valid number for ${f.label}.`;
        return;
      }
      if (val < f.min || val > f.max) {
        errors[f.key] = `${f.label} must be between ${f.min} and ${f.max}.`;
        return;
      }
      if (f.decimals === 0 && !Number.isInteger(val)) {
        errors[f.key] = `${f.label} must be a whole number.`;
      }
    });
    return errors;
  }

  function renderLivePreviewCard() {
    const readiness = computeReadinessIndex(formState);
    const ringOffset = ringCircumference - (readiness / 100) * ringCircumference;

    return `
      <div class="card card-lift page-enter">
        <div class="card-header" style="margin-bottom: 12px;">
          <div>
            <span class="form-section-tag">Live Summary</span>
            <h3 class="card-title" style="margin-top: 2px;">Student Profile Snapshot</h3>
          </div>
          <span class="pill pill-primary">Interactive</span>
        </div>

        <div class="preset-strip" aria-label="Quick sample profiles">
          ${PROFILE_PRESETS.map(
            (preset) => `
            <button type="button" class="preset-btn" data-preset-id="${preset.id}">
              ${preset.label}
            </button>
          `
          ).join('')}
        </div>

        <div class="preview-ring-row">
          <svg class="preview-ring-svg" viewBox="0 0 84 84" aria-hidden="true">
            <circle cx="42" cy="42" r="${ringRadius}" fill="none" stroke="var(--chart-track)" stroke-width="8" />
            <circle
              id="previewRingArc"
              class="preview-ring-arc"
              cx="42"
              cy="42"
              r="${ringRadius}"
              fill="none"
              stroke="var(--accent-primary)"
              stroke-width="8"
              stroke-linecap="round"
              stroke-dasharray="${ringCircumference}"
              stroke-dashoffset="${ringOffset}"
              transform="rotate(-90 42 42)"
            />
            <text id="previewAvgText" x="42" y="46" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="14" font-weight="800" fill="var(--text-primary)">${readiness.toFixed(1)}%</text>
          </svg>
          <div>
            <div style="font-size: 0.88rem; font-weight: 700; color: var(--text-primary);">Normalized Readiness Index</div>
            <div style="font-size: 0.8rem; color: var(--text-secondary); margin-top: 3px;">
              Reflects CGPA, internships, projects, coding, and communication inputs live.
            </div>
          </div>
        </div>

        <div class="preview-bars">
          ${PREDICTION_SCHEMA.inputs
            .map((field) => {
              const pct = toNormalizedPct(field, formState[field.key]);
              return `
                <div class="preview-bar-item">
                  <span style="color: var(--text-secondary); font-weight: 600;">${field.label}</span>
                  <div class="preview-bar-track">
                    <div id="previewBarFill-${field.key}" class="preview-bar-fill" style="width: ${pct.toFixed(1)}%;"></div>
                  </div>
                  <span id="previewBarVal-${field.key}" style="text-align: right; font-weight: 700; font-variant-numeric: tabular-nums; color: var(--text-primary);">${formatFieldValue(field, formState[field.key])}</span>
                </div>
              `;
            })
            .join('')}
        </div>

        <div class="preview-chips">
          <span class="pill pill-brandy" id="previewChip-cgpa">CGPA: ${Number(formState.cgpa).toFixed(2)}</span>
          <span class="pill pill-copper" id="previewChip-internships">Internships: ${formState.internships_count}</span>
          <span class="pill pill-primary" id="previewChip-projects">Projects: ${formState.projects_count}</span>
        </div>
      </div>
    `;
  }

  function renderResultPanel() {
    if (!lastResult) {
      return renderLivePreviewCard();
    }

    if (lastResult.mode === 'prediction') {
      const data = lastResult.data;
      const isPlaced = Boolean(data.placed);
      const cardClass = isPlaced ? 'result-card-success' : 'result-card-support';
      const pillClass = isPlaced ? 'pill-success' : 'pill-support';
      const statusTitle = isPlaced ? 'Likely Placed' : 'Additional Training Recommended';
      const meterFillClass = isPlaced ? 'is-success' : 'is-support';
      const explanation = data.explanation || {};
      const recommendations = Array.isArray(data.recommendations) ? data.recommendations : [];
      const strengths = Array.isArray(explanation.strengths) ? explanation.strengths : [];
      const areasToImprove = Array.isArray(explanation.areas_to_improve) ? explanation.areas_to_improve : [];

      return `
        <div class="card ${cardClass} page-enter">
          <div style="display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;">
            <span class="pill ${pillClass}">
              ${icon(isPlaced ? 'checkCircle' : 'alertCircle', 14)}
              ${data.outcome}
            </span>
            <span style="font-size: 0.78rem; color: var(--text-muted); font-weight: 600;">
              ${data.model_used}
            </span>
          </div>

          <h3 style="margin-top: 16px; font-size: 1.42rem;">${statusTitle}</h3>
          <p style="margin-top: 6px; font-size: 0.9rem; color: var(--text-secondary);">
            ${explanation.summary || ''}
          </p>

          <div class="confidence-meter">
            <div style="display: flex; justify-content: space-between; align-items: baseline;">
              <span style="font-size: 0.84rem; font-weight: 600; color: var(--text-secondary);">
                ${data.probability_supported ? 'Placement Probability' : 'Model Output'}
              </span>
              <span style="font-family: var(--font-display); font-size: 1.5rem; font-weight: 800; color: ${isPlaced ? 'var(--success-text)' : 'var(--support-text)'};">
                ${data.probability_supported ? `${Number(data.placed_probability).toFixed(1)}%` : data.outcome}
              </span>
            </div>
            <div class="meter-bar-track">
              <div class="meter-bar-fill ${meterFillClass}" style="width: ${Number(data.confidence_score).toFixed(1)}%;"></div>
            </div>
            <div style="margin-top: 10px; font-size: 0.8rem; color: var(--text-muted); display: flex; justify-content: space-between;">
              <span>Predicted Outcome Confidence:</span>
              <strong style="color: var(--text-primary);">${Number(data.confidence_score).toFixed(1)}%</strong>
            </div>
          </div>

          ${
            strengths.length > 0 || areasToImprove.length > 0
              ? `
            <div style="margin-top: 14px; display: flex; flex-direction: column; gap: 10px;">
              ${
                strengths.length > 0
                  ? `
                <div style="padding: 12px 14px; border-radius: var(--radius-sm); background: var(--surface-elevated); border: 1px solid var(--border-subtle);">
                  <div style="font-size: 0.78rem; font-weight: 700; color: var(--success-text); margin-bottom: 6px;">Positive Profile Drivers</div>
                  <ul style="margin: 0; padding-left: 18px; font-size: 0.82rem; color: var(--text-secondary); display: flex; flex-direction: column; gap: 4px;">
                    ${strengths.map((s) => `<li>${s}</li>`).join('')}
                  </ul>
                </div>
              `
                  : ''
              }
              ${
                areasToImprove.length > 0
                  ? `
                <div style="padding: 12px 14px; border-radius: var(--radius-sm); background: var(--surface-elevated); border: 1px solid var(--border-subtle);">
                  <div style="font-size: 0.78rem; font-weight: 700; color: var(--accent-copper-text); margin-bottom: 6px;">Areas Below Placed Cohort Mean</div>
                  <ul style="margin: 0; padding-left: 18px; font-size: 0.82rem; color: var(--text-secondary); display: flex; flex-direction: column; gap: 4px;">
                    ${areasToImprove.map((g) => `<li>${g}</li>`).join('')}
                  </ul>
                </div>
              `
                  : ''
              }
            </div>
          `
              : ''
          }

          ${
            recommendations.length > 0
              ? `
            <div style="margin-top: 14px; padding: 13px 15px; border-radius: var(--radius-sm); background: var(--surface-tint); border: 1px solid var(--border-accent);">
              <div style="font-size: 0.8rem; font-weight: 700; color: var(--text-primary); margin-bottom: 6px;">Recommended Next Steps</div>
              <ul style="margin: 0; padding-left: 18px; font-size: 0.82rem; color: var(--text-secondary); display: flex; flex-direction: column; gap: 5px;">
                ${recommendations.map((rec) => `<li>${rec}</li>`).join('')}
              </ul>
            </div>
          `
              : ''
          }

          <div class="preview-chips" style="margin-top: 14px;">
            <span class="pill pill-brandy">CGPA: ${Number(data.validated_input.cgpa).toFixed(2)}</span>
            <span class="pill pill-copper">Internships: ${data.validated_input.internships_count}</span>
            <span class="pill pill-primary">Projects: ${data.validated_input.projects_count}</span>
          </div>
        </div>
      `;
    }

    if (lastResult.mode === 'model_not_loaded') {
      return `
        <div class="card result-card-pending page-enter">
          <span class="pill pill-copper">
            ${icon('cpu', 14)}
            Model Artifact Unavailable
          </span>
          <h3 style="margin-top: 14px; font-size: 1.2rem;">Trained Model Artifact Not Loaded</h3>
          <p style="margin-top: 8px; font-size: 0.88rem; color: var(--text-secondary);">
            Run <code>python3 backend/train_model.py</code> to train the models on
            <code>dataset/student_placement_prediction_dataset_2026.csv</code> and generate <code>models/placement_model.joblib</code>.
          </p>
          <pre class="code-preview">${JSON.stringify(lastResult.payload, null, 2)}</pre>
        </div>
      `;
    }

    return `
      <div class="card result-card-support page-enter">
        <span class="pill pill-support">${icon('alertCircle', 14)} Prediction Error</span>
        <h3 style="margin-top: 14px; font-size: 1.16rem;">Could Not Complete Prediction</h3>
        <p style="margin-top: 8px; font-size: 0.88rem; color: var(--text-secondary);">
          ${lastResult.message || 'Ensure the Python server is running via python3 backend/server.py.'}
        </p>
      </div>
    `;
  }

  const html = `
    <section class="page-enter">
      <div class="page-header">
        <div>
          <span class="page-eyebrow">${icon('sparkles', 14)} Interactive Predictor</span>
          <h1 class="page-title">Predict Campus Placement</h1>
          <p class="page-subtitle">
            Enter a student's CGPA, internships, projects, coding skill score, and communication skill score to run genuine inference on the trained Python ML pipeline.
          </p>
        </div>
        <button type="button" id="resetFormBtn" class="btn-secondary">
          ${icon('rotateCcw', 15)}
          Reset Defaults
        </button>
      </div>

      <div class="predict-layout">
        <!-- Left: Student Prediction Form -->
        <form id="predictionForm" class="card" novalidate>
          <div class="form-section">
            <div class="form-section-head">
              <div>
                <span class="form-section-tag">Student Attributes</span>
                <h2 class="form-section-title">Academic &amp; Employability Readiness</h2>
              </div>
              <span class="pill pill-brandy">5 Model Inputs</span>
            </div>

            <div class="grid-2" style="gap: 14px;">
              ${PREDICTION_SCHEMA.inputs
                .map(
                  (field) => `
                  <div class="slider-field" data-field-wrap="${field.key}">
                    <div class="slider-top">
                      <div>
                        <label class="field-label" for="num-${field.key}">${field.label}</label>
                        <div style="font-size: 0.74rem; color: var(--text-muted);">${field.hint}</div>
                      </div>
                      <div class="pct-input-wrap">
                        <input
                          id="num-${field.key}"
                          name="${field.key}"
                          type="number"
                          class="pct-number"
                          min="${field.min}"
                          max="${field.max}"
                          step="${field.step}"
                          value="${formState[field.key]}"
                        />
                        ${field.unit ? `<span class="pct-symbol">${field.unit}</span>` : ''}
                      </div>
                    </div>
                    <input
                      id="range-${field.key}"
                      type="range"
                      class="range-slider"
                      min="${field.min}"
                      max="${field.max}"
                      step="${field.step}"
                      value="${formState[field.key]}"
                      style="background: ${renderSliderTrackBackground(field, formState[field.key])};"
                      aria-label="${field.label} slider"
                    />
                    <div class="slider-scale">
                      <span>${field.min}${field.unit === '%' ? '%' : ''}</span>
                      <span>${(field.max / 2).toFixed(field.decimals === 0 ? 0 : 1)}${field.unit === '%' ? '%' : ''}</span>
                      <span>${field.max}${field.unit === '%' ? '%' : ''}</span>
                    </div>
                    <div class="field-error" id="err-${field.key}" hidden></div>
                  </div>
                `
                )
                .join('')}
            </div>
          </div>

          <div style="display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;">
            <span style="font-size: 0.82rem; color: var(--text-muted);">
              Evaluated live by ${selectedModelName} via <code>/api/predict</code>
            </span>
            <button type="submit" id="submitPredictBtn" class="btn-primary">
              <span>Predict Placement</span>
              ${icon('arrowRight', 16)}
            </button>
          </div>
        </form>

        <!-- Right: Live Profile Preview / Prediction Output Panel -->
        <aside id="predictionResultSlot" class="result-sticky" aria-live="polite">
          ${renderResultPanel()}
        </aside>
      </div>
    </section>
  `;

  return {
    html,
    mount(root) {
      const form = root.querySelector('#predictionForm');
      const resultSlot = root.querySelector('#predictionResultSlot');
      const submitBtn = root.querySelector('#submitPredictBtn');
      const resetBtn = root.querySelector('#resetFormBtn');

      function updateLivePreviewDOM() {
        if (lastResult !== null) return;
        const readiness = computeReadinessIndex(formState);
        const avgEl = root.querySelector('#previewAvgText');
        const arcEl = root.querySelector('#previewRingArc');
        if (avgEl) avgEl.textContent = `${readiness.toFixed(1)}%`;
        if (arcEl) {
          arcEl.style.strokeDashoffset = String(ringCircumference - (readiness / 100) * ringCircumference);
        }

        PREDICTION_SCHEMA.inputs.forEach((field) => {
          const pct = toNormalizedPct(field, formState[field.key]);
          const fill = root.querySelector(`#previewBarFill-${field.key}`);
          const txt = root.querySelector(`#previewBarVal-${field.key}`);
          if (fill) fill.style.width = `${pct.toFixed(1)}%`;
          if (txt) txt.textContent = formatFieldValue(field, formState[field.key]);
        });

        const cgpaChip = root.querySelector('#previewChip-cgpa');
        const internChip = root.querySelector('#previewChip-internships');
        const projChip = root.querySelector('#previewChip-projects');
        if (cgpaChip) cgpaChip.textContent = `CGPA: ${Number(formState.cgpa).toFixed(2)}`;
        if (internChip) internChip.textContent = `Internships: ${formState.internships_count}`;
        if (projChip) projChip.textContent = `Projects: ${formState.projects_count}`;
      }

      function syncFormControlsFromState() {
        PREDICTION_SCHEMA.inputs.forEach((field) => {
          const numInput = root.querySelector(`#num-${field.key}`);
          const rangeInput = root.querySelector(`#range-${field.key}`);
          numInput.value = formState[field.key];
          rangeInput.value = formState[field.key];
          rangeInput.style.background = renderSliderTrackBackground(field, formState[field.key]);
        });
      }

      function bindPresetButtons() {
        root.querySelectorAll('.preset-btn[data-preset-id]').forEach((btn) => {
          btn.addEventListener('click', () => {
            const preset = PROFILE_PRESETS.find((p) => p.id === btn.getAttribute('data-preset-id'));
            if (!preset) return;
            formState = { ...preset.values };
            lastResult = null;
            clearErrors();
            syncFormControlsFromState();
            updateLivePreviewDOM();
          });
        });
      }

      function updateResultSlot() {
        resultSlot.innerHTML = renderResultPanel();
        bindPresetButtons();
      }

      function clearErrors() {
        root.querySelectorAll('.field-error').forEach((el) => {
          el.textContent = '';
          el.hidden = true;
        });
      }

      function showErrors(errors) {
        Object.entries(errors).forEach(([key, msg]) => {
          const el = root.querySelector(`#err-${key}`);
          if (el) {
            el.textContent = msg;
            el.hidden = false;
          }
        });
      }

      bindPresetButtons();

      // Sync sliders and numeric inputs
      PREDICTION_SCHEMA.inputs.forEach((field) => {
        const numInput = root.querySelector(`#num-${field.key}`);
        const rangeInput = root.querySelector(`#range-${field.key}`);

        rangeInput.addEventListener('input', () => {
          formState[field.key] = Number(rangeInput.value);
          numInput.value = rangeInput.value;
          rangeInput.style.background = renderSliderTrackBackground(field, rangeInput.value);
          updateLivePreviewDOM();
        });

        numInput.addEventListener('input', () => {
          const val = numInput.value === '' ? '' : Number(numInput.value);
          formState[field.key] = val;
          if (val !== '' && !Number.isNaN(val)) {
            const clamped = Math.max(field.min, Math.min(field.max, val));
            rangeInput.value = clamped;
            rangeInput.style.background = renderSliderTrackBackground(field, clamped);
          }
          updateLivePreviewDOM();
        });
      });

      resetBtn.addEventListener('click', () => {
        formState = createInitialFormState();
        lastResult = null;
        clearErrors();
        syncFormControlsFromState();
        updateResultSlot();
      });

      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        if (isSubmitting) return;

        clearErrors();
        const errors = validateForm();
        if (Object.keys(errors).length > 0) {
          showErrors(errors);
          return;
        }

        isSubmitting = true;
        submitBtn.disabled = true;
        submitBtn.textContent = 'Analyzing Profile…';

        try {
          const response = await fetch('/api/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(formState),
          });
          const data = await response.json();

          if (response.ok && data.prediction_available) {
            lastResult = { mode: 'prediction', data };
          } else if (data.error_type === 'model_not_loaded') {
            lastResult = { mode: 'model_not_loaded', payload: data.validated_input || formState };
          } else if (data.error_type === 'validation_error' && data.field_errors) {
            showErrors(data.field_errors);
            lastResult = { mode: 'error', message: data.message };
          } else {
            lastResult = { mode: 'error', message: data.message || data.error || 'Prediction failed.' };
          }
        } catch (_err) {
          lastResult = {
            mode: 'error',
            message: 'Unable to reach /api/predict. Make sure the Python server is running.',
          };
        } finally {
          isSubmitting = false;
          submitBtn.disabled = false;
          submitBtn.innerHTML = `<span>Predict Placement</span> ${icon('arrowRight', 16)}`;
          updateResultSlot();
        }
      });
    },
  };
}
