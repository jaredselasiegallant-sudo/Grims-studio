/* =========================================================================
   GRIMS STUDIO — mascot.js
   Kit the fox: a brand-recoloured, low-poly GLB rendered with Three.js.

   The supplied asset is a static mesh (no skeleton, no animation clips), so
   motion is procedural and deterministic:
     loading → intro → idle ⇄ attention → react → idle
   plus a reduced-motion still pose and a designed poster fallback.

   Three.js is imported lazily (after first paint, when the hero is near the
   viewport) so 3D never blocks content or navigation.
   ========================================================================= */
(() => {
  "use strict";

  const stage = document.querySelector("[data-mascot-stage]");
  const canvas = document.getElementById("mascot-canvas");
  const statusEl = document.querySelector("[data-mascot-status]");
  const noteEl = document.querySelector("[data-mascot-note]");
  if (!stage || !canvas) return;

  const MODEL_URL = "./mascot/fox.glb";
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");

  const BRAND = {
    fur: "#e5232e",
    paper: "#f5f3ee",
    ink: "#080808",
    yellow: "#f5d328",
  };

  let THREE = null;
  let renderer = null;
  let scene = null;
  let camera = null;
  let pivot = null;
  let model = null;
  let ground = null;
  let started = false;
  let running = false;
  let raf = 0;
  let t = 0;
  let lastNow = 0;
  let visible = true;
  let introStart = 0;
  let reactAt = -10;
  let attentionUntil = -1;
  let pointerX = 0;
  let pointerY = 0;
  let currentYaw = 0;
  let currentPitch = 0;
  let label = "";
  let dead = false;
  let softwareGL = false;
  let booting = false;
  let booted = false;
  const FORCE_3D = new URLSearchParams(window.location.search).has("force3d");
  let state = "loading";
  let pendingState = "idle";
  let transitionUntil = 0;
  let lastRender = 0;
  const FRAME_MS = 1000 / 30;

  const reduce = () => reduceMotion.matches;
  const nowSec = () => performance.now() / 1000;

  function setLabel(value) {
    if (!statusEl || label === value) return;
    label = value;
    statusEl.textContent = value;
  }

  function setNote(value) {
    if (noteEl) noteEl.textContent = value;
  }

  function enter(next) {
    if (state === next) return;
    if (state === "loading" || next === "reduced-motion") {
      state = next;
      return;
    }
    pendingState = next;
    state = "transition";
    transitionUntil = nowSec() + 0.28;
  }

  function fallback(reason, labelText) {
    dead = true;
    stopLoop();
    stage.classList.remove("has-3d");
    stage.classList.add("is-fallback");
    setLabel(labelText || "KIT OFFLINE");
    setNote(reason);
  }

  /* ---------- Environment checks ---------- */
  function constrainedDevice() {
    const conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    if (conn && (conn.saveData || /(^|-)2g$/.test(conn.effectiveType || ""))) return "Lite mode · poster shown";
    if (typeof navigator.deviceMemory === "number" && navigator.deviceMemory < 2) {
      return "Low memory · poster shown";
    }
    return "";
  }

  /* ---------- Scene ---------- */
  function fitCamera() {
    if (!camera) return;
    const height = 3.9;
    const width = 2.8;
    const aspect = Math.max(0.4, stage.clientWidth / Math.max(1, stage.clientHeight));
    const vFov = (camera.fov * Math.PI) / 180;
    const distV = (height * 0.5) / Math.tan(vFov / 2);
    const hFov = 2 * Math.atan(Math.tan(vFov / 2) * aspect);
    const distH = (width * 0.5) / Math.tan(hFov / 2);
    const dist = Math.max(distV, distH) * 1.32;
    camera.position.set(0.12, height * 0.56, dist);
    camera.lookAt(0, height * 0.48, 0);
    camera.updateProjectionMatrix();
  }

  function gradientMap() {
    const steps = new Uint8Array([52, 120, 195, 255]);
    const tex = new THREE.DataTexture(steps, steps.length, 1, THREE.RedFormat);
    tex.minFilter = THREE.NearestFilter;
    tex.magFilter = THREE.NearestFilter;
    tex.needsUpdate = true;
    return tex;
  }

  function materialFor(source) {
    const map = gradientMap();
    let color = BRAND.ink;
    const name = (source && source.name) || "";
    const c = source && source.color ? source.color : null;

    if (name === "mat21" || (c && c.r > 0.75 && c.g > 0.7 && c.b > 0.6)) color = BRAND.paper;
    else if (name === "mat20" || (c && c.r < 0.35 && c.g < 0.3 && c.b < 0.3)) color = BRAND.ink;
    else color = BRAND.fur;

    return new THREE.MeshToonMaterial({
      color: new THREE.Color(color),
      gradientMap: map,
      side: THREE.FrontSide,
    });
  }

  function addOutline(mesh) {
    const outlineMaterial = new THREE.MeshBasicMaterial({
      color: new THREE.Color(BRAND.ink),
      side: THREE.BackSide,
    });
    const outline = new THREE.Mesh(mesh.geometry, outlineMaterial);
    outline.position.copy(mesh.position);
    outline.quaternion.copy(mesh.quaternion);
    outline.scale.copy(mesh.scale).multiplyScalar(1.018);
    outline.renderOrder = -1;
    if (mesh.parent) mesh.parent.add(outline);
  }

  function buildGround() {
    const size = 256;
    const c = document.createElement("canvas");
    c.width = size;
    c.height = size;
    const ctx = c.getContext("2d");
    const g = ctx.createRadialGradient(size / 2, size / 2, 8, size / 2, size / 2, size / 2);
    g.addColorStop(0, "rgba(0,0,0,0.62)");
    g.addColorStop(0.55, "rgba(0,0,0,0.28)");
    g.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, size, size);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    const mat = new THREE.MeshBasicMaterial({
      map: tex,
      transparent: true,
      depthWrite: false,
      opacity: 0.85,
    });
    ground = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 1.25), mat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.set(0, 0.012, 0.1);
    scene.add(ground);
  }

  function settleModel(gltf) {
    model = gltf.scene;
    model.rotation.y = Math.PI;
    model.updateMatrixWorld(true);

    const box = new THREE.Box3().setFromObject(model);
    const center = box.getCenter(new THREE.Vector3());
    model.position.x -= center.x;
    model.position.z -= center.z;
    model.position.y -= box.min.y;

    const meshes = [];
    model.traverse((node) => {
      if (!node.isMesh) return;
      // Flat facets: the source normals are smooth; recompute per-triangle.
      if (node.geometry && node.geometry.index) {
        node.geometry = node.geometry.toNonIndexed();
        node.geometry.computeVertexNormals();
      }
      node.material = materialFor(node.material);
      node.frustumCulled = false;
      meshes.push(node);
    });
    meshes.forEach(addOutline);

    pivot = new THREE.Group();
    pivot.add(model);
    scene.add(pivot);
    buildGround();

    if (softwareGL && !FORCE_3D) {
      fallback("Software WebGL · poster shown", "KIT STILL");
      return;
    }

    introStart = nowSec();
    enter("intro");
    setLabel("KIT WAKING");
    setNote("Native 3D · WebGL");
    stage.classList.add("has-3d", "is-live");
    started = true;
    startLoop();
  }

  function renderOnce() {
    if (!renderer || !scene || !camera) return;
    renderer.render(scene, camera);
  }

  /* ---------- Animation ---------- */
  function easeOutCubic(p) {
    return 1 - Math.pow(1 - p, 3);
  }

  function tick(now) {
    if (!running) return;
    if (!renderer || !scene || !camera) {
      stopLoop();
      return;
    }
    raf = window.requestAnimationFrame(tick);

    // Cap to 30fps; the motion is slow enough that 60 adds cost, not life.
    if (now - lastRender < FRAME_MS - 1) return;
    lastRender = now;

    const dt = Math.min(0.05, Math.max(0.001, (now - lastNow) / 1000));
    lastNow = now;
    t += dt;

    if (!visible || document.hidden) return;

    // State timing uses wall clock, not accumulated frames: a slow device
    // must not stretch the 1.5s intro into half a minute.
    const clock = now / 1000;
    const introP = Math.min(1, (clock - introStart) / 1.5);
    const introEase = easeOutCubic(introP);
    const reacting = clock - reactAt < 0.95;
    const reactP = reacting ? Math.max(0, (clock - reactAt) / 0.95) : 0;
    const attentive = clock < attentionUntil;
    const breathe = Math.sin(t * 1.6) * 0.006;

    // Whole-body attention: lean gently toward the pointer.
    const targetYaw = attentive ? pointerX * 0.34 : Math.sin(t * 0.42) * 0.055;
    const targetPitch = attentive ? -pointerY * 0.09 : 0;
    currentYaw += (targetYaw - currentYaw) * Math.min(1, dt * 4.2);
    currentPitch += (targetPitch - currentPitch) * Math.min(1, dt * 4.2);

    const scrollTilt = Math.min(1.2, window.scrollY / Math.max(1, window.innerHeight));
    const idleBob = Math.sin(t * 1.35) * 0.038;
    const hop = reacting ? Math.sin(Math.min(1, reactP) * Math.PI) * 0.42 : 0;
    const introLift = (1 - introEase) * -0.85;

    if (pivot) {
      pivot.position.y = idleBob + hop + introLift - scrollTilt * 0.16;
      pivot.rotation.y = currentYaw + (1 - introEase) * 0.65 + (reacting ? Math.sin(reactP * Math.PI) * 0.22 : 0);
      pivot.rotation.x = currentPitch + scrollTilt * 0.035;
    }

    if (model) {
      const squish = reacting ? 1 - Math.sin(reactP * Math.PI) * 0.06 : 1;
      const scale = (0.86 + introEase * 0.14) * (1 + breathe);
      model.scale.set(scale / Math.sqrt(squish), scale * squish, scale / Math.sqrt(squish));
    }

    if (ground) {
      ground.scale.setScalar(1 + (hop > 0 ? hop * 0.14 : 0));
      ground.material.opacity = 0.85 - Math.min(0.45, hop * 0.8);
    }

    // Deterministic state machine: every change passes through a short
    // transition state, which is also the interpolation window above.
    if (state === "transition" && clock >= transitionUntil) state = pendingState;
    const desired = reacting ? "react" : attentive ? "attention" : introP < 1 ? "intro" : "idle";
    if (state === "transition") {
      if (desired !== pendingState) {
        pendingState = desired;
        transitionUntil = clock + 0.28;
      }
    } else if (desired !== state) {
      enter(desired);
    }

    // State label (deterministic, no flicker).
    if (state === "reduced-motion") setLabel("KIT STILL");
    else if (reacting) setLabel("KIT HAPPY");
    else if (attentive) setLabel("KIT WATCHING");
    else if (introP < 1) setLabel("KIT WAKING");
    else setLabel("KIT ONLINE");

    renderer.render(scene, camera);
  }

  function startLoop() {
    if (running || dead || reduce() || (softwareGL && !FORCE_3D)) return;
    running = true;
    lastNow = performance.now();
    lastRender = lastNow;
    raf = window.requestAnimationFrame(tick);
  }

  function stopLoop() {
    running = false;
    if (raf) window.cancelAnimationFrame(raf);
    raf = 0;
  }

  /* ---------- Input + lifecycle ---------- */
  function onCue(event) {
    if (!started || dead || reduce() || (softwareGL && !FORCE_3D)) return;
    const action = event.detail && event.detail.action;
    const clock = nowSec();
    if (action === "react") {
      reactAt = clock;
      attentionUntil = clock + 1.1;
      startLoop();
    } else if (action === "attention") {
      attentionUntil = clock + 1.4;
      startLoop();
    } else if (action === "idle") {
      attentionUntil = 0;
      startLoop();
    }
  }

  document.addEventListener("grims:mascot", onCue);

  if (finePointer.matches) {
    stage.addEventListener(
      "pointermove",
      (event) => {
        if (reduce() || !started) return;
        const rect = stage.getBoundingClientRect();
        pointerX = Math.max(-1, Math.min(1, ((event.clientX - rect.left) / rect.width) * 2 - 1));
        pointerY = Math.max(-1, Math.min(1, ((event.clientY - rect.top) / rect.height) * 2 - 1));
        attentionUntil = nowSec() + 0.75;
        startLoop();
      },
      { passive: true }
    );
    stage.addEventListener("pointerleave", () => {
      pointerX = 0;
      pointerY = 0;
    });
  }

  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        visible = entries[0].isIntersecting;
        if (visible) startLoop();
        else stopLoop();
      },
      { rootMargin: "120px 0px" }
    );
    io.observe(stage);
  }

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stopLoop();
    else if (visible) startLoop();
  });

  let resizeTimer = 0;
  function onResize() {
    if (!renderer || !camera) return;
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(() => {
      const w = Math.max(1, stage.clientWidth);
      const h = Math.max(1, stage.clientHeight);
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      fitCamera();
      if (!running) renderOnce();
    }, 80);
  }
  window.addEventListener("resize", onResize);
  if ("ResizeObserver" in window) new ResizeObserver(onResize).observe(stage);

  /* ---------- Boot ---------- */
  async function init() {
    if (booted || booting || dead) return;

    if (reduce()) {
      posterStill("Reduced motion · poster shown");
      return;
    }

    const lite = constrainedDevice();
    if (lite) {
      fallback(lite, "KIT STILL");
      return;
    }

    if (!FORCE_3D) {
      const check = webglStatus();
      if (!check.ok) {
        fallback(check.reason + " · poster shown", "KIT STILL");
        return;
      }
    }

    booting = true;
    try {
      THREE = await import("three");
      const { GLTFLoader } = await import("./vendor/loaders/GLTFLoader.js");

      renderer = new THREE.WebGLRenderer({
        canvas,
        alpha: true,
        antialias: true,
        powerPreference: "high-performance",
      });
      softwareGL = detectSoftware(renderer.getContext());
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
      renderer.setSize(Math.max(1, stage.clientWidth), Math.max(1, stage.clientHeight), false);
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.toneMapping = THREE.NoToneMapping;
      renderer.setClearColor(0x000000, 0);

      canvas.addEventListener(
        "webglcontextlost",
        (event) => {
          event.preventDefault();
          fallback("WebGL context lost · poster shown");
        },
        false
      );

      scene = new THREE.Scene();
      camera = new THREE.PerspectiveCamera(30, 1, 0.1, 60);
      fitCamera();

      scene.add(new THREE.AmbientLight(new THREE.Color("#f5f3ee"), 0.75));
      const key = new THREE.DirectionalLight(new THREE.Color("#ffffff"), 2.0);
      key.position.set(4, 6, 6);
      scene.add(key);
      const rim = new THREE.DirectionalLight(new THREE.Color(BRAND.fur), 1.25);
      rim.position.set(-5, 3, -4);
      scene.add(rim);

      const loader = new GLTFLoader();
      loader.load(
        MODEL_URL,
        (gltf) => {
          if (dead) return;
          try {
            settleModel(gltf);
            booted = !dead;
          } catch (error) {
            console.error("GRIMS mascot: scene setup failed", error);
            fallback("3D scene unavailable · poster shown");
          }
        },
        undefined,
        () => fallback("Model unavailable · poster shown")
      );
    } catch (error) {
      console.error("GRIMS mascot: initialisation failed", error);
      fallback("WebGL unavailable · poster shown");
    } finally {
      booting = false;
    }
  }

  function posterStill(reason) {
    stage.classList.remove("has-3d");
    stage.classList.add("is-fallback");
    setLabel("KIT STILL");
    setNote(reason || "Reduced motion · poster shown");
  }

  function webglStatus() {
    try {
      const probe = document.createElement("canvas");
      const attrs = { failIfMajorPerformanceCaveat: true, powerPreference: "high-performance" };
      const gl = probe.getContext("webgl2", attrs) || probe.getContext("webgl", attrs);
      if (!gl) return { ok: false, reason: "No GPU WebGL" };
      const ext = gl.getExtension("WEBGL_debug_renderer_info");
      const name = ext ? String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) || "") : "";
      gl.getExtension("WEBGL_lose_context")?.loseContext();
      if (/swiftshader|llvmpipe|softpipe|software/i.test(name)) {
        return { ok: false, reason: "Software WebGL" };
      }
      return { ok: true };
    } catch {
      return { ok: false, reason: "WebGL unavailable" };
    }
  }

  function detectSoftware(gl) {
    try {
      const ext = gl.getExtension("WEBGL_debug_renderer_info");
      const name = (ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)) ||
        gl.getParameter(gl.RENDERER) || "";
      return /swiftshader|llvmpipe|softpipe|software|basic render/i.test(String(name));
    } catch {
      return false;
    }
  }

  function schedule() {
    if ("requestIdleCallback" in window) {
      window.requestIdleCallback(() => init(), { timeout: 1200 });
    } else {
      window.setTimeout(() => init(), 120);
    }
  }

  function afterLoad() {
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver(
        (entries) => {
          if (entries[0].isIntersecting) {
            io.disconnect();
            schedule();
          }
        },
        { rootMargin: "240px 0px" }
      );
      io.observe(stage);
    } else {
      schedule();
    }
  }

  setLabel("LOADING KIT");
  setNote(reduce() ? "Static poster · reduced motion" : "Lazy-loaded · poster first");

  if (document.readyState === "complete") afterLoad();
  else window.addEventListener("load", afterLoad, { once: true });

  reduceMotion.addEventListener?.("change", () => {
    if (reduce()) {
      stopLoop();
      state = "reduced-motion";
      posterStill("Reduced motion · poster shown");
    } else if (!dead && !booted) {
      init();
    } else if (!dead && started) {
      state = "idle";
      stage.classList.remove("is-fallback");
      stage.classList.add("has-3d");
      setNote("Native 3D · WebGL");
      startLoop();
    }
  });
})();
