/**
 * Grims Studio — inner pages (applications, about, studio, app details, 404).
 * Anime.js v4 (ES module), loaded after ./anime.esm.min.js.
 *
 * Each page gets:
 *   · a split-text hero reveal + a line-drawing underline
 *   · staggered section reveals on scroll (once, so reading is never undone)
 *   · a scroll-driven ambient background + cursor light
 *   · magnetic buttons and a fox that reacts to hover
 *   · the catalog filters, with an animated grid on every change
 *
 * Everything is created inside createScope; pagehide reverts the lot.
 */

import {
  animate,
  createAnimatable,
  createScope,
  createTimeline,
  onScroll,
  splitText,
  stagger,
  svg,
  utils,
} from './anime.esm.min.js';

const main = document.getElementById('main');

if (main) {
  const REDUCED = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const FINE_POINTER = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  const scopes = [];
  const observers = [];
  const cleanups = [];

  const $ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));
  const one = (sel, ctx = document) => ctx.querySelector(sel);

  function split(el, kind = 'words') {
    if (!el) return null;
    try {
      return splitText(el, kind === 'chars' ? { chars: true } : { words: { wrap: true } });
    } catch (err) {
      return null;
    }
  }

  function pieces(splitter, el, kind = 'words') {
    if (!splitter) return el;
    const list = kind === 'chars' ? splitter.chars : splitter.words;
    return list && list.length ? list : el;
  }

  /* ---------------------------------------------------------------------- */
  /* Hero                                                                    */
  /* ---------------------------------------------------------------------- */

  function hero() {
    const section = one('.page-hero');
    if (!section) return;

    const titleEl = one('.page-hero__title', section);
    const ledeEl = one('.page-hero__lede', section);
    const eyebrow = one('.eyebrow', section);
    const actions = one('.page-hero__actions', section);
    const fox = one('.page-hero__fox', section);
    const line = one('.page-hero__line path', section);

    const titleSplit = split(titleEl, 'words');
    const ledeSplit = split(ledeEl, 'words');

    const scope = createScope({ root: section }).add(() => {
      utils.set(eyebrow, { opacity: 0, y: 12 });
      utils.set(pieces(titleSplit, titleEl), { opacity: 0, y: '110%' });
      utils.set(pieces(ledeSplit, ledeEl), { opacity: 0, y: '110%' });
      utils.set(actions, { opacity: 0, y: 16 });
      utils.set(fox, { opacity: 0, x: 26, scale: 0.96 });

      const tl = createTimeline({ defaults: { ease: 'out(3)' }, delay: 60 });
      tl.add(eyebrow, { opacity: [0, 1], y: [12, 0], duration: 600 }, 0)
        .add(pieces(titleSplit, titleEl), {
          opacity: [0, 1], y: ['110%', '0%'], duration: 900, delay: stagger(45),
        }, 80)
        .add(pieces(ledeSplit, ledeEl), {
          opacity: [0, 1], y: ['110%', '0%'], duration: 760, delay: stagger(15),
        }, 330)
        .add(actions, { opacity: [0, 1], y: [16, 0], duration: 620 }, 520)
        .add(fox, { opacity: [0, 1], x: [26, 0], scale: [0.96, 1], duration: 1000 }, 180);

      if (line) {
        const drawable = svg.createDrawable(line);
        tl.add(drawable, { draw: ['0 0', '0 1'], duration: 1100, ease: 'inOut(2)' }, 420);
      }

      // The fox leans toward the cursor when you hover its panel.
      if (FINE_POINTER && fox) {
        const head = one('.fx-head', fox);
        const ear = one('.fx-ear-r', fox);
        if (head) {
          section.addEventListener('pointerenter', () => {
            animate(head, { rotate: 7, translateX: 4, duration: 600, ease: 'out(3)' });
            if (ear) animate(ear, { rotate: 8, duration: 500, ease: 'out(3)' });
          });
          section.addEventListener('pointerleave', () => {
            animate(head, { rotate: 0, translateX: 0, duration: 800, ease: 'out(3)' });
            if (ear) animate(ear, { rotate: 0, duration: 600, ease: 'out(3)' });
          });
        }
      }

      return () => tl.revert();
    });

    scopes.push(scope);
  }

  /* ---------------------------------------------------------------------- */
  /* Section reveals                                                         */
  /* ---------------------------------------------------------------------- */

  function groupTargets(block) {
    const items = [];
    const wrap = block.querySelector(':scope > .wrap') || block;
    Array.from(wrap.children).forEach((el) => {
      if (el.matches('.fox-corner, .section-head .count-pill')) return;
      if (el.matches('.grid')) {
        items.push(...el.querySelectorAll('.project-card'));
      } else if (el.matches('.two-col')) {
        items.push(...el.querySelectorAll('.mini'));
      } else if (el.matches('.controls')) {
        items.push(...el.querySelectorAll('.search-wrap, .filter-row, .clear-btn'));
      } else if (el.matches('.plat-row')) {
        items.push(...el.querySelectorAll('.plat'));
      } else {
        items.push(el);
      }
    });
    return items;
  }

  function reveals() {
    if (!('IntersectionObserver' in window)) return;

    const groups = [];
    $('.block').forEach((block) => {
      const items = groupTargets(block);
      if (!items.length) return;
      items.forEach((el) => utils.set(el, { opacity: 0, y: 22 }));
      groups.push({ block, items });
    });

    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const group = groups.find((g) => g.block === entry.target);
        io.unobserve(entry.target);
        if (!group) return;
        const tl = createTimeline({ defaults: { ease: 'out(3)' } });
        tl.add(group.items, {
          opacity: [0, 1],
          y: [22, 0],
          duration: 720,
          delay: stagger(70),
        });
        cleanups.push(() => tl.revert());
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -6% 0px' });

    groups.forEach((g) => io.observe(g.block));
    cleanups.push(() => io.disconnect());
  }

  /* ---------------------------------------------------------------------- */
  /* Ambient background                                                      */
  /* ---------------------------------------------------------------------- */

  function background() {
    const bg = one('.page-bg');
    if (!bg) return;

    const scope = createScope({ root: bg }).add(() => {
      const tl = createTimeline({
        defaults: { ease: 'linear' },
        autoplay: onScroll({
          target: document.body,
          enter: 'top top',
          leave: 'bottom bottom',
          sync: true,
        }),
      });
      tl.add(one('.orb--a', bg), { x: ['-4%', '8%'], y: ['-5%', '9%'], scale: [0.9, 1.15], duration: 1000 }, 0);
      tl.add(one('.orb--b', bg), { x: ['5%', '-7%'], y: ['4%', '-6%'], scale: [1.1, 0.92], duration: 1000 }, 0);
      tl.add(one('.orb--c', bg), { x: ['-3%', '5%'], y: ['6%', '-8%'], opacity: [0.35, 0.7], duration: 1000 }, 0);
      tl.add(one('.page-bg__grid', bg), { rotate: [-1.2, 1.2], scale: [1, 1.06], duration: 1000 }, 0);

      if (FINE_POINTER) {
        let frame = 0;
        let px = 50;
        let py = 50;
        const onMove = (e) => {
          px = (e.clientX / window.innerWidth) * 100;
          py = (e.clientY / window.innerHeight) * 100;
          if (frame) return;
          frame = requestAnimationFrame(() => {
            frame = 0;
            bg.style.setProperty('--glow-x', `${px}%`);
            bg.style.setProperty('--glow-y', `${py}%`);
          });
        };
        window.addEventListener('pointermove', onMove, { passive: true });
        cleanups.push(() => {
          window.removeEventListener('pointermove', onMove);
          if (frame) cancelAnimationFrame(frame);
        });
      }

      return () => tl.revert();
    });

    scopes.push(scope);
  }

  /* ---------------------------------------------------------------------- */
  /* Magnetic buttons + fox affordances                                      */
  /* ---------------------------------------------------------------------- */

  function magnets() {
    if (!FINE_POINTER) return;
    $('.btn').forEach((btn) => {
      const mag = createAnimatable(btn, { x: 0, y: 0, duration: 420, ease: 'out(3)' });
      btn.addEventListener('pointermove', (e) => {
        const r = btn.getBoundingClientRect();
        mag.x((e.clientX - r.left - r.width / 2) * 0.18);
        mag.y((e.clientY - r.top - r.height / 2) * 0.3);
      });
      btn.addEventListener('pointerleave', () => {
        mag.x(0);
        mag.y(0);
      });
    });

    const back = one('.back-fox');
    if (back) {
      const glyph = one('svg', back);
      back.addEventListener('pointerenter', () => {
        if (glyph) animate(glyph, { rotate: [0, -10, 8, 0], scale: [1, 1.08, 1], duration: 700, ease: 'inOut(2)' });
      });
    }
  }

  /* ---------------------------------------------------------------------- */
  /* Catalog filters (unchanged behaviour, animated results)                 */
  /* ---------------------------------------------------------------------- */

  function filters() {
    const search = one('#app-search');
    const buttons = $('.filter-btn');
    const cards = $('.project-card');
    if (!cards.length) return;

    const empty = one('#no-results');
    const count = one('#result-count');
    const clear = one('#clear-filters');
    let activeCategory = 'all';
    let activeStatus = 'all';
    let firstRun = true;

    function apply() {
      const q = (search ? search.value : '').trim().toLowerCase();
      let visible = 0;
      const shown = [];
      cards.forEach((card) => {
        const hay = (card.dataset.search || '').toLowerCase();
        const cat = card.dataset.category || '';
        const st = card.dataset.status || '';
        const show = (!q || hay.includes(q))
          && (activeCategory === 'all' || cat === activeCategory)
          && (activeStatus === 'all' || st === activeStatus);
        card.hidden = !show;
        if (show) {
          visible += 1;
          shown.push(card);
        }
      });
      if (empty) empty.classList.toggle('show', visible === 0);
      if (count) count.textContent = `${visible} of ${cards.length} shown`;

      if (!REDUCED && !firstRun && shown.length) {
        animate(shown, {
          opacity: [0, 1],
          y: [12, 0],
          scale: [0.985, 1],
          duration: 460,
          delay: stagger(26),
          ease: 'out(3)',
        });
      }
      firstRun = false;
    }

    buttons.forEach((btn) => {
      btn.addEventListener('click', () => {
        const f = btn.dataset.filter || 'all';
        if (f.startsWith('cat:')) activeCategory = f.slice(4) || 'all';
        else if (f.startsWith('status:')) activeStatus = f.slice(7) || 'all';
        else { activeCategory = 'all'; activeStatus = 'all'; }
        buttons.forEach((b) => b.setAttribute('aria-pressed', String(b === btn)));
        apply();
      });
    });

    if (search) search.addEventListener('input', apply);
    if (clear) {
      clear.addEventListener('click', () => {
        if (search) search.value = '';
        activeCategory = 'all';
        activeStatus = 'all';
        buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.filter === 'all')));
        apply();
        if (search) search.focus();
      });
    }

    apply();
  }

  /* ---------------------------------------------------------------------- */
  /* Boot + teardown                                                         */
  /* ---------------------------------------------------------------------- */

  function boot() {
    // The year in the footer is always useful, even with reduced motion.
    $('.footer .quiet').forEach((el) => {
      el.textContent = `© ${new Date().getFullYear()} Grims Studio · Static site`;
    });

    filters();

    if (REDUCED) return;

    hero();
    reveals();
    background();
    magnets();

    window.addEventListener('pagehide', (event) => {
      if (event.persisted) return;
      scopes.forEach((scope) => scope.revert());
      observers.forEach((observer) => observer.revert());
      cleanups.forEach((fn) => fn());
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot, { once: true });
  } else {
    boot();
  }
}
