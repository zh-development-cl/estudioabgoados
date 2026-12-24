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
      setTimeout(markReady, 200);
      setTimeout(() => { root.classList.remove('play-intro', 'intro-out'); intro.remove(); }, 750);
    };
    try { sessionStorage.setItem('arj-intro', '1'); } catch (e) { /* sin almacenamiento: no pasa nada */ }
    const timer = setTimeout(finish, 2300);
    const skip = () => { clearTimeout(timer); finish(); };
    intro.addEventListener('click', skip);
    window.addEventListener('keydown', e => { if (e.key === 'Escape' || e.key === 'Enter' || e.key === ' ') skip(); }, { once: true });
  } else {
    requestAnimationFrame(markReady);
  }

  const clamp = v => Math.max(0, Math.min(1, v));
  const inOut = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  // un solo «scroll» por cuadro para todo lo que sigue el avance de la página
  const onFrame = [];
  let queued = false;
  const tick = () => { queued = false; onFrame.forEach(f => f()); };
  const queue = () => { if (!queued) { queued = true; requestAnimationFrame(tick); } };
  window.addEventListener('scroll', queue, { passive: true });
  window.addEventListener('resize', queue, { passive: true });

  /* ---------- la figura: un «1» que se transforma en Chile ---------- */
  // El HTML trae el mapa terminado. Cada región guarda en data-one su franja del «1»;
  // aquí se emparejan los dos contornos y se pasa de uno a otro, de norte a sur.
  const hero = document.querySelector('.hero');
  const fig = document.querySelector('.fig');
  if (hero && fig) {
    const N = 72;
    const pts = d => d.slice(1, -1).split('L').map(s => s.split(' ').map(Number));
    const area = r => r.reduce((s, p, i) => { const q = r[(i + 1) % r.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0);
    const sample = ring => {                       // N puntos a distancias iguales por el contorno
      const r = area(ring) < 0 ? ring.slice().reverse() : ring;
      const len = r.map((p, i) => { const q = r[(i + 1) % r.length]; return Math.hypot(q[0] - p[0], q[1] - p[1]); });
      const total = len.reduce((a, b) => a + b, 0), out = [];
      let i = 0, acc = 0;
      for (let n = 0; n < N; n++) {
        const at = total * n / N;
        while (acc + len[i] < at) acc += len[i++];
        const k = len[i] ? (at - acc) / len[i] : 0, p = r[i], q = r[(i + 1) % r.length];
        out.push([p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]);
      }
      return out;
    };
    const unit = r => {                            // contorno llevado a un cuadrado de 1×1, para comparar formas
      const xs = r.map(p => p[0]), ys = r.map(p => p[1]);
      const x = Math.min(...xs), y = Math.min(...ys), w = Math.max(...xs) - x || 1, h = Math.max(...ys) - y || 1;
      return r.map(p => [(p[0] - x) / w, (p[1] - y) / h]);
    };
    const regs = [...fig.querySelectorAll('path[data-one]')].map(el => {
      const end = el.getAttribute('d'), one = el.dataset.one;
      const a = sample(pts(one)), b0 = sample(pts(end)), ua = unit(a), ub = unit(b0);
      let best = 0, min = Infinity;                // giro que menos retuerce la forma
      for (let s = 0; s < N; s += 2) {
        let sum = 0;
        for (let n = 0; n < N; n += 3) { const q = ub[(n + s) % N]; sum += (ua[n][0] - q[0]) ** 2 + (ua[n][1] - q[1]) ** 2; }
        if (sum < min) { min = sum; best = s; }
      }
      return { el, one, end, a, b: a.map((_, n) => b0[(n + best) % N]), n: el.dataset.n, y: +el.dataset.y };
    });
    const tag = fig.querySelector('.fig-tag');
    const DUR = 1700, LAG = 0.42;
    let prog = 1, goal = 1, last = 0, raf = 0;
    const draw = () => regs.forEach((r, i) => {
      const k = inOut(clamp((prog - LAG * i / 15) / (1 - LAG)));
      if (r.k === k) return;
      r.k = k;
      r.el.setAttribute('d', k === 0 ? r.one : k === 1 ? r.end
        : 'M' + r.a.map((p, n) => (p[0] + (r.b[n][0] - p[0]) * k).toFixed(1) + ' ' + (p[1] + (r.b[n][1] - p[1]) * k).toFixed(1)).join('L') + 'Z');
    });
    const step = now => {
      const dt = (now - last) / DUR; last = now;
      prog = goal > prog ? Math.min(goal, prog + dt) : Math.max(goal, prog - dt);
      draw();
      raf = prog === goal ? 0 : requestAnimationFrame(step);
      hero.classList.toggle('whole', prog === 1);
      if (!raf && goal === 1) sweep();
    };
    const set = to => {
      goal = to; stopSweep();
      hero.dataset.fig = to ? 'chile' : 'one';
      if (!to) hero.classList.remove('whole');
      if (reduce) { prog = to; draw(); hero.classList.toggle('whole', !!to); return; }
      if (!raf) { last = performance.now(); raf = requestAnimationFrame(step); }
    };
    const light = r => {
      regs.forEach(x => x.el.classList.toggle('lit', x === r));
      tag.classList.toggle('on', !!r);
      if (r) { tag.textContent = r.n; tag.style.top = r.y + '%'; }
    };
    // al terminar, recorre el país una vez nombrando cada región
    let timer = 0;
    const stopSweep = () => { clearTimeout(timer); timer = 0; light(null); };
    const sweep = (i = 0) => { if (i > 15) { stopSweep(); return; } light(regs[i]); timer = setTimeout(sweep, 150, i + 1); };

    if (reduce) { hero.dataset.fig = 'chile'; hero.classList.add('whole'); }
    else {
      prog = goal = 0; hero.dataset.fig = 'one'; draw();
      const wait = () => (root.classList.contains('ready') ? setTimeout(() => set(1), 2500) : setTimeout(wait, 80));
      wait();
    }
    fig.addEventListener('click', () => { if (root.classList.contains('ready')) set(goal ? 0 : 1); });
    if (window.matchMedia('(hover: hover)').matches) {
      // basta con pasar a la altura de la región: el país es angosto para apuntarle justo
      fig.addEventListener('pointermove', e => {
        if (prog !== 1) return;
        const b = fig.getBoundingClientRect(), y = (e.clientY - b.top) / b.height * 100;
        clearTimeout(timer); timer = 0;
        light(regs.reduce((m, r) => (Math.abs(r.y - y) < Math.abs(m.y - y) ? r : m)));
      });
      fig.addEventListener('pointerleave', () => { if (prog === 1) stopSweep(); });
    }
  }

  /* ---------- cifras: cada dígito rueda en su propio carril y frenan de izquierda a derecha ---------- */
  // El número real queda en el HTML para buscadores y lectores de pantalla. Cada dígito
  // ocupa desde el principio su ancho final, así nada se corre de lugar, y solo se mueve
  // con «transform»: lo anima el navegador fuera del hilo principal, fluido en el teléfono.
  const figures = [...document.querySelectorAll('.num')];
  if (figures.length && !reduce && 'IntersectionObserver' in window && Element.prototype.animate) {
    const span = (cls, text) => { const s = document.createElement('span'); s.className = cls; if (text !== undefined) s.textContent = text; return s; };
    const build = num => {
      const el = num.querySelector('.count'), value = el.textContent;
      const odo = span('odo'), reels = [];
      odo.setAttribute('aria-hidden', 'true');
      [...value].forEach(ch => {
        const cell = span('cell');
        cell.append(span('ghost', ch));
        const reel = span('reel');
        if (/\d/.test(ch)) {
          const d = +ch, i = reels.length, len = i ? 3 + i : Math.min(d, 2);
          reel.append(span('', '\u00a0'));
          for (let k = len - 1; k >= 0; k--) reel.append(span('', String((d - k + 20) % 10)));
          reels.push({ reel, len, i });
        } else {
          reel.append(span('', '\u00a0'), span('', ch));
          reels.push({ reel, len: 1, i: Math.max(0, reels.length - 0.5), dot: true });
        }
        cell.append(reel); odo.append(cell);
      });
      el.classList.add('sr');
      el.after(odo);
      return () => {
        const big = num.classList.contains('big');
        const runs = reels.map(r => {
          const a = r.reel.animate(
            [{ transform: 'translate3d(0,0,0)' }, { transform: `translate3d(0,${-r.len}em,0)` }],
            { duration: (big ? 2000 : 1700) + r.i * 240, delay: r.i * 90, easing: 'cubic-bezier(.26,.1,.05,1)', fill: 'both' });
          // al detenerse queda solo el dígito final, sin el resto de la cinta
          a.onfinish = () => { while (r.reel.children.length > 1) r.reel.firstChild.remove(); a.cancel(); };
          return a.finished;
        });
        num.classList.add('go');
        return runs;
      };
    };
    const starts = new Map(figures.map(n => [n, build(n)]));
    const io = new IntersectionObserver(entries => entries.forEach(e => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      starts.get(e.target)();
    }), { rootMargin: '0px 0px -12% 0px', threshold: 0.4 });
    figures.forEach(n => io.observe(n));
  } else {
    figures.forEach(n => n.classList.add('go'));
  }

  /* ---------- la línea del recorrido avanza con la página ---------- */
  const path = document.querySelector('.path');
  if (path && !reduce) {
    onFrame.push(() => {
      const r = path.getBoundingClientRect();
      path.style.setProperty('--p', clamp((window.innerHeight * 0.62 - r.top) / r.height).toFixed(4));
    });
  }

  /* ---------- cobertura: el país se recorre de norte a sur al bajar ---------- */
  const cov = document.querySelector('.cov');
  if (cov) {
    const items = [...cov.querySelectorAll('[data-r]')];
    let cur = -2, held = -1;
    const mark = i => {
      if (i === cur) return;
      cur = i;
      items.forEach(el => { const n = +el.dataset.r; el.classList.toggle('seen', n <= i); el.classList.toggle('now', n === i); });
    };
    const at = () => {
      if (held >= 0) return held;
      const r = cov.getBoundingClientRect(), vh = window.innerHeight;
      return Math.min(15, Math.floor((vh * 0.6 - r.top) / r.height * 16));   // -1: todavía no llega
    };
    if (reduce) mark(15); else onFrame.push(() => mark(Math.max(-1, at())));
    if (window.matchMedia('(hover: hover)').matches && !reduce) {
      cov.addEventListener('pointerover', e => { const el = e.target.closest('[data-r]'); if (el) { held = +el.dataset.r; mark(held); } });
      cov.addEventListener('pointerleave', () => { held = -1; mark(Math.max(-1, at())); });
    }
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
  onFrame.push(onScroll);
  tick();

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
      window.scrollTo(0, from + (target() - from) * inOut(k));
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
  const targets = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !reduce) {
    const io = new IntersectionObserver(entries => entries.forEach(e => {
      if (e.isIntersecting) { io.unobserve(e.target); e.target.classList.add('in'); }
    }), { rootMargin: '0px 0px -9% 0px' });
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
