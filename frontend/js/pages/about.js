import { icon } from '../components/icons.js';
import { ABOUT_QA_SECTIONS, ML_WORKFLOW_STEPS, PROJECT_INFO, TECH_STACK } from '../data/projectData.js';

export function renderAboutPage({ projectResults }) {
  const selectedName = projectResults?.selected_model_name;

  const html = `
    <section class="page-enter">
      <div class="page-header">
        <div>
          <span class="page-eyebrow">${icon('bookOpen', 14)} Project Documentation &amp; Viva Guide</span>
          <h1 class="page-title">${PROJECT_INFO.name}</h1>
          <p class="page-subtitle">${PROJECT_INFO.objective}</p>
        </div>
        <span class="pill pill-primary">${selectedName ? `Active Model: ${selectedName}` : '2026 Case Study'}</span>
      </div>

      <!-- Visual ML Workflow -->
      <article class="card card-tint" style="margin-bottom: 24px;">
        <div class="card-header" style="margin-bottom: 14px;">
          <div>
            <h2 class="card-title">End-to-End Machine Learning Workflow</h2>
            <p class="card-desc">Structured pipeline from 100,000-row dataset cleaning and 4-model evaluation to live student prediction.</p>
          </div>
        </div>

        <div class="workflow-strip">
          ${ML_WORKFLOW_STEPS.map(
            (step, idx) => `
            <span class="workflow-node ${idx === ML_WORKFLOW_STEPS.length - 1 ? 'is-final' : ''}">${step}</span>
            ${
              idx < ML_WORKFLOW_STEPS.length - 1
                ? `<span class="workflow-arrow">${icon('arrowRight', 16)}</span>`
                : ''
            }
          `
          ).join('')}
        </div>
      </article>

      <!-- Beginner-Friendly Viva & Case Study Explanation -->
      <div class="grid-2" style="margin-bottom: 24px;">
        ${ABOUT_QA_SECTIONS.map(
          (sec, index) => `
          <article class="card card-lift">
            <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
              <span class="pill pill-brandy">0${index + 1}</span>
              <h2 class="card-title">${sec.title}</h2>
            </div>
            <p style="font-size: 0.9rem; color: var(--text-secondary); line-height: 1.65;">${sec.body}</p>
          </article>
        `
        ).join('')}
      </div>

      <!-- Technology Stack -->
      <article class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Technology Stack</h2>
            <p class="card-desc">Core Python libraries and modular web technologies powering the finalized project.</p>
          </div>
          <span class="pill pill-copper">${icon('layers', 14)} Architecture</span>
        </div>

        <div style="display: flex; flex-wrap: wrap; gap: 10px;">
          ${TECH_STACK.map(
            (tech) => `
            <span class="pill pill-primary" style="padding: 8px 16px; font-size: 0.85rem;">
              ${tech}
            </span>
          `
          ).join('')}
        </div>
      </article>
    </section>
  `;

  return { html };
}
