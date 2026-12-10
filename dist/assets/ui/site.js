(() => {
  const toggle = document.querySelector('.k-menu');
  const nav = document.getElementById('site-nav');
  function closeMenu() {
    nav.classList.remove('k-show');
    toggle.setAttribute('aria-expanded', 'false');
  }
  toggle.addEventListener('click', () => {
    const open = nav.classList.toggle('k-show');
    toggle.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && nav.classList.contains('k-show')) {
      closeMenu();
      toggle.focus();
    }
  });
  document.addEventListener('click', (event) => {
    if (!event.target.closest('.k-head')) closeMenu();
  });
  matchMedia('(min-width: 866px)').addEventListener('change', closeMenu);
  // Directory URLs on a web host also work when opening the ZIP's HTML locally.
  if (location.protocol === 'file:') {
    document.querySelectorAll('a[href]').forEach(link => {
      if (link.getAttribute('href').startsWith('#')) return;
      const url = new URL(link.href);
      if (url.protocol === 'file:' && url.pathname.endsWith('/')) {
        url.pathname += 'index.html';
        link.href = url.href;
      }
    });
  }
  // Older shared links used the homepage fragment to select a section.
  if (document.body.dataset.page === 'home') {
    const route = location.hash.slice(1).match(/^(research|publications|projects|people|facilities|news|join|about)(?:\/([a-z0-9-]+))?$/);
    if (route) {
      const section = route[1] === 'join' ? 'contact' : route[1];
      const detail = route[2] && ['projects', 'research', 'people'].includes(section) ? route[2] + '/' : '';
      const index = location.protocol === 'file:' ? 'index.html' : '';
      location.replace(new URL(section + '/' + detail + index, document.baseURI));
    }
  }
})();
