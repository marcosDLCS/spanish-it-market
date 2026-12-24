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
  let currentLang = __INIT_LANG__;
  let fontIdx = 1;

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
    if (shouldAnnounce && dict.announce_lang) announce(dict.announce_lang);
  }

  function applyTheme(theme, shouldAnnounce) {
    document.documentElement.setAttribute('data-theme', theme);
    const map = { light: 'btn-theme-light', dark: 'btn-theme-dark', 'high-contrast': 'btn-theme-hc' };
    Object.keys(map).forEach(key => {
      const btn = document.getElementById(map[key]);
      const active = key === theme;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', String(active));
    });
    const dict = I18N[currentLang] || I18N.en;
    if (shouldAnnounce && dict.announce_theme) {
      announce(dict.announce_theme.replace('{theme}', theme));
    }
  }

  function applyFont(delta) {
    fontIdx = Math.max(0, Math.min(FONT_SCALES.length - 1, fontIdx + delta));
    const scale = FONT_SCALES[fontIdx];
    document.documentElement.setAttribute('data-font-scale', scale);
    const dict = I18N[currentLang] || I18N.en;
    if (dict.announce_font) announce(dict.announce_font.replace('{scale}', scale));
  }

  document.getElementById('btn-lang-en').addEventListener('click', () => applyLang('en', true));
  document.getElementById('btn-lang-es').addEventListener('click', () => applyLang('es', true));
  document.getElementById('btn-theme-light').addEventListener('click', () => applyTheme('light', true));
  document.getElementById('btn-theme-dark').addEventListener('click', () => applyTheme('dark', true));
  document.getElementById('btn-theme-hc').addEventListener('click', () => applyTheme('high-contrast', true));
  document.getElementById('btn-font-dec').addEventListener('click', () => applyFont(-1));
  document.getElementById('btn-font-inc').addEventListener('click', () => applyFont(1));
  document.getElementById('btn-print').addEventListener('click', () => window.print());

  applyLang(currentLang, false);
  applyTheme('light', false);
  document.documentElement.setAttribute('data-font-scale', FONT_SCALES[fontIdx]);
})();
"""


def render_story_script(i18n_catalog: dict[str, dict[str, str]], initial_lang: str) -> str:
    """Return the inline JavaScript block wired to the serialized i18n dictionary."""
    return SIM_SCRIPT_TEMPLATE.replace("__I18N_JSON__", safe_json_for_script(i18n_catalog)).replace(
        "__INIT_LANG__", safe_json_for_script(initial_lang)
    )
