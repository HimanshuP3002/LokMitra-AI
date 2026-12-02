(() => {
  const sidebar = document.getElementById('main-sidebar');
  const scrim = document.querySelector('.mobile-scrim');
  const closeSidebar = () => { sidebar?.classList.remove('is-open'); scrim?.classList.remove('is-visible'); };
  document.querySelectorAll('[data-sidebar-open]').forEach(button => button.addEventListener('click', () => { sidebar?.classList.add('is-open'); scrim?.classList.add('is-visible'); }));
  document.querySelectorAll('[data-sidebar-close]').forEach(button => button.addEventListener('click', closeSidebar));
  document.querySelectorAll('[data-theme-toggle]').forEach(button => button.addEventListener('click', () => {
    const dark = document.documentElement.dataset.theme !== 'dark';
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    localStorage.setItem('lokmitra-theme', dark ? 'dark' : 'light');
    button.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
  }));
  const savedTheme = localStorage.getItem('lokmitra-theme');
  if (savedTheme) document.documentElement.dataset.theme = savedTheme;
  document.querySelectorAll('[data-toggle]').forEach(button => button.addEventListener('click', () => button.setAttribute('aria-checked', button.getAttribute('aria-checked') === 'true' ? 'false' : 'true')));
  document.querySelectorAll('[data-password-toggle]').forEach(button => button.addEventListener('click', () => {
    const input = document.getElementById(button.getAttribute('aria-controls'));
    if (!input) return;
    input.type = input.type === 'password' ? 'text' : 'password';
    button.textContent = input.type === 'password' ? 'Show' : 'Hide';
  }));
  document.querySelectorAll('[data-local-filter]').forEach(input => input.addEventListener('input', () => {
    const query = input.value.toLowerCase();
    document.querySelectorAll('[data-filter-row]').forEach(row => { row.hidden = !row.textContent.toLowerCase().includes(query); });
  }));
  document.querySelectorAll('[data-dismiss]').forEach(button => button.addEventListener('click', () => button.closest('[data-dismissible]')?.remove()));
  document.querySelectorAll('[data-current-year]').forEach(node => node.textContent = new Date().getFullYear());
  const landingMenu = document.querySelector('[data-landing-menu]');
  const landingNav = document.querySelector('.landing-nav');
  landingMenu?.addEventListener('click', () => {
    const isOpen = landingNav?.classList.toggle('is-open') ?? false;
    landingMenu.setAttribute('aria-expanded', String(isOpen));
  });
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = window.matchMedia('(pointer: fine)').matches;
  if (!reduceMotion && finePointer) {
    document.querySelectorAll('.screen-view .metric-card, .screen-view .auth-card, .screen-view .chat-window, .screen-view .recommendation').forEach(card => {
      card.addEventListener('pointermove', event => {
        const bounds = card.getBoundingClientRect();
        const x = (event.clientX - bounds.left) / bounds.width - 0.5;
        const y = (event.clientY - bounds.top) / bounds.height - 0.5;
        card.style.setProperty('--tilt-x', `${(-y * 3).toFixed(2)}deg`);
        card.style.setProperty('--tilt-y', `${(x * 3).toFixed(2)}deg`);
        card.classList.add('is-tilting');
      });
      card.addEventListener('pointerleave', () => {
        card.classList.remove('is-tilting');
        card.style.removeProperty('--tilt-x');
        card.style.removeProperty('--tilt-y');
      });
    });
  }
  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeSidebar(); });
})();
