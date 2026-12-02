/* Abogados Remates Judiciales · comportamiento del sitio */
(() => {
  const root = document.documentElement;
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- animación de entrada ---------- */
  const intro = document.querySelector('.intro');
  const markReady = () => root.classList.add('ready');
  if (intro && root.classList.contains('play-intro')) {
    let done = false;
    const finish = () => {
      if (done) return; done = true;
      root.classList.add('intro-out');
      setTimeout(markReady, 250);
      setTimeout(() => { root.classList.remove('play-intro', 'intro-out'); intro.remove(); }, 1300);
    };
    try { sessionStorage.setItem('arj-intro', '1'); } catch (e) { /* sin almacenamiento: no pasa nada */ }
    const timer = setTimeout(finish, 2300);
    const skip = () => { clearTimeout(timer); finish(); };
    intro.addEventListener('click', skip);
    window.addEventListener('keydown', e => { if (e.key === 'Escape' || e.key === 'Enter' || e.key === ' ') skip(); }, { once: true });
  } else {
    requestAnimationFrame(markReady);
  }

  /* ---------- encabezado y botón de WhatsApp ---------- */
  const head = document.querySelector('.site-head');
  const wa = document.querySelector('.wa');
  const onScroll = () => {
    const y = window.scrollY;
    head.classList.toggle('scrolled', y > 60);
    if (wa) wa.classList.toggle('show', y > window.innerHeight * 0.6);
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------- menú del teléfono ---------- */
  const btn = document.querySelector('.menu-btn');
  const mnav = document.querySelector('.mnav');
  if (btn && mnav) {
    const toggle = open => {
      mnav.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', String(open));
      btn.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
      document.body.classList.toggle('lock', open);
    };
    btn.addEventListener('click', () => toggle(!mnav.classList.contains('open')));
    mnav.querySelectorAll('a').forEach(a => a.addEventListener('click', () => toggle(false)));
    window.addEventListener('keydown', e => { if (e.key === 'Escape') toggle(false); });
    window.matchMedia('(min-width: 1021px)').addEventListener('change', e => { if (e.matches) toggle(false); });
  }

  /* ---------- aparición al hacer scroll ---------- */
  const targets = document.querySelectorAll('.reveal, .steps');
  if ('IntersectionObserver' in window && !reduce) {
    const io = new IntersectionObserver(entries => {
      entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -10% 0px', threshold: 0.06 });
    targets.forEach(t => io.observe(t));
  } else {
    targets.forEach(t => t.classList.add('in'));
  }

  /* ---------- índice de la guía ---------- */
  const tocLinks = document.querySelectorAll('.toc a');
  if (tocLinks.length && 'IntersectionObserver' in window) {
    const map = new Map([...tocLinks].map(a => [a.getAttribute('href').slice(1), a]));
    const io2 = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (e.isIntersecting) { tocLinks.forEach(a => a.classList.remove('on')); const a = map.get(e.target.id); if (a) a.classList.add('on'); }
      });
    }, { rootMargin: '-20% 0px -70% 0px' });
    map.forEach((_, id) => { const el = document.getElementById(id); if (el) io2.observe(el); });
  }

  /* ---------- formulario de contacto ---------- */
  const form = document.querySelector('form.lead-form');
  if (form) {
    const msg = form.querySelector('.form-msg');
    const send = form.querySelector('button[type="submit"]');
    const show = (kind, text) => { msg.className = 'form-msg ' + kind; msg.textContent = text; };
    form.addEventListener('submit', async e => {
      e.preventDefault();
      if (!form.reportValidity()) return;
      const data = Object.fromEntries(new FormData(form).entries());
      data.pagina = location.pathname;
      send.disabled = true;
      show('', '');
      try {
        const res = await fetch(form.action, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
        const out = await res.json().catch(() => ({}));
        if (!res.ok || !out.ok) throw new Error(out.error || 'error');
        form.reset();
        show('ok', 'Recibimos su mensaje. Un abogado del equipo lo contactará a la brevedad.');
      } catch (err) {
        show('err', 'No pudimos enviar el mensaje. Escríbanos por WhatsApp o inténtelo de nuevo en unos minutos.');
      } finally {
        send.disabled = false;
      }
    });
  }
})();
