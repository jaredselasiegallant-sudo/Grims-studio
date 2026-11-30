/* =========================================================================
   GRIMS STUDIO — site.js
   Interface motion, navigation state, scroll reveals and mascot cues.
   No framework. Everything degrades to visible, usable content.
   ========================================================================= */
(() => {
  "use strict";

  const root = document.documentElement;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");
  const header = document.querySelector(".site-header");
  const progressBar = document.getElementById("progress-bar");
  const menu = document.getElementById("menu");
  const menuToggle = document.querySelector(".menu-toggle");
  const toast = document.getElementById("toast");

  root.classList.add("anim-ready");

  // The menu is inert while it is a closed overlay. It is only marked up this
  // way once JS is running, so the no-JS fallback navigation stays usable.
  if (menu) {
    menu.setAttribute("aria-hidden", "true");
    menu.setAttribute("inert", "");
  }

  /* ---------- Hero entrance ---------- */
  const ready = () => root.classList.add("is-ready");
  if (document.readyState === "complete") ready();
  else window.addEventListener("load", ready, { once: true });
  // Failsafe: never leave first-screen content hidden.
  window.setTimeout(ready, 1400);

  /* ---------- Scroll reveals ---------- */
  const revealEls = [...document.querySelectorAll("[data-reveal]")];
  if ("IntersectionObserver" in window && !reduceMotion.matches) {
    const io = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-in");
            io.unobserve(entry.target);
          }
        }
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.12 }
    );
    revealEls.forEach((el) => io.observe(el));
  } else {
    revealEls.forEach((el) => el.classList.add("is-in"));
  }

  /* ---------- Header + progress + scroll spy ---------- */
  const spySections = [...document.querySelectorAll("main section[id]")];
  const navLinks = [
    ...document.querySelectorAll('.nav-desktop a[href^="#"], .menu__nav a[href^="#"]'),
  ];
  let ticking = false;

  function setActive(id) {
    for (const link of navLinks) {
      const on = link.getAttribute("href") === `#${id}`;
      if (on) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    }
  }

  function onScroll() {
    ticking = false;
    const y = window.scrollY || window.pageYOffset;

    if (header) header.classList.toggle("is-scrolled", y > 8);

    if (progressBar) {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const p = max > 0 ? Math.min(1, Math.max(0, y / max)) : 0;
      progressBar.style.transform = `scaleX(${p})`;
    }

    if (spySections.length) {
      const probe = y + (header ? header.offsetHeight : 72) + window.innerHeight * 0.3;
      let current = spySections[0].id;
      for (const section of spySections) {
        if (section.offsetTop <= probe) current = section.id;
      }
      // Pin the final section when the page is at the bottom.
      if (window.innerHeight + y >= document.documentElement.scrollHeight - 4) {
        current = spySections[spySections.length - 1].id;
      }
      setActive(current);
    }
  }

  function requestScroll() {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(onScroll);
    }
  }

  window.addEventListener("scroll", requestScroll, { passive: true });
  window.addEventListener("resize", requestScroll);
  onScroll();

  /* ---------- Mobile menu ---------- */
  let lastFocus = null;

  function menuOpen() {
    if (!menu || !menuToggle) return;
    lastFocus = document.activeElement;
    menu.removeAttribute("inert");
    menu.setAttribute("aria-hidden", "false");
    menu.classList.add("is-open");
    menuToggle.setAttribute("aria-expanded", "true");
    menuToggle.setAttribute("aria-label", "Close navigation menu");
    document.body.classList.add("menu-open");
    const first = menu.querySelector("a, button");
    if (first) window.setTimeout(() => first.focus(), 60);
  }

  function menuClose(restore = true) {
    if (!menu || !menuToggle) return;
    menu.classList.remove("is-open");
    menu.setAttribute("aria-hidden", "true");
    menu.setAttribute("inert", "");
    menuToggle.setAttribute("aria-expanded", "false");
    menuToggle.setAttribute("aria-label", "Open navigation menu");
    document.body.classList.remove("menu-open");
    if (restore && lastFocus instanceof HTMLElement) lastFocus.focus();
  }

  if (menuToggle && menu) {
    menuToggle.addEventListener("click", () => {
      if (menuToggle.getAttribute("aria-expanded") === "true") menuClose();
      else menuOpen();
    });

    menu.addEventListener("click", (event) => {
      const link = event.target.closest("a");
      if (link) menuClose(false);
    });

    document.addEventListener("keydown", (event) => {
      if (menuToggle.getAttribute("aria-expanded") !== "true") return;
      if (event.key === "Escape") {
        event.preventDefault();
        menuClose();
        return;
      }
      if (event.key !== "Tab") return;
      const items = [...menu.querySelectorAll("a, button")].filter(
        (el) => !el.hasAttribute("disabled") && el.offsetParent !== null
      );
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    });

    window.addEventListener("resize", () => {
      if (window.innerWidth > 980 && menu.classList.contains("is-open")) menuClose(false);
    });
  }

  /* ---------- Toast ---------- */
  let toastTimer = 0;
  function showToast(message) {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add("is-visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 2400);
  }

  /* ---------- Copy email ---------- */
  const copyButton = document.querySelector("[data-copy-email]");
  if (copyButton) {
    const email = copyButton.getAttribute("data-copy-email") || "";
    copyButton.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(email);
        copyButton.textContent = "Copied";
        showToast("Email copied to clipboard");
        window.setTimeout(() => {
          copyButton.textContent = "Copy email";
        }, 2200);
      } catch {
        showToast(`Email: ${email}`);
      }
    });
  }

  /* ---------- Mascot cues ---------- */
  function cue(action) {
    document.dispatchEvent(new CustomEvent("grims:mascot", { detail: { action } }));
  }

  const cueTargets = document.querySelectorAll(
    ".btn, .nav-desktop a, .menu__nav a, .link-arrow, .contact-mail, .discipline, .work-item"
  );
  cueTargets.forEach((el) => {
    if (finePointer.matches) {
      el.addEventListener("pointerenter", () => cue("attention"), { passive: true });
      el.addEventListener("pointerleave", () => cue("idle"), { passive: true });
    }
    el.addEventListener("focus", () => cue("attention"));
    el.addEventListener("click", () => cue("react"));
  });

  if ("IntersectionObserver" in window && spySections.length) {
    let seen = new Set();
    const sectionIO = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting && !seen.has(entry.target.id)) {
            seen.add(entry.target.id);
            cue("attention");
          }
        }
      },
      { threshold: 0.35 }
    );
    spySections.forEach((s) => sectionIO.observe(s));
  }

  /* ---------- Pointer position for the mascot stage ---------- */
  const stage = document.querySelector("[data-mascot-stage]");
  if (stage && finePointer.matches) {
    stage.addEventListener(
      "pointermove",
      (event) => {
        const rect = stage.getBoundingClientRect();
        const x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
        const y = ((event.clientY - rect.top) / rect.height) * 2 - 1;
        stage.style.setProperty("--mx", x.toFixed(3));
        stage.style.setProperty("--my", y.toFixed(3));
        cue("pointer");
      },
      { passive: true }
    );
    stage.addEventListener("pointerleave", () => {
      stage.style.setProperty("--mx", "0");
      stage.style.setProperty("--my", "0");
      cue("idle");
    });
  }

  /* ---------- Keyboard shortcut: skip hero ---------- */
  document.addEventListener("keydown", (event) => {
    if (event.key === "End" && event.altKey) {
      const last = spySections[spySections.length - 1];
      if (last) last.scrollIntoView({ behavior: reduceMotion.matches ? "auto" : "smooth" });
    }
  });
})();
