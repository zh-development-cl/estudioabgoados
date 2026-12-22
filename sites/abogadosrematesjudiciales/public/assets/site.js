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

  /* ---------- la cifra de la portada cuenta hasta su valor ---------- */
  // El número real ya está en el HTML (buscadores, lectores de pantalla, sin JS);
  // la animación solo lo recorre desde cero cuando la portada aparece.
  const counters = [...document.querySelectorAll('.hero .count')];
  if (counters.length && !reduce) {
    const draw = (el, k) => { el.textContent = el.dataset.pre + Math.round(el.dataset.to * k).toLocaleString('es-CL'); };
    counters.forEach(el => draw(el, 0));
    const run = () => {
      const t0 = performance.now(), dur = 1800;
      const step = now => {
        const k = Math.min(1, (now - t0) / dur);
        counters.forEach(el => draw(el, 1 - Math.pow(1 - k, 4)));
        if (k < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    };
    // espera a que termine la animación de entrada y a que la franja de cifras aparezca
    const wait = () => (root.classList.contains('ready') ? setTimeout(run, 650) : setTimeout(wait, 80));
    wait();
  }

  /* ---------- encabezado y botón de WhatsApp ---------- */
  const head = document.querySelector('.site-head');
  const wa = document.querySelector('.wa');
  const onScroll = () => {
    const y = window.scrollY;
    // pasa a blanco apenas se baja, antes de que el texto de la portada llegue bajo el encabezado
    head.classList.toggle('scrolled', y > 16);
    if (wa) wa.classList.toggle('show', y > window.innerHeight * 0.6);
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // El botón flotante de WhatsApp se aparta en el contacto y en el pie: ahí ya hay
  // enlaces a WhatsApp y el botón tapaba el botón de enviar y los textos del pie.
  if (wa && 'IntersectionObserver' in window) {
    const near = new Set();
    const io = new IntersectionObserver(entries => {
      entries.forEach(e => (e.isIntersecting ? near.add(e.target) : near.delete(e.target)));
      wa.classList.toggle('away', near.size > 0);
    }, { rootMargin: '0px 0px -12% 0px' });
    document.querySelectorAll('#contacto, .site-foot').forEach(el => io.observe(el));
  }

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

  /* ---------- desplazamiento suave a las secciones ---------- */
  // El salto nativo del navegador es brusco en distancias largas. Este acelera y
  // frena, dura según la distancia y se detiene si la persona mueve la página.
  let scrollAnim = null;
  const stopScroll = () => { if (scrollAnim) { cancelAnimationFrame(scrollAnim); scrollAnim = null; } };
  const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const glideTo = el => {
    const offset = head.offsetHeight + 16;
    const target = () => Math.max(0, Math.min(el.getBoundingClientRect().top + window.scrollY - offset, document.documentElement.scrollHeight - window.innerHeight));
    const from = window.scrollY;
    const dist = Math.abs(target() - from);
    if (reduce || dist < 4) { window.scrollTo(0, target()); return; }
    const duration = Math.min(2000, Math.max(700, 500 + dist * 0.25));
    const t0 = performance.now();
    stopScroll();
    const step = now => {
      const k = Math.min(1, (now - t0) / duration);
      // el destino se recalcula en cada cuadro: las secciones cambian de alto al aparecer
      window.scrollTo(0, from + (target() - from) * ease(k));
      scrollAnim = k < 1 ? requestAnimationFrame(step) : null;
    };
    scrollAnim = requestAnimationFrame(step);
  };
  ['wheel', 'touchstart', 'keydown', 'mousedown'].forEach(ev => window.addEventListener(ev, stopScroll, { passive: true }));
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href*="#"]');
    if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
    const url = new URL(a.href, location.href);
    if (url.pathname !== location.pathname || url.origin !== location.origin || url.hash.length < 2) return;
    const el = document.getElementById(decodeURIComponent(url.hash.slice(1)));
    if (!el) return;
    e.preventDefault();
    history.pushState(null, '', url.hash);
    // desde el menú del teléfono: primero se cierra el menú y después se desliza
    if (a.closest('.mnav') && !reduce) setTimeout(() => glideTo(el), 320);
    else requestAnimationFrame(() => glideTo(el));
  });

  /* ---------- aparición al hacer scroll ---------- */
  const targets = document.querySelectorAll('.reveal, .steps');
  if ('IntersectionObserver' in window && !reduce) {
    const io = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (!e.isIntersecting) return;
        io.unobserve(e.target);
        // Si el bloque trae una foto que aún no carga, se espera a que esté lista
        // (máximo 1,2 s): si no, la animación descubre un cuadro vacío.
        const img = e.target.querySelector('img');
        const show = () => e.target.classList.add('in');
        if (!img || (img.complete && img.naturalWidth)) { show(); return; }
        img.loading = 'eager';
        let done = false;
        const go = () => { if (!done) { done = true; requestAnimationFrame(show); } };
        (img.decode ? img.decode() : Promise.reject()).then(go, () => img.addEventListener('load', go, { once: true }));
        setTimeout(go, 1200);
      });
    }, { rootMargin: '0px 0px -10% 0px', threshold: 0.06 });
    // las fotos empiezan a cargar bastante antes de llegar a ellas
    const pre = new IntersectionObserver(entries => entries.forEach(e => {
      if (e.isIntersecting) { e.target.querySelectorAll('img[loading="lazy"]').forEach(i => { i.loading = 'eager'; }); pre.unobserve(e.target); }
    }), { rootMargin: '900px 0px 900px 0px' });
    document.querySelectorAll('.photo, .who article, .band').forEach(t => pre.observe(t));
    targets.forEach(t => io.observe(t));
  } else {
    targets.forEach(t => t.classList.add('in'));
  }

  /* ---------- preguntas frecuentes: abrir y cerrar con suavidad ---------- */
  // <details> abre de golpe; aquí se anima la altura de la respuesta y se deja
  // abierta una sola pregunta a la vez.
  const faqs = [...document.querySelectorAll('.faq-list details')];
  const setOpen = (d, open) => {
    const ans = d.querySelector('.ans');
    if (reduce || !ans.animate) { d.open = open; return; }
    if (d._anim) d._anim.cancel();
    const start = d.open ? ans.offsetHeight : 0;
    if (open) d.open = true;
    const end = open ? ans.scrollHeight : 0;
    const a = ans.animate(
      [{ height: start + 'px', opacity: open ? 0 : 1 }, { height: end + 'px', opacity: open ? 1 : 0 }],
      { duration: open ? 520 : 380, easing: 'cubic-bezier(.16, 1, .3, 1)' });
    d._anim = a;
    a.onfinish = () => { d._anim = null; if (!open) d.open = false; };
  };
  faqs.forEach(d => d.querySelector('summary').addEventListener('click', e => {
    e.preventDefault();
    const open = !d.open || !!(d._anim && d._closing);
    d._closing = !open;
    if (open) faqs.forEach(o => { if (o !== d && o.open) { o._closing = true; setOpen(o, false); } });
    setOpen(d, open);
  }));

  /* ---------- franja de la cita: la foto se mueve un poco más lento que la página ---------- */
  const band = document.querySelector('.band');
  const bandImg = band && band.querySelector('.bg img');
  if (bandImg && !reduce) {
    let ticking = false;
    const par = () => {
      ticking = false;
      const r = band.getBoundingClientRect();
      if (r.bottom < 0 || r.top > window.innerHeight) return;
      const k = (r.top + r.height / 2 - window.innerHeight / 2) / window.innerHeight; // de -1 a 1 aprox.
      bandImg.style.setProperty('--par', (k * -42).toFixed(1) + 'px');
    };
    window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(par); } }, { passive: true });
    par();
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
