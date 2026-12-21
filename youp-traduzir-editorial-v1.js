/* Tradutor editorial YOUP: reutiliza o seletor do Google, sem instâncias duplicadas. */
(() => {
  'use strict';
  if (!/^\/(?:materia|coluna)-[^/]+\.html$/i.test(location.pathname)) return;
  const menu = document.querySelector('#header-global .youp-editorial-lang');
  const wrapper = document.getElementById('youp-editorial-google');
  const widget = document.getElementById('google_translate_element');
  if (!menu || !wrapper || !widget || wrapper.dataset.initialized) return;
  wrapper.dataset.initialized = '1';
  const status = menu.querySelector('[role=status]');
  wrapper.append(widget);
  let timer;
  const problem = () => { status.hidden = false; status.textContent = 'Google Tradutor indisponível no momento.'; };
  const verify = () => {
    const control = widget.querySelector('select, a[aria-haspopup]');
    if (control || widget.childElementCount) {
      if (control) control.setAttribute('aria-label', 'Idioma da tradução');
      status.hidden = true;
      clearTimeout(timer);
      observer.disconnect();
      return true;
    }
    return false;
  };
  const observer = new MutationObserver(verify);
  observer.observe(widget, {childList:true, subtree:true});
  timer = setTimeout(problem, 10000);
  if (!verify() && window.google?.translate?.TranslateElement) {
    new google.translate.TranslateElement({pageLanguage:'pt', includedLanguages:'en,es,fr,de,it', autoDisplay:false}, widget.id);
  }
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && menu.open) { menu.open=false; menu.querySelector('summary').focus(); }
  });
})();
