import { icon } from './components/icons.js';
import { animateChartElements, animateCountUps, applyStaggerAnimations } from './components/motion.js';
import { renderAboutPage } from './pages/about.js';
import { renderAnalyticsPage } from './pages/analytics.js';
import { renderInsightsPage } from './pages/insights.js';
import { renderOverviewPage } from './pages/overview.js';
import { renderPredictPage } from './pages/predict.js';

const ROUTES = [
  { id: 'overview', label: 'Overview', icon: 'layoutDashboard', render: renderOverviewPage },
  { id: 'predict', label: 'Predict Placement', icon: 'sparkles', render: renderPredictPage },
  { id: 'insights', label: 'Model Insights', icon: 'barChart3', render: renderInsightsPage },
  { id: 'analytics', label: 'Dataset & Analytics', icon: 'database', render: renderAnalyticsPage },
  { id: 'about', label: 'About Project', icon: 'bookOpen', render: renderAboutPage },
];

const THEME_STORAGE_KEY = 'cpp-theme';

const state = {
  currentRoute: 'overview',
  theme: 'light',
  projectResults: null,
};

function getInitialTheme() {
  const attr = document.documentElement.getAttribute('data-theme');
  if (attr === 'dark' || attr === 'light') return attr;
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY);
    if (saved === 'dark' || saved === 'light') return saved;
  } catch (_err) {
    // Ignore storage access errors
  }
  return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function updateThemeUI() {
  document.documentElement.setAttribute('data-theme', state.theme);
  document.querySelectorAll('.theme-switch-btn[data-theme-value]').forEach((btn) => {
    const isActive = btn.getAttribute('data-theme-value') === state.theme;
    btn.classList.toggle('is-active', isActive);
    btn.setAttribute('aria-pressed', String(isActive));
  });

  const mobileBtn = document.getElementById('mobileThemeToggle');
  if (mobileBtn) {
    const nextLabel = state.theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode';
    mobileBtn.innerHTML = icon(state.theme === 'dark' ? 'sun' : 'moon', 18);
    mobileBtn.setAttribute('aria-label', nextLabel);
    mobileBtn.setAttribute('title', nextLabel);
  }
}

function setTheme(nextTheme) {
  if (nextTheme !== 'light' && nextTheme !== 'dark') return;
  state.theme = nextTheme;
  try {
    localStorage.setItem(THEME_STORAGE_KEY, nextTheme);
  } catch (_err) {
    // Ignore storage access errors
  }
  updateThemeUI();
}

function getRouteFromHash() {
  const hash = window.location.hash.replace('#', '').trim();
  return ROUTES.some((r) => r.id === hash) ? hash : 'overview';
}

function renderSidebarNav() {
  const navList = document.getElementById('navList');
  navList.innerHTML = ROUTES.map(
    (route) => `
    <li>
      <button
        type="button"
        class="nav-link ${state.currentRoute === route.id ? 'is-active' : ''}"
        data-route="${route.id}"
        aria-current="${state.currentRoute === route.id ? 'page' : 'false'}"
      >
        ${icon(route.icon, 18)}
        <span>${route.label}</span>
      </button>
    </li>
  `
  ).join('');

  navList.querySelectorAll('.nav-link').forEach((btn) => {
    btn.addEventListener('click', () => {
      navigate(btn.getAttribute('data-route'));
      closeMobileDrawer();
    });
  });
}

async function fetchProjectResults() {
  try {
    const res = await fetch('/api/results');
    if (!res.ok) return null;
    const data = await res.json();
    return data && data.results_available ? data : null;
  } catch (_err) {
    return null;
  }
}

function renderActivePage() {
  const viewport = document.getElementById('pageViewport');
  const route = ROUTES.find((r) => r.id === state.currentRoute) || ROUTES[0];
  const view = route.render({
    navigate,
    projectResults: state.projectResults,
  });

  viewport.innerHTML = view.html;
  applyStaggerAnimations(viewport);
  animateCountUps(viewport);
  animateChartElements(viewport);
  if (typeof view.mount === 'function') {
    view.mount(viewport);
  }
  window.scrollTo({ top: 0, behavior: 'auto' });
}

function navigate(routeId) {
  if (!ROUTES.some((r) => r.id === routeId)) return;
  state.currentRoute = routeId;
  if (window.location.hash !== `#${routeId}`) {
    window.location.hash = `#${routeId}`;
  }
  renderSidebarNav();
  renderActivePage();
}

function openMobileDrawer() {
  const sidebar = document.getElementById('sidebar');
  const backdrop = document.getElementById('sidebarBackdrop');
  const btn = document.getElementById('mobileMenuBtn');
  sidebar.classList.add('is-open');
  backdrop.hidden = false;
  btn.setAttribute('aria-expanded', 'true');
}

function closeMobileDrawer() {
  const sidebar = document.getElementById('sidebar');
  const backdrop = document.getElementById('sidebarBackdrop');
  const btn = document.getElementById('mobileMenuBtn');
  sidebar.classList.remove('is-open');
  backdrop.hidden = true;
  btn.setAttribute('aria-expanded', 'false');
}

async function init() {
  document.getElementById('brandLogo').innerHTML = icon('graduationCap', 22);
  document.getElementById('mobileBrandIcon').innerHTML = icon('graduationCap', 17);
  document.getElementById('mobileMenuBtn').innerHTML = icon('menu', 20);
  document.getElementById('themeIconLight').innerHTML = icon('sun', 14);
  document.getElementById('themeIconDark').innerHTML = icon('moon', 14);
  const ctaIcon = document.getElementById('sidebarCtaIcon');
  if (ctaIcon) ctaIcon.innerHTML = icon('arrowRight', 15);

  const quickPredictBtn = document.getElementById('sidebarQuickPredict');
  if (quickPredictBtn) {
    quickPredictBtn.addEventListener('click', () => {
      navigate('predict');
      closeMobileDrawer();
    });
  }

  state.theme = getInitialTheme();
  updateThemeUI();

  document.querySelectorAll('.theme-switch-btn[data-theme-value]').forEach((btn) => {
    btn.addEventListener('click', () => {
      setTheme(btn.getAttribute('data-theme-value'));
    });
  });

  const mobileThemeToggle = document.getElementById('mobileThemeToggle');
  if (mobileThemeToggle) {
    mobileThemeToggle.addEventListener('click', () => {
      setTheme(state.theme === 'dark' ? 'light' : 'dark');
    });
  }

  document.getElementById('mobileMenuBtn').addEventListener('click', () => {
    const sidebar = document.getElementById('sidebar');
    if (sidebar.classList.contains('is-open')) {
      closeMobileDrawer();
    } else {
      openMobileDrawer();
    }
  });

  document.getElementById('sidebarBackdrop').addEventListener('click', closeMobileDrawer);

  document.querySelector('.brand-lockup').addEventListener('click', (e) => {
    e.preventDefault();
    navigate('overview');
    closeMobileDrawer();
  });

  window.addEventListener('hashchange', () => {
    const next = getRouteFromHash();
    if (next !== state.currentRoute) {
      state.currentRoute = next;
      renderSidebarNav();
      renderActivePage();
    }
  });

  state.currentRoute = getRouteFromHash();
  renderSidebarNav();
  state.projectResults = await fetchProjectResults();
  renderActivePage();
}

init();
