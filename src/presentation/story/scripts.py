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

  function applyLang(lang) {
    currentLang = I18N[lang] ? lang : 'en';
    document.documentElement.lang = currentLang;
    const dict = I18N[currentLang];
    document.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      if (dict[key] !== undefined) el.textContent = dict[key];
    });
    document.getElementById('btn-lang-en').classList.toggle('active', currentLang === 'en');
    document.getElementById('btn-lang-es').classList.toggle('active', currentLang === 'es');
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    document.getElementById('btn-theme-light').classList.toggle('active', theme === 'light');
    document.getElementById('btn-theme-dark').classList.toggle('active', theme === 'dark');
    document.getElementById('btn-theme-hc').classList.toggle('active', theme === 'high-contrast');
  }

  function applyFont(delta) {
    fontIdx = Math.max(0, Math.min(FONT_SCALES.length - 1, fontIdx + delta));
    document.documentElement.setAttribute('data-font-scale', FONT_SCALES[fontIdx]);
  }

  document.getElementById('btn-lang-en').addEventListener('click', () => applyLang('en'));
  document.getElementById('btn-lang-es').addEventListener('click', () => applyLang('es'));
  document.getElementById('btn-theme-light').addEventListener('click', () => applyTheme('light'));
  document.getElementById('btn-theme-dark').addEventListener('click', () => applyTheme('dark'));
  document.getElementById('btn-theme-hc').addEventListener('click', () => applyTheme('high-contrast'));
  document.getElementById('btn-font-dec').addEventListener('click', () => applyFont(-1));
  document.getElementById('btn-font-inc').addEventListener('click', () => applyFont(1));
  document.getElementById('btn-print').addEventListener('click', () => window.print());

  applyLang(currentLang);
  applyTheme('light');
  document.documentElement.setAttribute('data-font-scale', FONT_SCALES[fontIdx]);
})();
"""


def render_story_script(i18n_catalog: dict[str, dict[str, str]], initial_lang: str) -> str:
    """Return the inline JavaScript block wired to the serialized i18n dictionary."""
    return SIM_SCRIPT_TEMPLATE.replace("__I18N_JSON__", safe_json_for_script(i18n_catalog)).replace(
        "__INIT_LANG__", safe_json_for_script(initial_lang)
    )
