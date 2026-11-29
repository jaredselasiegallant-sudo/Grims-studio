/**
 * Grims Studio — the story engine (home page).
 * Anime.js v4 (ES module). No dependencies beyond ./anime.esm.min.js.
 *
 * What happens here
 *   1. The hero is pinned for 170vh. One scroll-synced timeline (onScroll
 *      sync:true) scrubs Kit from asleep to awake to stretching. Scroll back
 *      and the whole performance plays in reverse — he goes back to sleep.
 *   2. Every later chapter has two scroll observers:
 *        · a scrubbed reveal for the copy, art and fox (forward + reverse)
 *        · a background drift that runs for the whole chapter
 *   3. Anime.js features in use: splitText + stagger, svg.createDrawable,
 *      svg.morphTo, svg.createMotionPath, createTimeline, createScope,
 *      createAnimatable (magnetic buttons + hover tilt).
 *   4. Everything is created inside createScope, so `scope.revert()` on
 *      pagehide tears the whole page down cleanly.
 *
 * Tuning guide (top of each block)
 *   HERO_*     : where in the hero scroll each beat happens (0..1)
 *   REVEAL_*   : when a chapter's copy starts/finishes appearing
 *   IDLE_*     : the resting blink + tail sway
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

const root = document.querySelector('.story-page');

if (root) {
  const REDUCED = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const FINE_POINTER = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  // Hero beat map (progress through the 170vh pinned hero).
  const HERO_EYES = 0.30;   // eyes open
  const HERO_STRETCH = 0.58; // the big stretch
  const HERO_AWAKE = 0.78;  // settled, looking toward chapter one

  // Chapter reveal window: starts when the chapter top is 84% down the
  // viewport, finishes when it reaches 30%. Tweak both to taste.
  const REVEAL_ENTER = 'top 84%';
  const REVEAL_LEAVE = 'top 30%';

  const scopes = [];
  const observers = [];
  const cleanups = [];

  const $ = (sel, ctx = root) => Array.from(ctx.querySelectorAll(sel));
  const one = (sel, ctx = root) => ctx.querySelector(sel);

  /* ---------------------------------------------------------------------- */
  /* helpers                                                                 */
  /* ---------------------------------------------------------------------- */

  // splitText is the playful bit; if a browser can't do it, animate the whole
  // element instead so nothing is ever invisible.
  function split(el, kind = 'words') {
    if (!el) return null;
    try {
      return splitText(el, kind === 'chars' ? { chars: true } : { words: { wrap: true } });
    } catch (err) {
      return null;
    }
  }

  // The targets to animate for a split element, or the element itself.
  function pieces(splitter, el, kind = 'words') {
    if (!splitter) return el;
    const list = kind === 'chars' ? splitter.chars : splitter.words;
    return list && list.length ? list : el;
  }

  function isVisible(el) {
    return !!(el && el.getClientRects().length);
  }

  /* ---------------------------------------------------------------------- */
  /* reduced motion: one calm, fully readable frame                          */
  /* ---------------------------------------------------------------------- */

  function staticFrame() {
    const heroStage = one('.chapter--hero .fox-stage');
    if (heroStage) heroStage.classList.remove('fox--sleeping');
    utils.set($('.zzz'), { display: 'none' });
    utils.set($('.fx-eyes'), { opacity: 1, scaleY: 1 });
    utils.set($('.fx-squint'), { opacity: 0 });
    utils.set($('.plane'), { opacity: 1 });
  }

  /* ---------------------------------------------------------------------- */
  /* 1. HERO — the fox wakes as you scroll                                   */
  /* ---------------------------------------------------------------------- */

  function hero() {
    const chapter = one('.chapter--hero');
    if (!chapter) return;

    const stage = one('.fox-stage', chapter);
    const sceneFar = one('.scene--far', chapter);
    const sceneGlow = one('.scene--glow', chapter);
    const sceneNear = one('.scene--near', chapter);

    const titleSplit = split(one('.chapter-title', chapter), 'words');
    const pitchSplit = split(one('.pitch', chapter), 'words');

    const scope = createScope({ root: chapter }).add(() => {
      /* ---- entrance: the quiet world fades in (once, on load) ---------- */
      const eyebrow = one('.eyebrow', chapter);
      const lede = one('.lede', chapter);
      const cta = one('.lead-btn', chapter);
      const hint = one('.scroll-hint', chapter);
      const orbit = one('.hero-orbit', chapter);

      utils.set(eyebrow, { opacity: 0, y: 14 });
      utils.set(pieces(titleSplit, one('.chapter-title', chapter)), { opacity: 0, y: '110%' });
      utils.set(pieces(pitchSplit, one('.pitch', chapter)), { opacity: 0, y: '110%' });
      utils.set(lede, { opacity: 0, y: 16 });
      utils.set(cta, { opacity: 0, y: 18 });
      utils.set(hint, { opacity: 0 });
      utils.set(orbit, { opacity: 0, scale: 0.94 });

      const intro = createTimeline({ defaults: { ease: 'out(3)' }, delay: 80 });
      intro
        .add(orbit, { opacity: [0, 0.55], scale: [0.94, 1], duration: 1600 }, 0)
        .add(eyebrow, { opacity: [0, 1], y: [14, 0], duration: 700 }, 100)
        .add(pieces(titleSplit, one('.chapter-title', chapter)), {
          opacity: [0, 1], y: ['110%', '0%'], duration: 950, delay: stagger(55),
        }, 180)
        .add(pieces(pitchSplit, one('.pitch', chapter)), {
          opacity: [0, 1], y: ['110%', '0%'], duration: 800, delay: stagger(16),
        }, 420)
        .add(lede, { opacity: [0, 1], y: [16, 0], duration: 700 }, 640)
        .add(cta, { opacity: [0, 1], y: [18, 0], duration: 700 }, 760)
        .add(hint, { opacity: [0, 0.7], duration: 700 }, 900);

      /* ---- the scrubbed performance ----------------------------------- */
      const scrub = createTimeline({
        defaults: { ease: 'linear' },
        autoplay: onScroll({
          target: chapter,
          enter: 'top top',
          leave: 'bottom bottom',
          sync: true,
        }),
        onUpdate: (self) => {
          // Keep CSS in sync without fighting the inline transforms.
          if (stage) {
            stage.classList.toggle('fox--sleeping', self.progress < HERO_EYES * 0.75);
            stage.classList.toggle('fox--awake', self.progress > HERO_AWAKE);
          }
        },
      });

      // Sleep: a slow breath (progress 0 → 1 across the hero).
      scrub.add(one('.fx-body', chapter), {
        scaleY: [0.985, 1.005, 1.045, 1.0],
        duration: 1000,
        ease: 'inOut(2)',
      }, 0);

      // Ears: one twitch, then perk.
      scrub.add(one('.fx-ear-l', chapter), {
        rotate: [-16, -24, -10, 6, 9],
        duration: 1000,
        ease: 'inOut(2)',
      }, 0);
      scrub.add(one('.fx-ear-r', chapter), {
        rotate: [-16, -12, -20, 4, 7],
        duration: 1000,
        ease: 'inOut(2)',
      }, 0);

      // Head: lifts, then turns toward the next chapter.
      scrub.add(one('.fx-head', chapter), {
        rotate: [-6, -7, -2, 4, 9, 7],
        translateY: [8, 7, 0, -8, -2, 0],
        duration: 1000,
        ease: 'inOut(2)',
      }, 0);

      // Tail: still, then a curious sweep.
      scrub.add(one('.fx-tail', chapter), {
        rotate: [8, 9, 0, -14, 10, 5],
        duration: 1000,
        ease: 'inOut(2)',
      }, 0);

      // Paws: the stretch.
      scrub.add(one('.fx-paws', chapter), {
        translateY: [0, 0, 0, 14, 0, 0],
        duration: 1000,
        ease: 'inOut(2)',
      }, 0);

      // Eyes: closed (squint visible) → open.
      scrub.add(one('.fx-eyes', chapter), {
        opacity: [0, 0, 1, 1],
        scaleY: [1, 1, 1, 1],
        duration: 1000,
        ease: 'inOut(2)',
      }, 0);
      scrub.add(one('.fx-squint', chapter), {
        opacity: [1, 1, 0, 0],
        duration: 1000,
        ease: 'inOut(2)',
      }, 0);
      scrub.add(one('.fx-pupil', chapter), {
        scale: [0.55, 0.55, 1, 1],
        duration: 1000,
        ease: 'out(3)',
      }, 0);

      // The z's drift off as he wakes.
      scrub.add($('.zzz span', chapter), {
        opacity: [0.9, 0.9, 0, 0],
        translateY: [0, -6, -34, -40],
        translateX: [0, 4, 14, 18],
        scale: [1, 1.1, 1.5, 1.6],
        duration: 1000,
        delay: stagger(30),
        ease: 'out(2)',
      }, 0);

      // The fox itself rises a touch as it wakes.
      scrub.add(stage, {
        scale: [0.985, 1, 1.015, 1],
        translateY: [10, 6, -4, 0],
        duration: 1000,
        ease: 'inOut(2)',
      }, 0);

      /* ---- background drift for the whole hero ------------------------ */
      const bg = createTimeline({
        defaults: { ease: 'linear' },
        autoplay: onScroll({
          target: chapter,
          enter: 'top bottom',
          leave: 'bottom top',
          sync: true,
        }),
      });
      bg.add(sceneFar, { x: ['-2%', '2%'], y: ['1.5%', '-1.5%'], duration: 1000 }, 0);
      bg.add(sceneGlow, { scale: [0.9, 1.18], opacity: [0.35, 0.8], duration: 1000 }, 0);
      bg.add(sceneNear, { x: ['2%', '-2%'], duration: 1000 }, 0);
      bg.add(orbit, { rotate: [0, 28], duration: 1000 }, 0);

      return () => {
        scrub.revert();
        bg.revert();
        intro.revert();
      };
    });

    scopes.push(scope);
  }

  /* ---------------------------------------------------------------------- */
  /* 2. CHAPTERS — scrubbed copy reveals + living art                        */
  /* ---------------------------------------------------------------------- */

  function chapter(c) {
    const index = Number(c.dataset.index || 0);
    const titleEl = one('.chapter-title', c);
    const pitchEl = one('.pitch', c);
    const ledeEl = one('.lede', c);
    const art = one('.chapter-art', c);
    const visual = one('.chapter-visual', c);
    const actions = one('.chapter-actions', c);
    const eyebrow = one('.eyebrow', c);
    const nav = one('.chapter-nav', c);

    const titleSplit = split(titleEl, 'words');
    const pitchSplit = split(pitchEl, 'words');
    const ledeSplit = split(ledeEl, 'chars');

    const scope = createScope({ root: c }).add(() => {
      /* ---- hidden states (JS-only: no-JS visitors see everything) ----- */
      utils.set(eyebrow, { opacity: 0, y: 14 });
      utils.set(pieces(titleSplit, titleEl), { opacity: 0, y: '110%' });
      utils.set(pieces(pitchSplit, pitchEl), { opacity: 0, y: '110%' });
      utils.set(pieces(ledeSplit, ledeEl), { opacity: 0, y: 12 });
      utils.set(actions, { opacity: 0, y: 22 });
      utils.set(art, { opacity: 0, y: 34 });

      const cards = $('.mini-card', c);
      cards.forEach((card, i) => utils.set(card, { opacity: 0, y: 34, rotate: (i - 1) * 5 }));

      /* ---- the scrubbed reveal ---------------------------------------- */
      const tl = createTimeline({
        defaults: { ease: 'out(3)' },
        autoplay: onScroll({
          target: c,
          enter: REVEAL_ENTER,
          leave: REVEAL_LEAVE,
          sync: true,
        }),
      });

      tl.add(art, { opacity: [0, 1], y: [34, 0], duration: 900 }, 0);
      tl.add(eyebrow, { opacity: [0, 1], y: [14, 0], duration: 500 }, 60);
      tl.add(pieces(titleSplit, titleEl), {
        opacity: [0, 1], y: ['110%', '0%'], duration: 800, delay: stagger(38),
      }, 100);
      tl.add(pieces(pitchSplit, pitchEl), {
        opacity: [0, 1], y: ['110%', '0%'], duration: 700, delay: stagger(11),
      }, 280);
      tl.add(pieces(ledeSplit, ledeEl), {
        opacity: [0, 1], y: [12, 0], duration: 600, delay: stagger(9),
      }, 430);
      tl.add(actions, { opacity: [0, 1], y: [22, 0], duration: 650 }, 540);
      if (cards.length) {
        tl.add(cards, {
          opacity: [0, 1], y: [34, 0], rotate: (i) => [(i - 1) * 6, (i - 1) * 3],
          duration: 800, delay: stagger(90),
        }, 260);
      }

      /* ---- line drawing ----------------------------------------------- */
      const drawables = svg.createDrawable($('[data-draw]', c));
      if (drawables.length) {
        tl.add(drawables, {
          draw: ['0 0', '0 1'],
          duration: 1300,
          delay: stagger(110),
          ease: 'inOut(2)',
        }, 120);
      }

      /* ---- shape morphing (the team orbit blobs) ---------------------- */
      const morphEl = one('[data-morph]', c);
      const morphTarget = morphEl && morphEl.id.includes('-a-')
        ? one(`#${morphEl.id.replace('-a-', '-b-')}`, c)
        : null;
      let morphPlayer = null;
      if (morphEl && morphTarget) {
        morphPlayer = animate(morphEl, {
          d: svg.morphTo(morphTarget),
          duration: 5200,
          loop: true,
          alternate: true,
          ease: 'inOut(2)',
          autoplay: false,
        });
      }

      /* ---- motion path (the plane in the closing chapter) ------------- */
      const track = one('#end-track', c);
      const plane = one('.plane', c);
      if (track && plane) {
        const { translateX, translateY, rotate } = svg.createMotionPath(track);
        utils.set(plane, { opacity: 0, scale: 0.75 });
        tl.add(plane, {
          translateX,
          translateY,
          rotate,
          opacity: [0, 1],
          scale: [0.75, 1],
          duration: 1900,
          ease: 'inOut(2)',
        }, 560);
      }

      /* ---- background drift ------------------------------------------- */
      const bg = createTimeline({
        defaults: { ease: 'linear' },
        autoplay: onScroll({
          target: c,
          enter: 'top bottom',
          leave: 'bottom top',
          sync: true,
        }),
      });
      bg.add(one('.scene--far', c), { x: ['-2%', '2%'], y: ['1%', '-1%'], duration: 1000 }, 0);
      bg.add(one('.scene--glow', c), { scale: [0.92, 1.16], opacity: [0.32, 0.78], duration: 1000 }, 0);
      bg.add(one('.scene--near', c), { x: ['2%', '-2%'], duration: 1000 }, 0);

      /* ---- idle life: blink + tail, only while on screen -------------- */
      const eyes = one('.fx-eyes', c);
      const tail = one('.fx-tail', c);
      const earL = one('.fx-ear-l', c);
      const loops = [];
      if (morphPlayer) loops.push(morphPlayer);
      if (eyes) {
        loops.push(animate(eyes, {
          scaleY: [1, 1, 1, 0.12, 1],
          duration: 5200,
          loop: true,
          ease: 'inOut(2)',
          autoplay: false,
        }));
      }
      if (tail) {
        loops.push(animate(tail, {
          rotate: [-5, 6, -5],
          duration: 4200,
          loop: true,
          ease: 'inOut(2)',
          autoplay: false,
        }));
      }
      if (earL) {
        loops.push(animate(earL, {
          rotate: [0, 0, 0, 5, 0],
          duration: 7000,
          loop: true,
          ease: 'inOut(2)',
          autoplay: false,
        }));
      }
      loops.forEach((a) => a.pause());

      const visibility = onScroll({
        target: c,
        enter: 'top bottom',
        leave: 'bottom top',
        onEnter: () => loops.forEach((a) => a.play()),
        onLeave: () => loops.forEach((a) => a.pause()),
      });
      observers.push(visibility);

      /* ---- hover + cursor reactions ----------------------------------- */
      if (FINE_POINTER) {
        if (visual) {
          const tilt = createAnimatable(visual, { scale: 1, rotate: 0, duration: 650, ease: 'out(3)' });
          c.addEventListener('pointerenter', () => {
            tilt.scale(1.04);
            tilt.rotate(index % 2 ? -1.4 : 1.4);
          });
          c.addEventListener('pointerleave', () => {
            tilt.scale(1);
            tilt.rotate(0);
          });
        }

        const btn = one('.lead-btn', c);
        if (btn) {
          const magnet = createAnimatable(btn, { x: 0, y: 0, duration: 420, ease: 'out(3)' });
          btn.addEventListener('pointermove', (e) => {
            const r = btn.getBoundingClientRect();
            magnet.x((e.clientX - r.left - r.width / 2) * 0.16);
            magnet.y((e.clientY - r.top - r.height / 2) * 0.28);
          });
          btn.addEventListener('pointerleave', () => {
            magnet.x(0);
            magnet.y(0);
          });
        }
      }

      // Pause the idle loops while the chapter is off screen.
      return () => {
        tl.revert();
        bg.revert();
        loops.forEach((a) => a.pause());
      };
    });

    scopes.push(scope);
  }

  /* ---------------------------------------------------------------------- */
  /* 3. Markers + cursor light                                               */
  /* ---------------------------------------------------------------------- */

  function markers() {
    const track = one('.marker-track');
    if (!track) return;

    const buttons = $('.marker', track);
    const chapters = $('[data-chapter]');
    let active = -1;

    function setActive(i) {
      if (i === active) return;
      active = i;
      buttons.forEach((b, n) => {
        const on = n === i;
        b.classList.toggle('active', on);
        if (on) b.setAttribute('aria-current', 'true');
        else b.removeAttribute('aria-current');
        if (on && !REDUCED) {
          animate(b, { scale: [0.82, 1], duration: 450, ease: 'out(3)' });
        }
      });
    }

    buttons.forEach((b) => {
      const id = b.dataset.marker;
      const target = id && document.getElementById(id);
      if (!target) return;
      b.addEventListener('click', () => {
        const top = target.getBoundingClientRect().top + window.scrollY;
        window.scrollTo({ top, behavior: REDUCED ? 'auto' : 'smooth' });
      });
    });

    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const i = chapters.indexOf(entry.target);
          if (i !== -1) setActive(i);
        });
      }, { rootMargin: '-46% 0px -46% 0px', threshold: 0 });
      chapters.forEach((c) => io.observe(c));
      cleanups.push(() => io.disconnect());
    } else {
      setActive(0);
    }
  }

  function cursor() {
    if (!FINE_POINTER) return;
    const scenes = $('[data-glow]');
    if (!scenes.length) return;
    let frame = 0;

    function paint() {
      frame = 0;
      scenes.forEach((scene) => {
        const r = scene.getBoundingClientRect();
        if (!r.width || !r.height) return;
        scene.style.setProperty('--glow-x', `${((pointer.x - r.left) / r.width) * 100}%`);
        scene.style.setProperty('--glow-y', `${((pointer.y - r.top) / r.height) * 100}%`);
      });
    }

    const pointer = { x: window.innerWidth / 2, y: window.innerHeight / 2 };

    function onMove(e) {
      pointer.x = e.clientX;
      pointer.y = e.clientY;
      if (!frame) frame = requestAnimationFrame(paint);
    }

    window.addEventListener('pointermove', onMove, { passive: true });
    cleanups.push(() => {
      window.removeEventListener('pointermove', onMove);
      if (frame) cancelAnimationFrame(frame);
    });
  }

  /* ---------------------------------------------------------------------- */
  /* boot + teardown                                                         */
  /* ---------------------------------------------------------------------- */

  function boot() {
    if (REDUCED) {
      staticFrame();
      markers();
      return;
    }

    hero();
    $('.chapter:not(.chapter--hero)').forEach((c, i) => {
      c.dataset.index = String(i);
      chapter(c);
    });
    markers();
    cursor();

    window.addEventListener('pagehide', (event) => { if (!event.persisted) teardown(); });
  }

  function teardown() {
    scopes.forEach((scope) => scope.revert());
    observers.forEach((observer) => observer.revert());
    cleanups.forEach((fn) => fn());
    scopes.length = 0;
    observers.length = 0;
    cleanups.length = 0;
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot, { once: true });
  } else {
    boot();
  }
}
