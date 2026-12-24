"""Self-contained vanilla JS controls for language, theme, font scale, and printing."""

from __future__ import annotations

import json
from typing import Final


def safe_json_for_script(payload: object) -> str:
    """Serialize data safely for direct embedding inside HTML <script> tags."""
    return json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")


SIM_SCRIPT_TEMPLATE: Final[str] = """
(function() {
  const I18N = __I18N_JSON__;
  const FONT_SCALES = ['sm', 'md', 'lg', 'xl'];
  const THEMES = ['light', 'dark', 'high-contrast'];
  const PREF_KEYS = { lang: 'sim_lang', theme: 'sim_theme', font: 'sim_font_scale' };

  function readPref(key) {
    try {
      return window.localStorage ? window.localStorage.getItem(key) : null;
    } catch (_) {
      return null;
    }
  }

  function writePref(key, value) {
    try {
      if (window.localStorage) window.localStorage.setItem(key, value);
    } catch (_) {
      /* Ignore storage errors in sandboxed file:// contexts. */
    }
  }

  const savedLang = readPref(PREF_KEYS.lang);
  let currentLang = savedLang && I18N[savedLang] ? savedLang : __INIT_LANG__;
  const savedFont = readPref(PREF_KEYS.font);
  let fontIdx = FONT_SCALES.indexOf(savedFont);
  if (fontIdx < 0) fontIdx = 1;

  function detectInitialTheme() {
    const savedTheme = readPref(PREF_KEYS.theme);
    if (savedTheme && THEMES.includes(savedTheme)) return savedTheme;
    try {
      if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
        return 'dark';
      }
    } catch (_) {
      /* Ignore matchMedia errors. */
    }
    return 'light';
  }

  function announce(msg) {
    const region = document.getElementById('a11y-live');
    if (region) region.textContent = msg;
  }

  function applyLang(lang, shouldAnnounce) {
    currentLang = I18N[lang] ? lang : 'en';
    document.documentElement.lang = currentLang;
    const dict = I18N[currentLang];
    if (dict.hero_title !== undefined) document.title = dict.hero_title;
    document.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      if (dict[key] !== undefined) el.textContent = dict[key];
    });
    const btnEn = document.getElementById('btn-lang-en');
    const btnEs = document.getElementById('btn-lang-es');
    btnEn.classList.toggle('active', currentLang === 'en');
    btnEs.classList.toggle('active', currentLang === 'es');
    btnEn.setAttribute('aria-pressed', String(currentLang === 'en'));
    btnEs.setAttribute('aria-pressed', String(currentLang === 'es'));
    if (shouldAnnounce) {
      writePref(PREF_KEYS.lang, currentLang);
      if (dict.announce_lang) announce(dict.announce_lang);
    }
  }

  function applyTheme(theme, shouldAnnounce) {
    const resolved = THEMES.includes(theme) ? theme : 'light';
    document.documentElement.setAttribute('data-theme', resolved);
    const map = { light: 'btn-theme-light', dark: 'btn-theme-dark', 'high-contrast': 'btn-theme-hc' };
    Object.keys(map).forEach(key => {
      const btn = document.getElementById(map[key]);
      const active = key === resolved;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
    });
    if (shouldAnnounce) {
      writePref(PREF_KEYS.theme, resolved);
      const dict = I18N[currentLang] || I18N.en;
      if (dict.announce_theme) announce(dict.announce_theme.replace('{theme}', resolved));
    }
  }

  function applyFont(delta, persist) {
    fontIdx = Math.max(0, Math.min(FONT_SCALES.length - 1, fontIdx + delta));
    const scale = FONT_SCALES[fontIdx];
    document.documentElement.setAttribute('data-font-scale', scale);
    if (persist) {
      writePref(PREF_KEYS.font, scale);
      const dict = I18N[currentLang] || I18N.en;
      if (dict.announce_font) announce(dict.announce_font.replace('{scale}', scale));
    }
  }

  const tooltip = document.getElementById('chart-tooltip');
  function hideTooltip() {
    if (tooltip) tooltip.hidden = true;
  }

  function showTooltip(el, announceText) {
    if (!tooltip) return;
    const text = el.getAttribute('data-tooltip');
    if (!text) return;
    tooltip.textContent = text;
    tooltip.hidden = false;
    const rect = el.getBoundingClientRect();
    const tipRect = tooltip.getBoundingClientRect();
    const vw = window.innerWidth || document.documentElement.clientWidth || 1024;
    let left = rect.left + rect.width / 2 - tipRect.width / 2;
    left = Math.max(8, Math.min(vw - tipRect.width - 8, left));
    let top = rect.top - tipRect.height - 10;
    if (top < 8) top = rect.bottom + 10;
    tooltip.style.left = left + 'px';
    tooltip.style.top = top + 'px';
    if (announceText) announce(text);
  }

  document.querySelectorAll('.chart-point').forEach(el => {
    el.addEventListener('mouseenter', () => showTooltip(el, false));
    el.addEventListener('focus', () => showTooltip(el, true));
    el.addEventListener('mouseleave', hideTooltip);
    el.addEventListener('blur', hideTooltip);
  });
  document.addEventListener('keydown', evt => {
    if (evt.key === 'Escape') hideTooltip();
  });
  window.addEventListener('scroll', hideTooltip, { passive: true });

  document.getElementById('btn-lang-en').addEventListener('click', () => applyLang('en', true));
  document.getElementById('btn-lang-es').addEventListener('click', () => applyLang('es', true));
  document.getElementById('btn-theme-light').addEventListener('click', () => applyTheme('light', true));
  document.getElementById('btn-theme-dark').addEventListener('click', () => applyTheme('dark', true));
  document.getElementById('btn-theme-hc').addEventListener('click', () => applyTheme('high-contrast', true));
  document.getElementById('btn-font-dec').addEventListener('click', () => applyFont(-1, true));
  document.getElementById('btn-font-inc').addEventListener('click', () => applyFont(1, true));
  document.getElementById('btn-print').addEventListener('click', () => window.print());

  applyLang(currentLang, false);
  applyTheme(detectInitialTheme(), false);
  applyFont(0, false);
})();
"""


def render_story_script(i18n_catalog: dict[str, dict[str, str]], initial_lang: str) -> str:
    """Return the inline JavaScript block wired to the serialized i18n dictionary."""
    return SIM_SCRIPT_TEMPLATE.replace("__I18N_JSON__", safe_json_for_script(i18n_catalog)).replace(
        "__INIT_LANG__", safe_json_for_script(initial_lang)
    )
