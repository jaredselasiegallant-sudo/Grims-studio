# GRIMS Studio — Redesign Implementation Report

Implementation of `GRIMS_Studio_Complete_Redesign_Implementation.md`
(brutalist × manga × modern 3D) on the existing static generator
(`build.py` → `docs/`, GitHub Pages). No framework migration. The app-download
catalogue has been removed; the site is now a single studio presence built
around real work, real contact details and a brand-recoloured 3D mascot.

---

## 1. Audit — what the old site was

| Area | Finding |
| --- | --- |
| Architecture | Three marketing pages plus an `applications.html` catalogue and seven `app-*.html` detail/download pages. |
| Positioning | The download catalogue dominated the experience, so GRIMS read as an app store rather than a multidisciplinary studio. |
| Mascot | An inline SVG fox animated by Anime.js. No 3D, no loading/intro/attention states, no poster fallback. |
| Motion | Anime.js, a scroll-story engine and GSAP-era transitions. Heavy, duplicated and hard to reduce-motion safely. |
| Visual system | “Clinical Lab” theme; no RAGICK/display poster language, no four discipline marks, no manga/brutalist composition. |
| Brand assets | Real GRIMS logo artwork available in `LOGOS/`; usable horizontal wordmark and mark. |
| Content | Real profile and seven real projects with honest statuses. Some download-oriented fields and old app routes. |
| Mascot source | `fox.glb`: **1 mesh, 3 material primitives, 728 triangles, no skeleton, no animation clips, no textures**, facing −Z. Bounds roughly X −1.67…0.85, Y −1.59…2.29, Z −1.41…1.51. |
| Typography | RAGICK was requested by the brief, but **no licence or font file was supplied**. |
| Deployment | GitHub Pages from `main` + `/docs`, plus a Pages workflow. All paths must stay relative for the `/Grims-studio/` subpath. |
| Initial performance | An early 3D build scored **0.65 performance / 0.96 accessibility**, with **3.54 s TBT** and six colour-contrast failures in the headless software renderer. |
| Content integrity | No fabricated team, clients, awards or testimonials were found; the risk was invented download/status copy. |

The audit conclusion: keep the real content and brand, retire the download
catalogue, and rebuild the presentation around one page, one mascot and one
clear studio story.

---

## 2. What changed

### 2.1 Architecture and routing

- `index.html` is now the entire studio experience:
  `#home` → `#studio` → `#disciplines` → `#work` → `#about` → `#contact`.
- `404.html` is a designed “Kit lost the scent” page.
- Retired routes are zero-delay redirect stubs:
  - `applications.html` → `index.html#work`
  - `studio.html` → `index.html#studio`
  - `about.html` → `index.html#about`
  - all seven `app-*.html` routes → `index.html#work`
- Stale generated routes and the old Anime.js/story engines are deleted on every
  build, so `docs/` cannot drift back to the old site.
- `sitemap.xml` now lists the single canonical URL; `robots.txt` and
  `.nojekyll` are still emitted.

### 2.2 Visual system

- Strict palette: Ink `#080808`, Signal Red `#E5232E`, Paper `#F5F3EE`,
  Electric Yellow `#F5D328`.
- Added `--red-deep` / `--red-text` variants of the same hue for small text and
  primary buttons, because signal red alone is only ~4.1:1 on paper. Full red is
  retained for large display type and surfaces.
- Self-hosted type:
  - **Anton** — display (licensed substitute for RAGICK)
  - **Space Grotesk** — body
  - **IBM Plex Mono** — labels, metadata, status
- Prominent real GRIMS wordmark in the header, hero and footer; real mark for
  the favicon and founder attribution.
- Four coherent discipline marks (`EN`, `CR`, `RE`, `ET`) built as typographic
  division stamps, not invented iconography.
- Brutalist devices: hard 3px rules, offset shadows, halftone dots, oversized
  poster type, outlined display line, marquee rail, registration marks.
- Manga/print devices: halftone stage, speed lines, sticker callouts, paper
  noise, ink-on-paper contrast.
- Official logo artwork is not recoloured arbitrarily on hover. Dark surfaces
  use a documented inverted/mono treatment.

### 2.3 Content

- Reworked `content/profile.md` and `content/projects.md` for studio
  positioning. Frontmatter drives name, role, location, email and social links.
- `#studio` states who GRIMS is, how it works and its real stage.
- `#disciplines` presents Engineering, Creative, Research and Emerging Talent as
  four doors into one practice, with an explicit note that research is
  exploration (not clinical validation) and that emerging-talent offerings exist
  only when genuinely available.
- `#work` lists all seven real projects with their real statuses:
  Active (PocketLedger, Project Nexus), In development (Grimoire), Completed
  (The Pink Whisk), Planned (Artwork Portfolio), Concept (Gamified Book Reader,
  Personal AI Assistant).
- Every project link is a real `https://` URL. Projects without a public link or
  screenshot show an honest typographic panel instead of a fake artifact.
- **No download CTAs and no app-store framing.** The only mention of downloads
  is the line “No download buttons” in the work intro.
- `#about` uses the real founder biography, research background, ABSS/VOBS
  leadership and Cape Coast base.
- `#contact` uses the real email, LinkedIn and GitHub. There is no fake form.
- No invented clients, team members, awards, testimonials or metrics.

### 2.4 Mascot

`assets/mascot.js` renders the supplied GLB with Three.js r160:

- Runtime recolour to fur `#E5232E`, white `#F5F3EE`, dark `#080808`.
- Flat-shaded `MeshToonMaterial` with a stepped gradient map and an inverted-hull
  ink outline.
- Procedural state machine:
  **loading → intro → idle ⇄ attention → react**, with a short **transition**
  between states and a **reduced-motion** still state.
- Wall-clock state timing, so a slow device cannot stretch the 1.5 s intro into
  half a minute.
- Pointer attention, focus/click cues, section-entry attention, subtle idle bob
  and breathing, scroll tilt, hop/squash reaction.
- 30 fps cap, off-screen pause, hidden-tab pause, DPR cap at 1.5×.
- Lazy boot after `load`, when the hero is within 240 px of the viewport, via
  `requestIdleCallback`.
- Poster (`fox-poster.webp`) is the first paint and fallback for:
  reduced motion, no WebGL, software WebGL, Save-Data/2G, low memory, lost
  context, or model/scene failure.
- WebGL capability is probed before Three.js is imported, so unsupported or
  software-only machines never pay the 800 KB 3D cost.
- `?force3d=1` is a QA-only override for testing the 3D path under SwiftShader.
- `prefers-reduced-motion` changes are handled live: the loop stops and the
  poster returns; turning the preference off restores the 3D state.

Because the GLB is static, this is **whole-body procedural animation, not
skeletal animation**. The interface and documentation do not claim otherwise.

### 2.5 Motion and interaction

- Hero entrance, scroll reveals, card lifts, button offsets, marquee and
  scroll-progress bar are CSS transform/opacity based.
- Mobile menu: `aria-expanded`, `inert` when closed, `aria-hidden`, Escape to
  close, focus returned to the toggle, and a Tab/Shift+Tab focus loop.
- Scrollspy updates `aria-current` on desktop and mobile navigation.
- Copy-email button writes to the clipboard and confirms with a live-region
  toast; it falls back to showing the address if the clipboard is unavailable.
- Alt+End jumps to the final section.
- With JavaScript disabled, all sections remain visible and a static mobile
  navigation is shown instead of an unusable toggle.
- With `prefers-reduced-motion: reduce`, reveals, marquees, smooth scrolling,
  transitions and the 3D loop are disabled; the poster remains.

### 2.6 Accessibility

- Skip link, landmarks, one `h1` on the page, labelled sections and controls.
- Visible focus rings; menu focus management and focus trap.
- `aria-live` toast; `aria-hidden` on decorative stage art.
- Text contrast tuned to WCAG AA; the final Lighthouse accessibility score is
  **1.0 with zero contrast failures**.
- No content depends on hover or pointer precision.

### 2.7 Performance and build

- Removed Anime.js, the story engine and duplicate CSS/JS from the shipped
  output.
- Replaced the inline SVG turbulence noise with a 760-byte PNG tile.
- Preloaded the three critical font files; all fonts are same-origin WOFF2.
- Vendored Three.js, `GLTFLoader` and `BufferGeometryUtils`; no CDN request.
- Deferred the 3D import until after load and near-viewport.
- Added a software-renderer gate so the default experience stays light on
  machines without usable GPU WebGL.
- Build output is deterministic: 1 page, 1 404, 10 redirects, assets, sitemap,
  robots and `.nojekyll`.

---

## 3. Verification performed

### 3.1 Build and content

- `python3 build.py` → **7 projects, 10 retired routes redirected, exit 0**.
- 12 HTML documents in `docs/` (home, 404, 10 redirect stubs).
- No `TODO`, `Lorem`, dead local assets or missing same-page anchors in
  `index.html`.
- All 11 local `src`/`href` assets return HTTP 200.
- All images load with non-zero natural dimensions.
- Only one `h1`; title, canonical, OG and JSON-LD present.
- Redirect stubs preserve the target hash
  (`app-pocketledger.html` → `index.html#work`).
- 404 page header/footer links correctly point back to
  `./index.html#…`; they are not dead `#…` links.

### 3.2 Responsive layout

Checked at **320, 360, 390, 430, 768, 1024, 1280, 1440 and 1920 px**:

- `scrollWidth === clientWidth` at every width; no horizontal overflow.
- Mobile navigation switches at 980 px; desktop nav appears at 1024 px.
- Discipline grid: 1 column on mobile, 2 at 768, 4 at ≥1024.
- Work rows reflow from stacked mobile to three-column desktop.
- Visual review at 390, 1024, 1440 and 1920 px; 404 reviewed at 390 and
  1440 px.

### 3.3 Interaction tests

- Menu opens, moves focus into the menu, closes on Escape and returns focus to
  the toggle.
- Tab/Shift+Tab stay inside the open menu; the background is not reachable.
- Menu link click closes the menu and scrolls to the target; scrollspy updates
  `aria-current`.
- Copy-email shows “Copied” and the live-region toast.
- Reduced-motion load: poster shown, `KIT STILL`, no 3D assets requested, all
  reveals visible, marquee animation `none`.
- Live reduced-motion toggle: 3D stops and poster returns; toggling back restores
  `has-3d` and `KIT ONLINE` without leaving `is-fallback`.
- WebGL blocked (`getContext` returns null): poster shown, `KIT STILL`,
  “No GPU WebGL · poster shown”, no page errors.
- JavaScript disabled: all six sections visible, static mobile nav visible,
  menu toggle hidden, desktop menu hidden.
- No page errors or failed requests in Chromium.

### 3.4 Mascot states

Under `?force3d=1` in headless Chromium/SwiftShader:

- `LOADING KIT` → `KIT WAKING` → `KIT ONLINE`.
- Focus on a nav link → `KIT WATCHING`.
- Click on a CTA → `KIT HAPPY`, then back to idle.
- Reduced motion → `KIT STILL` with poster.
- 3D framing checked at 390, 1024, 1440 and 1920 px; the fox, tail and ground
  shadow stay inside the stage.

### 3.5 Firefox smoke test

Firefox 159 headless at 1440 × 1000 rendered the full hero, wordmark, type,
buttons and mascot stage. Firefox correctly used the designed poster fallback
under its software/headless WebGL configuration. No layout breakage observed.

### 3.6 Lighthouse

Measured locally with Lighthouse 12.8.2 against `http://localhost:8811/`.
The default build intentionally uses the poster on software WebGL.

| Run | Perf | A11y | Best practices | SEO | FCP | LCP | TBT | CLS | Bytes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Desktop, default | **1.00** | **1.00** | **1.00** | **1.00** | 0.5 s | 0.6 s | 0 ms | 0 | 296 KiB |
| Mobile, default | **0.96** | **1.00** | **1.00** | **1.00** | 1.4 s | 2.7 s | 90 ms | 0 | 277 KiB |
| Desktop, `?force3d=1` (SwiftShader) | 0.83 | — | — | — | 0.4 s | 1.4 s | 310 ms | 0 | 1,146 KiB |

Interpretation:

- The default path is fast because it does not import Three.js unless usable GPU
  WebGL is present.
- The forced-3D figure is a **worst-case software-renderer** measurement, not a
  real-GPU result. It includes parsing Three.js and rendering every frame in
  SwiftShader.
- The first 3D build scored 0.65 with 3.54 s TBT; the software gate, 30 fps cap,
  DPR cap and lazy import removed that cost from the default experience.
- Colour-contrast failures went from six nodes to **zero**.

---

## 4. Limitations

1. **RAGICK is not used.** No licence or font file was supplied. Anton is the
   licensed substitute. If RAGICK is purchased, swap `--display` and record the
   licence in `assets/fonts/NOTICE.md`.
2. **The GLB has no rig or clips.** Loading/intro/idle/attention/react motion is
   procedural whole-body animation. The brief’s rigged-animation acceptance
   criteria cannot be met with this asset.
3. **The GLB licence/attribution is unverified.** The file was owner-supplied,
   but no licence is recorded in the repository. Confirm before public
   distribution; see `assets/mascot/NOTICE.md`.
4. **3D performance depends on GPU WebGL.** Software/blocked WebGL falls back to
   the poster by design. The forced-3D Lighthouse score is not representative of
   a real GPU.
5. **Five projects have no screenshots.** Project Nexus and The Pink Whisk have
   real images; the rest use honest typographic monogram panels.
6. **Old routes use meta-refresh/JS redirects, not HTTP 301s.** GitHub Pages is
   static; true server redirects are not available. The stubs work for browsers
   and preserve the hash, but search engines may take longer to consolidate.
7. **No physical-device or manual screen-reader pass.** Testing used headless
   Chromium and Firefox, Playwright viewports, Lighthouse and keyboard
   automation. Safari/iOS and Android hardware were not available.
8. **About long copy is authored in `build.py`.** Frontmatter drives identity
   and contact; the art-directed biography must be kept in sync with
   `content/profile.md`.
9. **No contact form or analytics.** This is intentional: direct email only, no
   funnels, no tracking scripts.
10. **`.github/` is gitignored.** Workflow changes cannot be committed from this
    checkout without a token with `workflow` scope. Branch deployment from
    `main` + `/docs` remains the reliable path.

---

## 5. Owner decisions

Please confirm or decide:

1. **RAGICK** — buy a web licence and supply the font, or formally accept Anton
   as the display face.
2. **Mascot licence** — confirm the GLB’s licence, attribution and permission to
   publish it. Confirm the public name “Kit” is intended.
3. **Project facts** — confirm the seven statuses and links, especially:
   - PocketLedger React Native repository
   - Project Nexus having no public link yet
   - Grimoire release-notes link
   - The Pink Whisk live URL
4. **Screenshots** — supply real captures for Artwork Portfolio, Gamified Book
   Reader, Personal AI Assistant, PocketLedger and Grimoire, or approve the
   typographic panels.
5. **Emerging talent** — confirm the wording “when available” matches what the
   studio can actually offer. Do not imply open roles, internships or a formal
   programme.
6. **Research wording** — confirm the biomedical research is presented as
   exploration, not clinical validation or medical claims.
7. **Contact points** — confirm `jaredselasiegallant@gmail.com`, LinkedIn and
   GitHub remain the public channels.
8. **Retired routes** — approve keeping the 10 redirect stubs, or remove them if
   you prefer old app URLs to 404.
9. **QA override** — decide whether to keep `?force3d=1` for future testing or
   strip it before launch.
10. **Commit/push** — the redesign is currently uncommitted. Review the diff,
    then commit and push to `main` to trigger the Pages workflow.

---

## 6. Deploy

Unchanged deployment model:

- Push to `main`. If the Pages workflow is enabled, it runs `python3 build.py`
  and publishes `docs/`.
- Or use **Settings → Pages → Deploy from a branch → main → /docs**.
- All internal links and assets are relative and work under the
  `/Grims-studio/` project subpath.

Before launch: run `python3 build.py`, preview `docs/` locally, confirm the
owner decisions above, then commit and push.
