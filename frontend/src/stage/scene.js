import {
  CanvasTexture,
  Color,
  DoubleSide,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  PerspectiveCamera,
  PlaneGeometry,
  Raycaster,
  Scene,
  ShaderMaterial,
  Vector2,
  Vector3,
  WebGLRenderer,
} from "three";
import { closestAngle, printLeaves, seatArticles, seatPlace, sheetFragment, sheetVertex } from "./archive.js";
import { GROUND, Page, PAGE } from "./page.js";
import { isStill, setPaused } from "../utils/motion.js";

const LIGHTS = {
  dark: { sky: "#050506", sheet: "#7a7872", lit: "#f6f4ef", rim: "#3d5a8c", ink: "#1d1d20", night: 1 },
  light: { sky: "#f4f4f6", sheet: "#a9a7a1", lit: "#ffffff", rim: "#b9c3d8", ink: "#26262a", night: 0 },
};

const STAND = GROUND + PAGE.height / 2 + 0.07;

/**
 * Each page of the site: how far the camera stands, how the picture is shifted (as a share of the
 * window, right and up), how quiet the archive is, and where the pages stand. `slot` gets the place
 * of a page in the row, counted from the one in front. `narrow` is for phones and tablets.
 */
const VIEWS = {
  cover: {
    distance: 8.6,
    shift: [0, 0],
    hush: 0.85,
    shown: 3,
    slot: (k) => ({ ...fan(k), y: STAND - 2.35 + (k ? -0.12 : 0), lean: -0.1 }),
    narrow: { distance: 10.5, shown: 3, slot: (k) => ({ ...fan(k), y: STAND - 3.1, lean: -0.1 }) },
  },
  home: { distance: 8.4, shift: [0, -0.1], hush: 0.92, shown: 5, slot: fan, narrow: { distance: 11, shift: [0, -0.04], shown: 3 } },
  results: {
    distance: 8,
    shift: [0.255, -0.03],
    hush: 0.88,
    shown: 5,
    slot: (k) => (k < 0 ? aside(k) : { ...stack(k), x: k * 0.62 - 0.35 }),
    narrow: { distance: 14.5, shift: [0, 0.145] },
  },
  document: {
    distance: 9.4,
    shift: [0.27, 0.07],
    hush: 0.75,
    shown: 1,
    slot: () => ({ ...stack(0), turn: -0.38 }),
    narrow: { distance: 13.5, shift: [0, 0.13] },
  },
  archive: { distance: 8.6, shift: [0, 0], hush: 0.9, shown: 0, slot: stack, narrow: {} },
};

/** In front the best one; the others to its right and left, in turn. */
function fan(k) {
  const side = k % 2 ? 1 : -1;
  const rank = Math.ceil(k / 2);
  return k === 0
    ? { x: 0, y: STAND, z: 1.1, turn: 0, lean: 0, size: 1, show: 1, dim: 1 }
    : { x: side * (0.75 + rank * 1.5), y: STAND, z: 0.9 - rank * 1.25, turn: -side * 0.5, lean: 0, size: 1, show: 1, dim: 1 - rank * 0.2 };
}

/** One behind the other, like a drawer of files. */
function stack(k) {
  return { x: 0, y: STAND, z: 1 - k * 1.05, turn: -0.22, lean: 0, size: 1, show: 1, dim: 1 - k * 0.17 };
}

/** Pages already leafed through leave towards the visitor. */
const aside = (k) => ({ x: -1.4, y: STAND - 3.4, z: 2.6 - k * 0.2, turn: 0.5, lean: 0.4, size: 1, show: 0, dim: 1 });

const EYE = 0.35; // height of the camera
const AIM = 0.1; // height of the point it looks at
const FIELD = 38; // degrees from top to bottom
const GAP = 24; // pixels between the page's text and the sheets below it

/** Without a graphics card the browser draws 3D on the processor, which is far too slow for movement. */
function drawnByProcessor(renderer) {
  const gl = renderer.getContext();
  const info = gl.getExtension("WEBGL_debug_renderer_info");
  return info !== null && /swiftshader|llvmpipe|basic render/i.test(gl.getParameter(info.UNMASKED_RENDERER_WEBGL));
}

/**
 * The 3D archive and the pages on the stage. React tells it what to show through the set... methods;
 * it draws, moves everything and reports what the pointer touches.
 */
export class Stage {
  constructor(canvas, { places, theme, onHover, onOpen }) {
    this.canvas = canvas;
    this.onHover = onHover;
    this.onOpen = onOpen;
    this.seats = seatArticles(places);
    this.byId = new Map(this.seats.map((seat) => [seat.id, seat]));

    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    this.ratio = Math.min(window.devicePixelRatio || 1, 1.75);
    if (drawnByProcessor(this.renderer)) {
      this.ratio = 0.75;
      this.giveUp();
    }
    this.scene = new Scene();
    this.camera = new PerspectiveCamera(FIELD, 1, 0.1, 80);
    this.raycaster = new Raycaster();

    this.uniforms = {
      uTurn: { value: 0 },
      uClock: { value: 0 },
      uTime: { value: 1 },
      uOrigin: { value: 0 },
      uWave: { value: isStill() ? 0 : 1 },
      uRatio: { value: 1 },
      uHush: { value: 1 },
      uNight: { value: 1 },
      uPointer: { value: new Vector2(9, 9) },
      uLamp: { value: new Vector3(-3, 5, 4) },
    };
    for (const name of ["Sky", "Sheet", "Lit", "Rim", "Ink"]) this.uniforms[`u${name}`] = { value: new Color() };
    this.applyTheme(theme, true);
    this.buildArchive();

    this.pages = new Map();
    this.row = [];
    this.contents = new Map();
    this.front = null;
    this.view = VIEWS.home;
    this.now = { distance: 15, shiftX: 0, shiftY: 0, hush: 1, leanX: 0, leanY: 0 };
    this.turn = 0;
    this.facing = 0; // the direction the hall should settle in
    this.dragged = 0;
    this.pointer = { x: -1, y: -1, inside: false, seen: false };
    this.clock = 0;
    this.slow = 0;
    this.above = 0; // where the text of the page ends, in pixels from the top
    this.under = 0; // how much of the window the figures at the bottom take

    this.resize = this.resize.bind(this);
    this.frame = this.frame.bind(this);
    this.listen();
    this.resize();
    this.last = performance.now();
    this.request = requestAnimationFrame(this.frame);
  }

  buildArchive() {
    const plane = new PlaneGeometry(0.7, 0.92);
    this.shape = new InstancedBufferGeometry();
    this.shape.setIndex(plane.index);
    this.shape.setAttribute("position", plane.getAttribute("position"));
    this.shape.setAttribute("uv", plane.getAttribute("uv"));
    this.shape.instanceCount = this.seats.length;
    const seats = new Float32Array(this.seats.length * 3);
    for (const seat of this.seats) seats.set([seat.angle, seat.radius, seat.y], seat.number * 3);
    this.shape.setAttribute("aSeat", new InstancedBufferAttribute(seats, 3));
    this.from = new InstancedBufferAttribute(new Float32Array(this.seats.length), 1);
    this.to = new InstancedBufferAttribute(new Float32Array(this.seats.length), 1);
    this.shape.setAttribute("aFrom", this.from);
    this.shape.setAttribute("aTo", this.to);
    this.shape.setAttribute("aLeaf", new InstancedBufferAttribute(new Float32Array(this.seats.length), 1));
    this.leaves = new CanvasTexture(printLeaves());
    this.leaves.anisotropy = this.renderer.capabilities.getMaxAnisotropy();
    this.uniforms.uLeaves = { value: this.leaves };
    this.paint = new ShaderMaterial({
      uniforms: this.uniforms,
      vertexShader: sheetVertex,
      fragmentShader: sheetFragment,
      side: DoubleSide,
    });
    const mesh = new Mesh(this.shape, this.paint);
    mesh.frustumCulled = false;
    mesh.renderOrder = -100;
    this.scene.add(mesh);
  }

  /** [article, strength] for every match, best first. */
  setMatches(matches) {
    // Whatever is on screen becomes the new starting point.
    const part = Math.min(1, Math.max(0, this.uniforms.uTime.value * 1.4 - 0.2));
    for (let i = 0; i < this.seats.length; i += 1) this.from.array[i] += (this.to.array[i] - this.from.array[i]) * part;
    this.to.array.fill(0);
    let best = null;
    // Only the best ones turn: with hundreds of matches the whole hall would light up.
    for (const [id, strength] of matches.slice(0, 80)) {
      const seat = this.byId.get(id);
      if (!seat) continue;
      best ??= seat;
      // BM25 scores lie close together; cubing keeps the light for the matches near the best one.
      this.to.array[seat.number] = strength ** 3;
    }
    this.from.needsUpdate = true;
    this.to.needsUpdate = true;
    this.uniforms.uTime.value = isStill() ? 9 : 0;
    this.touch();
    if (!best) return;
    this.uniforms.uOrigin.value = best.angle;
    this.dragged = 0;
    // The shelf of the best match comes into view, beside its page rather than hidden behind it.
    this.facing = closestAngle(0.42 - best.angle, this.turn);
  }

  /** The pages that step forward, in order. */
  setPages(pages) {
    this.row = pages.map(({ doc_id: id }) => id);
    this.contents = new Map(pages.map((content) => [content.doc_id, content]));
    for (const [id, page] of this.pages) if (this.contents.has(id)) page.print(this.contents.get(id));
    this.arrange();
  }

  /** A new page starts at its seat in the archive. */
  fetchPage(id) {
    const page = new Page(id, this.uniforms, this.renderer.capabilities.getMaxAnisotropy());
    page.place(this.seatOf(id));
    page.print(this.contents.get(id));
    page.fresh = true;
    this.pages.set(id, page);
    this.scene.add(page.group);
  }

  setFront(id) {
    this.front = id;
    this.arrange();
  }

  setView(name) {
    this.view = VIEWS[name] ?? VIEWS.home;
    this.arrange();
  }

  /** The fonts may arrive after the first page was printed. */
  reprint(pages) {
    for (const page of this.pages.values()) page.printed = undefined;
    this.setPages(pages);
  }

  /** `test` tells whether the page hides the stage completely, so drawing can pause. */
  setCovered(test) {
    this.covered = test;
  }

  seatOf(id) {
    const seat = this.byId.get(id);
    if (!seat) return { x: 0, y: STAND, z: -9, turn: 0, size: 0.4, show: 0 };
    const { x, y, z, angle } = seatPlace(seat, this.turn);
    return { x, y, z, turn: Math.atan2(Math.sin(-angle), Math.cos(-angle)), lean: 0, size: 0.3, show: 0, dim: 1 };
  }

  /** While nothing moves by itself, the picture is only drawn for a moment after a change. */
  touch() {
    this.awake = performance.now() + 400;
  }

  arrange() {
    this.touch();
    const view = this.seen();
    const start = Math.max(0, this.row.indexOf(this.front));
    for (const id of this.row.slice(start, start + view.shown)) if (!this.pages.has(id)) this.fetchPage(id);
    for (const [id, page] of this.pages) {
      const k = this.row.indexOf(id) - start;
      // The page before the one in front is still on its way out.
      const shown = this.row.includes(id) && k < view.shown && view.shown > 0 && (k >= 0 || this.view === VIEWS.results);
      page.leaving = !shown;
      if (shown) {
        page.goal = { ...page.now, ...this.below(view, view.slot(k)) };
        if (page.fresh) page.wait = Math.max(0, k) * 0.07;
        page.fresh = false;
        page.sheet.renderOrder = 60 - k * 4;
        page.mirror.renderOrder = 59 - k * 4;
        page.shadow.renderOrder = 58 - k * 4;
      } else {
        page.goal = { ...page.now, ...this.seatOf(id) };
      }
    }
  }

  seen() {
    return this.width < 1024 ? { ...this.view, ...this.view.narrow } : this.view;
  }

  /** The height in the scene that appears `pixel` below the top of the window, at depth z. */
  heightAt(pixel, z, { distance, shift }) {
    const pitch = Math.atan((EYE - AIM) / distance);
    const up = (1 - 2 * (pixel / this.height + shift[1])) * Math.tan((FIELD * Math.PI) / 360);
    const rise = up * Math.cos(pitch) - Math.sin(pitch);
    const reach = Math.cos(pitch) + up * Math.sin(pitch);
    return EYE + (rise / reach) * (distance - z);
  }

  /**
   * On the home page the sheets stand between the text above them and the line of figures below,
   * whole, however low the window is: they shrink when the room is short.
   */
  below(view, slot) {
    if (!this.above || !(this.view === VIEWS.cover || this.view === VIEWS.home)) return slot;
    // The far edge of a turned sheet appears highest.
    const back = slot.z - Math.abs(Math.sin(slot.turn)) * (PAGE.width / 2) - 0.16;
    const top = this.heightAt(this.above + GAP, back, view);
    const floor = this.heightAt(this.height - this.under - GAP, slot.z, view);
    // Smaller still when the window is very low: the text above and the figures below stay clear.
    const size = Math.min(slot.size, Math.max(0.2, (top - floor) / PAGE.height));
    const half = (PAGE.height * size) / 2;
    return { ...slot, size, y: Math.max(Math.min(slot.y, top - half), floor + half) };
  }

  /** The text changes its height while the visitor types. */
  watchText() {
    const text = document.querySelector("[data-above-stage]");
    const above = text ? Math.round(text.getBoundingClientRect().bottom + window.scrollY) : 0;
    const figures = document.querySelector("[data-below-stage]");
    const under = figures ? Math.max(0, Math.round(this.height - figures.getBoundingClientRect().top)) : 0;
    if (above === this.above && under === this.under) return;
    this.above = above;
    this.under = under;
    this.arrange();
  }

  applyTheme(theme, immediately = false) {
    const { night, ...colours } = LIGHTS[theme];
    this.palette = Object.entries(colours).map(([name, value]) => [
      this.uniforms[`u${name[0].toUpperCase()}${name.slice(1)}`].value,
      new Color(value),
    ]);
    this.night = night;
    this.touch();
    if (immediately || isStill()) {
      for (const [now, wanted] of this.palette) now.copy(wanted);
      this.uniforms.uNight.value = night;
    }
  }

  listen() {
    const { canvas } = this;
    let drag = null;
    this.handlers = {
      pointermove: (event) => {
        this.pointer = { x: event.clientX, y: event.clientY, inside: event.target === canvas, seen: event.pointerType === "mouse" };
        if (!drag) return;
        this.touch();
        this.dragged = drag.dragged + (event.clientX - drag.x) * 0.0032;
        if (Math.hypot(event.clientX - drag.x, event.clientY - drag.y) > 5) drag.moved = true;
      },
      pointerdown: (event) => {
        if (event.target !== canvas || event.button !== 0) return;
        this.pointer = { x: event.clientX, y: event.clientY, inside: true, seen: event.pointerType === "mouse" };
        drag = { x: event.clientX, y: event.clientY, dragged: this.dragged, moved: false };
      },
      pointerup: (event) => {
        if (drag && !drag.moved && event.target === canvas) {
          const id = this.pick();
          if (id !== null) this.onOpen(id);
        }
        drag = null;
      },
      pointercancel: () => {
        drag = null;
      },
    };
    for (const [name, handler] of Object.entries(this.handlers)) window.addEventListener(name, handler);
    window.addEventListener("resize", this.resize);
    this.lost = (event) => event.preventDefault();
    canvas.addEventListener("webglcontextlost", this.lost);
  }

  resize() {
    const { clientWidth: width, clientHeight: height } = this.canvas.parentElement;
    if (!width || !height) return;
    this.width = width;
    this.height = height;
    this.renderer.setPixelRatio(this.ratio);
    this.renderer.setSize(width, height, false);
    this.camera.aspect = width / height;
    this.uniforms.uRatio.value = width / height;
    this.arrange();
  }

  /** The article under the pointer: a page on the stage first, then a sheet of the archive. */
  pick() {
    if (!this.pointer.inside) return null;
    const x = (this.pointer.x / this.width) * 2 - 1;
    const y = 1 - (this.pointer.y / this.height) * 2;
    this.raycaster.setFromCamera({ x, y }, this.camera);
    const sheets = [...this.pages.values()].filter((page) => !page.leaving && page.now.show > 0.5).map((page) => page.sheet);
    const [hit] = this.raycaster.intersectObjects(sheets, false);
    if (hit) return hit.object.userData.id;

    const spot = new Vector3();
    let found = null;
    let nearest = 1;
    for (const seat of this.seats) {
      const strength = this.to.array[seat.number];
      const { x: sx, y: sy, z: sz } = seatPlace(seat, this.turn);
      const closer = 1 - (Math.sqrt(strength) * 2.2) / seat.radius;
      if (sz > seat.radius * 0.55) continue;
      spot.set(sx * closer, sy, sz * closer).project(this.camera);
      if (spot.z > 1) continue;
      const across = ((spot.x - x) * this.width) / 2;
      const down = ((spot.y - y) * this.height) / 2;
      const distance = Math.hypot(across, down) / (16 + 14 * strength);
      if (distance < nearest) {
        nearest = distance;
        found = seat;
      }
    }
    return found?.id ?? null;
  }

  moveCamera(seconds) {
    const { now } = this;
    const view = this.seen();
    const still = isStill();
    const ease = still ? 1 : 1 - Math.exp(-seconds * 2.6);
    const mouse = this.pointer.seen && !still;
    const px = mouse ? (this.pointer.x / this.width) * 2 - 1 : 0;
    const py = mouse ? 1 - (this.pointer.y / this.height) * 2 : 0;

    now.distance += (view.distance - now.distance) * ease;
    now.shiftX += (view.shift[0] - now.shiftX) * ease;
    now.shiftY += (view.shift[1] - now.shiftY) * ease;
    now.hush += (view.hush - now.hush) * ease;
    now.leanX += (px - now.leanX) * ease;
    now.leanY += (py - now.leanY) * ease;
    this.uniforms.uHush.value = now.hush;

    this.camera.position.set(now.leanX * 0.55, EYE + now.leanY * 0.25, now.distance);
    this.camera.lookAt(0, AIM, 0);
    // The light follows the pointer.
    this.uniforms.uLamp.value.set(-2.2 + now.leanX * 7, 3.4 + now.leanY * 3.5, 5.5);
    this.uniforms.uPointer.value.set(mouse && this.pointer.inside ? px : 9, py);

    const drift = Math.sin(this.clock * 0.07) * 0.16;
    this.turn += (this.facing + this.dragged + drift - this.turn) * (still ? 1 : 1 - Math.exp(-seconds * 1.7));
    this.uniforms.uTurn.value = this.turn;

    this.camera.setViewOffset(this.width, this.height, -now.shiftX * this.width, now.shiftY * this.height, this.width, this.height);
    this.camera.updateMatrixWorld();
  }

  movePages(seconds) {
    const still = isStill();
    for (const [id, page] of this.pages) {
      page.move(seconds, still);
      if (!page.leaving && !still) {
        // Breathing, and a slight turn towards the pointer.
        page.group.position.y += Math.sin(this.clock * 0.9 + page.id) * 0.018;
        page.group.rotation.y += this.now.leanX * 0.1;
        page.group.rotation.x -= this.now.leanY * 0.04;
      }
      if (page.gone) {
        this.scene.remove(page.group);
        page.dispose();
        this.pages.delete(id);
      }
    }
  }

  frame(time) {
    this.request = requestAnimationFrame(this.frame);
    const passed = time - this.last;
    this.last = time;
    if (this.covered?.()) return;
    const still = isStill();
    this.watchText();
    if (still !== this.wasStill) this.touch();
    this.wasStill = still;
    if (still && time > this.awake) {
      this.look();
      return;
    }

    const seconds = Math.min(0.1, Math.max(0, passed) / 1000);
    if (!still) this.clock += seconds;
    this.uniforms.uClock.value = this.clock;
    this.uniforms.uWave.value += ((still ? 0 : 1) - this.uniforms.uWave.value) * (still ? 1 : Math.min(1, seconds * 2));
    this.uniforms.uTime.value += seconds;

    const blend = 1 - Math.exp(-seconds * 5);
    for (const [now, wanted] of this.palette) now.lerp(wanted, blend);
    this.uniforms.uNight.value += (this.night - this.uniforms.uNight.value) * blend;
    this.renderer.setClearColor(this.uniforms.uSky.value);

    this.moveCamera(seconds);
    this.movePages(seconds);
    this.renderer.render(this.scene, this.camera);

    this.look();
    if (!still) this.watchSpeed(passed);
  }

  /** Tells what the pointer is on, once for every place it goes to. */
  look() {
    if (this.pointer === this.looked) return;
    this.looked = this.pointer;
    const id = this.pick();
    this.canvas.style.cursor = id === null ? "grab" : "pointer";
    const loose = id !== null && (!this.pages.has(id) || this.pages.get(id).leaving) && this.pointer.seen;
    this.onHover(loose ? id : null, this.pointer.x, this.pointer.y);
  }

  /** On a slow graphics chip, fewer pixels keep the movement smooth. If that isn't enough, it stops. */
  watchSpeed(passed) {
    // Starting up is slow on every computer. Later, a single long frame can mean that the tab was in the background.
    if (this.clock < 4) return;
    this.slow = passed > 40 ? this.slow + Math.min(passed, 350) : Math.max(0, this.slow - passed * 4);
    if (this.slow < 1200) return;
    this.slow = 0;
    const hopeless = passed > 200; // no graphics card: fewer pixels alone won't help
    if (this.ratio > 0.75) {
      this.ratio = hopeless ? 0.75 : Math.max(0.75, this.ratio * 0.65);
      this.resize();
    }
    if ((hopeless || (this.ratio === 0.75 && passed > 70)) && !this.gaveUp) {
      this.giveUp();
    }
  }

  /** Stops the movement, once only. */
  giveUp() {
    this.gaveUp = true;
    setPaused(true);
  }

  dispose() {
    cancelAnimationFrame(this.request);
    for (const [name, handler] of Object.entries(this.handlers)) window.removeEventListener(name, handler);
    window.removeEventListener("resize", this.resize);
    this.canvas.removeEventListener("webglcontextlost", this.lost);
    for (const page of this.pages.values()) page.dispose();
    for (const part of [this.shape, this.paint, this.leaves, this.renderer]) part.dispose();
  }
}
