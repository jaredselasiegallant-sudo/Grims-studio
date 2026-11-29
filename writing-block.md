# IMPLEMENTATION.md
# Cinematic App Download Website Redesign
## Project: Fox-Powered Desktop App Landing Page

**Project Type:** Website redesign and app download portal  
**Deployment:** GitHub Pages  
**Primary Objective:** Transform the existing website into a visually exceptional, animated landing page that promotes and distributes the desktop application.

---

# 1. PROJECT VISION

Completely redesign the existing website into a premium, cinematic software landing page.

The experience should combine:
- High-end product marketing.
- Experimental motion design.
- Interactive 3D-inspired environments.
- A distinctive animated fox mascot.
- Professional software presentation.
- A seamless application download experience.

The website should feel like a combination of an award-winning creative studio website and a premium software product launch.

**The fox is the identity of the website.**

It must be visually dominant, expressive, energetic and memorable.

Do not create an ordinary SaaS landing page with a static hero illustration, generic gradient background and conventional feature cards.

The website should immediately communicate personality.

# 2. DESIGN DIRECTION

## Visual identity

Use a sophisticated visual system built around:

- Deep charcoal and near-black backgrounds.
- Warm orange and amber fox accents.
- Cream and off-white typography.
- Subtle atmospheric gradients.
- Dramatic lighting and shadows.
- Oversized typography.
- Layered illustrations and environmental elements.
- Strong contrast between dark and bright sections.

The aesthetic should be modern, playful, cinematic and technologically sophisticated.

Avoid excessive glassmorphism, generic dashboard aesthetics and repetitive rounded cards.

## Typography

Use a combination of:
- A bold, expressive display typeface for headlines.
- A clean geometric sans-serif for body text.
- Monospaced typography for technical information and version details.

Headlines should be large and visually dominant.

# 3. FIRST SCREEN — THE FOX EXPERIENCE

This is the most important part of the entire redesign.

The first viewport must immediately establish the application's identity.

## Hero composition

Create a full-screen cinematic hero section.

The fox should occupy approximately 50–75% of the visible hero composition, depending on screen dimensions.

The environment should feel like an animated scene rather than a conventional website background.

### Fox mascot

Create a highly detailed, expressive fox mascot.

Preferred implementation:
- 3D-rendered fox or sophisticated 2.5D character.
- Rive for interactive character animation where practical.
- Blender for creating and rendering character assets.
- Three.js/WebGL for a custom real-time 3D implementation where justified.

The fox should have:
- Detailed fur.
- Expressive eyes.
- Animated ears.
- A large, visually distinctive tail.
- Natural body movement.
- Dynamic lighting.
- Smooth character transitions.

### Extreme motion design

The fox must have multiple animation states.

1. **Entrance animation**
   - Fox rapidly enters the screen.
   - Dramatic camera movement.
   - Motion blur during the entrance.
   - Landing impact with a subtle environmental shake.
   - Particles or dust dispersing from the landing position.

2. **Idle animation**
   - Breathing.
   - Blinking.
   - Ear movements.
   - Tail swaying.
   - Head movements.
   - Subtle body weight shifts.

3. **Mouse interaction**
   - Fox eyes follow the cursor.
   - Head rotates slightly toward cursor position.
   - Ears react to pointer movement.
   - Tail responds to interaction.
   - Environmental elements move at different parallax speeds.

4. **Scroll interaction**
   - Fox changes position as the visitor scrolls.
   - Fox runs across the screen.
   - Fox jumps between visual sections.
   - Fox moves toward or away from the camera.
   - Camera zooms and rotates during transitions.
   - Fox occasionally crosses the viewport.
   - Tail movement continues independently.

5. **Special animations**
   - Fox jumps toward the camera.
   - Fox briefly fills the entire screen.
   - Fox runs behind interface elements.
   - Fox transitions between different poses.
   - Fox interacts with download buttons.
   - Fox reacts when the visitor reaches the download section.

**Important:** These animations must be deliberately choreographed. Do not simply apply random movement or continuous CSS transforms.

The experience should feel like an animated short film controlled by the visitor's scrolling.

## Hero text

Use an oversized headline.

Suggested direction:

**YOUR NEXT FAVORITE TOOL.**

A smaller supporting statement should explain the application's purpose.

Include:

- Primary CTA: Download Application.
- Secondary CTA: Explore Features.
- Current application version.
- Supported operating systems.
- A subtle scroll indicator.

The fox should interact with the headline and CTAs without obstructing their readability.

# 4. WEBSITE STRUCTURE

Build the landing page as a continuous visual narrative.

## Section 01 — Cinematic Hero

Purpose: Establish identity and immediately capture attention.

Features:
- Full-screen animated fox.
- Cinematic background.
- Massive typography.
- Interactive mouse movement.
- Scroll-triggered animations.
- Primary download CTA.

## Section 02 — Product Introduction

Introduce the software and explain what it does.

Use:
- Large editorial typography.
- Animated product screenshots.
- Floating interface elements.
- Text and image transitions.
- Animated background details.

The section should explain the application's value without overwhelming visitors with text.

## Section 03 — Feature Showcase

Present the application's most important capabilities.

Avoid conventional static feature cards.

Instead, create large interactive feature presentations.

Each feature should have:
- A compelling headline.
- A concise description.
- A product screenshot or animation.
- An interactive visual demonstration.
- A scroll-triggered entrance.

Features should be presented as distinct visual experiences.

## Section 04 — Product Preview

Create a dedicated section showing the actual application interface.

Requirements:
- High-resolution screenshots.
- Optional animated screen recordings.
- Device-style framing.
- Subtle 3D perspective.
- Hover interactions.
- Scroll-triggered zoom and transitions.

The actual software must remain the focus.

Do not fabricate application features or screenshots.

## Section 05 — Why This Application?

Communicate the advantages of the software.

Use bold statements and visual storytelling.

Possible content:
- Performance.
- Productivity.
- Customisation.
- Privacy.
- Ease of use.

Only include claims supported by the actual application.

## Section 06 — Download Centre

This section must provide a straightforward download experience.

Create dedicated download options for supported operating systems.

Potential options:
- Windows.
- Linux.
- macOS.

Only show operating systems for which actual release builds exist.

Each download option should display:
- Operating system.
- Application version.
- Architecture where applicable.
- Installer/package format.
- File size, if available.
- Release date.
- Download button.

Download links must point to actual GitHub Releases assets.

Include:
- View all releases.
- Changelog.
- Installation instructions.
- System requirements.
- Checksums, if published.

Automatically retrieve release information from the GitHub Releases API when possible.

Never invent version numbers or download URLs.

## Section 07 — Final CTA

End with another memorable interaction involving the fox.

The fox can run into the scene, stop beside the download button and react to the visitor.

Use a large statement:

**READY TO GET STARTED?**

Include the main download CTA.

## Section 08 — Footer

Include:
- Application name and logo.
- GitHub repository.
- Documentation.
- Changelog.
- Support/contact.
- Copyright information.
- Version information.

Keep the footer minimal and polished.

# 5. MOTION ENGINE

Use GSAP as the primary animation orchestration system.

Recommended libraries:

| Library | Responsibility |
|---|---|
| GSAP | Animation orchestration |
| ScrollTrigger | Scroll-based animation |
| Rive | Interactive mascot animation |
| Three.js | Optional real-time 3D |
| Lenis | Optional smooth scrolling |

### Animation architecture

Create a central animation controller.

Responsibilities:
- Initialise animation scenes.
- Control fox animation states.
- Coordinate scroll progress.
- Handle mouse interactions.
- Manage transitions.
- Prevent conflicting animations.
- Clean up animation instances.

Use GSAP timelines instead of independent, uncontrolled animations.

### Scroll choreography

Create a continuous animation timeline.

Example:

| Scroll Progress | Fox Behaviour |
|---|---|
| 0–10% | Fox enters and lands |
| 10–20% | Fox reacts to the visitor |
| 20–35% | Fox runs across the screen |
| 35–50% | Fox jumps into the product introduction |
| 50–65% | Fox moves behind product visuals |
| 65–80% | Fox transitions toward download section |
| 80–100% | Fox returns for final CTA |

These are initial animation concepts, not rigid timing constraints.

Use pinned scenes selectively. Avoid making the website feel trapped in one animation.

# 6. DOWNLOAD SYSTEM

The download experience must be functional.

Use GitHub Releases as the distribution source.

Implementation requirements:

1. Retrieve release metadata from the repository's public GitHub Releases API.
2. Identify the latest stable release.
3. Filter out prereleases unless explicitly requested.
4. Detect supported installer formats.
5. Display actual download assets.
6. Link directly to the corresponding release asset.
7. Provide a fallback to the releases page if the API is unavailable.
8. Cache metadata appropriately.
9. Show loading and error states.
10. Clearly distinguish stable and prerelease versions.

Do not expose fabricated download buttons.

The website must remain compatible with GitHub Pages static hosting.

# 7. TECHNICAL IMPLEMENTATION

## Hosting constraints

The website is deployed through GitHub Pages.

Therefore:
- No mandatory backend server.
- No server-side rendering dependency.
- No server-only API routes.
- All essential functionality must work as a static website.
- Use public GitHub APIs for release information.
- Avoid requiring secrets or private environment variables in browser code.

## Recommended stack

- HTML5.
- CSS3.
- JavaScript or TypeScript.
- GSAP.
- ScrollTrigger.
- Rive Web Runtime.
- Three.js only where needed.

If the existing website already uses a framework, preserve its architecture unless there is a compelling reason to change it.

Do not introduce unnecessary dependencies.

## Suggested project structure

```text
/
├── index.html
├── assets/
│   ├── images/
│   │   ├── fox/
│   │   ├── screenshots/
│   │   └── backgrounds/
│   ├── animations/
│   │   └── fox.riv
│   ├── models/
│   │   └── fox.glb
│   ├── videos/
│   └── fonts/
├── css/
│   ├── main.css
│   ├── animations.css
│   └── responsive.css
├── js/
│   ├── main.js
│   ├── fox-controller.js
│   ├── scroll-controller.js
│   ├── download-manager.js
│   └── interactions.js
└── README.md
```

Adapt this structure to the existing repository instead of blindly duplicating files.

# 8. RESPONSIVE DESIGN

The experience must work on:

- Desktop computers.
- Laptops.
- Tablets.
- Mobile phones.

Desktop:
- Full cinematic fox experience.
- Advanced scroll choreography.
- Interactive mouse tracking.
- Full visual effects.

Tablet:
- Reduced particle count.
- Adapted character positioning.
- Simplified camera movements.

Mobile:
- Touch-responsive animations.
- Scroll-driven character movement.
- No mouse-dependent interactions.
- Optimised character rendering.
- Simplified visual effects.

Do not simply shrink the desktop layout.

Recompose the experience for each screen size.

# 9. PERFORMANCE AND ACCESSIBILITY

Extreme motion must not compromise usability.

Requirements:

- Target 60 FPS on capable desktop hardware.
- Optimise 3D models and textures.
- Lazy-load below-the-fold media.
- Compress images and videos.
- Avoid unnecessarily large animation assets.
- Avoid layout shifts.
- Use GPU-friendly transforms.
- Reduce animation complexity on weaker hardware.
- Respect `prefers-reduced-motion`.
- Provide a static or simplified fox alternative.
- Keep buttons keyboard accessible.
- Maintain readable text contrast.
- Ensure download links work without JavaScript where practical.

The fox should never block navigation, obscure important content or prevent downloading the application.

# 10. IMPLEMENTATION WORKFLOW

Follow this order.

### Phase 1 — Repository inspection
- Inspect the existing repository.
- Identify the current framework.
- Identify the application name and purpose.
- Locate existing logos, screenshots and other assets.
- Identify the GitHub repository and release configuration.
- Preserve existing functionality that remains relevant.

### Phase 2 — Design foundation
- Establish colour palette.
- Establish typography.
- Create layout system.
- Design hero composition.
- Define mascot appearance.
- Define animation storyboard.

### Phase 3 — Fox implementation
- Create or integrate the fox character.
- Implement idle animation.
- Implement entrance animation.
- Implement mouse interactions.
- Implement scroll-controlled animation.
- Implement responsive fallbacks.

### Phase 4 — Website development
- Build the cinematic hero.
- Implement product introduction.
- Create feature showcases.
- Build product preview.
- Implement download centre.
- Build final CTA and footer.

### Phase 5 — Integration
- Connect GitHub Releases API.
- Verify actual download URLs.
- Test release metadata.
- Implement loading and error states.
- Verify navigation.

### Phase 6 — Quality assurance
- Test all major screen sizes.
- Test scrolling and touch interaction.
- Test download links.
- Test keyboard navigation.
- Test reduced-motion settings.
- Test performance.
- Verify GitHub Pages deployment.

# 11. ACCEPTANCE CRITERIA

The project is only considered complete when:

- [ ] Existing website has been successfully redesigned.
- [ ] First screen is a cinematic full-screen experience.
- [ ] Fox is a prominent animated mascot.
- [ ] Fox has multiple animation states.
- [ ] Fox responds to mouse movement.
- [ ] Fox responds to scrolling.
- [ ] Animations are coordinated rather than random.
- [ ] Website has multiple distinct visual sections.
- [ ] Application features are accurately represented.
- [ ] Product screenshots are integrated.
- [ ] Download centre retrieves real release information.
- [ ] Download buttons link to real application builds.
- [ ] Responsive layouts work.
- [ ] Reduced-motion support is implemented.
- [ ] Performance is optimised.
- [ ] GitHub Pages deployment works.
- [ ] No broken links, placeholder buttons or console errors remain.

# 12. FINAL INSTRUCTION TO THE AI DEVELOPMENT AGENT

Act as a senior creative developer, motion designer, frontend architect and product designer.

Do not approach this as a simple website reskin.

The objective is to create a distinctive software launch experience with an exceptionally memorable mascot.

**Prioritise the first viewport above everything else.**

The fox should be the star of the experience. Its entrance should be dramatic, its movements should be expressive, and its interactions should make the website feel alive.

Use advanced animation techniques, carefully coordinated timelines, cinematic transitions and creative compositions.

However, preserve the website's functional purpose: visitors must immediately understand what the software does and be able to download it.

Inspect the existing repository before making changes.

Preserve the actual application identity, existing branding assets and working functionality where appropriate.

Do not fabricate product information, screenshots, operating-system compatibility or download assets.

Do not stop after producing a visual mockup. Implement the complete, working website.

The final result should feel like a premium software product launch, not a template-based download page.