/**
 * Grims Studio — page transitions (Anime.js v4 ES module).
 *
 * Enter: build.py's inline head script adds `html.js-fade` before first paint,
 * so the page starts hidden. Here we add `page-ready` (CSS fades the body) and
 * lift <main> a few pixels with Anime.js. A 1.6 s inline failsafe reveals the
 * page if this module never loads.
 *
 * Exit: internal links fade the body out for ~240 ms before navigating, so
 * moving between the story and an inner page reads as one world shifting.
 *
 * prefers-reduced-motion: no fades, no interception, instant navigation.
 */

import { animate } from './anime.esm.min.js';

const doc = document.documentElement;
const REDUCED = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
let leaving = false;

function enter() {
  doc.classList.add('page-ready');
  const content = document.querySelector('main');
  if (!content || REDUCED) return;
  animate(content, {
    opacity: [0, 1],
    y: [14, 0],
    duration: 560,
    ease: 'out(2)',
  });
}

if (doc.classList.contains('js-fade')) {
  if (REDUCED) {
    enter();
  } else {
    // Two frames so the hidden state is painted before the reveal starts.
    requestAnimationFrame(() => requestAnimationFrame(enter));
  }
}

// Returning through the bfcache: drop any stale exit state.
window.addEventListener('pageshow', (event) => {
  if (!event.persisted) return;
  leaving = false;
  doc.classList.remove('page-leaving');
  doc.classList.add('page-ready');
  animate(document.body, { opacity: 1, duration: 0 });
});

if (!REDUCED) {
  function isInternalLink(a) {
    if (!a || !a.href) return false;
    if (a.target === '_blank') return false;
    if (a.hasAttribute('download') || a.hasAttribute('data-no-fade')) return false;
    let url;
    try { url = new URL(a.href, window.location.href); } catch (err) { return false; }
    if (url.origin !== window.location.origin) return false;
    // In-page anchors stay put: the story handles its own scrolling.
    if (url.pathname === window.location.pathname && url.hash) return false;
    return /\.html?$/.test(url.pathname) || url.pathname.endsWith('/');
  }

  document.addEventListener('click', (event) => {
    if (leaving || event.defaultPrevented) return;
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;

    const anchor = event.target.closest ? event.target.closest('a[href]') : null;
    if (!isInternalLink(anchor)) return;

    const url = new URL(anchor.href, window.location.href);
    event.preventDefault();
    leaving = true;
    doc.classList.add('page-leaving');

    animate(document.body, {
      opacity: [1, 0],
      duration: 240,
      ease: 'in(2)',
      onComplete: () => window.location.assign(url.href),
    });
  });
}
