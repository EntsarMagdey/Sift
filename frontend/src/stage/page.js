import { CanvasTexture, DoubleSide, Group, Mesh, PlaneGeometry, ShaderMaterial, SRGBColorSpace, Vector3 } from "three";
import { markOf } from "../utils/inks.js";

export const PAGE = { width: 2.3, height: 3.1 };
export const GROUND = -1.62; // where the pages stand

const PIXELS = { width: 920, height: 1240 };
const SERIF = '"Literata Variable", Georgia, serif';
const MARGIN = 84;
const shape = new PlaneGeometry(PAGE.width, PAGE.height, 28, 1);

const vertex = /* glsl */ `
  uniform float uBend, uMirror;
  varying vec2 vUv;
  varying vec3 vSide, vWorld;
  void main() {
    vUv = uv;
    float x = position.x / ${(PAGE.width / 2).toFixed(2)};
    vec3 bent = position + vec3(0.0, 0.0, uBend * x * x);
    vec4 world = modelMatrix * vec4(bent, 1.0);
    vSide = normalize(mat3(modelMatrix) * vec3(-2.0 * uBend * x / ${(PAGE.width / 2).toFixed(2)}, 0.0, 1.0));
    world.y = mix(world.y, 2.0 * ${GROUND.toFixed(2)} - world.y, uMirror);
    vWorld = world.xyz;
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

const fragment = /* glsl */ `
  uniform sampler2D uPrint;
  uniform float uShow, uDim, uMirror, uNight;
  uniform vec3 uLamp;
  varying vec2 vUv;
  varying vec3 vSide, vWorld;
  void main() {
    if (uMirror > 0.5 && vWorld.y > ${GROUND.toFixed(2)}) discard; // a sheet that reaches below the ground has no reflection above it
    vec3 print = texture2D(uPrint, vUv).rgb;
    if (!gl_FrontFacing && uMirror < 0.5) print = vec3(0.86);
    vec3 toLamp = normalize(uLamp - vWorld);
    float light = abs(dot(vSide, toLamp));
    vec3 color = print * mix(mix(0.8, 1.0, light), mix(0.42, 1.04, light), uNight);
    color *= uDim;
    float alpha = uShow;
    if (uMirror > 0.5) alpha *= 0.2 * smoothstep(1.5, 0.0, ${GROUND.toFixed(2)} - vWorld.y);
    gl_FragColor = vec4(color, alpha);
    #include <colorspace_fragment>
  }
`;

const shadowFragment = /* glsl */ `
  uniform float uShow, uNight;
  varying vec2 vUv;
  void main() {
    vec2 off = max(abs(vUv - 0.5) - vec2(0.3), 0.0) / 0.2;
    float alpha = pow(max(0.0, 1.0 - length(off)), 2.2) * mix(0.3, 0.55, uNight) * uShow;
    gl_FragColor = vec4(0.0, 0.0, 0.0, alpha);
  }
`;

const plainVertex = /* glsl */ `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

/** One printed article, flying between its seat in the archive and the stage. */
export class Page {
  constructor(id, shared, sharpness) {
    this.id = id;
    this.canvas = document.createElement("canvas");
    this.canvas.width = PIXELS.width;
    this.canvas.height = PIXELS.height;
    this.texture = new CanvasTexture(this.canvas);
    this.texture.colorSpace = SRGBColorSpace;
    this.texture.anisotropy = sharpness;

    this.own = { uPrint: { value: this.texture }, uShow: { value: 0 }, uDim: { value: 1 }, uBend: { value: 0 } };
    const paint = (mirror) =>
      new ShaderMaterial({
        uniforms: { ...shared, ...this.own, uMirror: { value: mirror } },
        vertexShader: vertex,
        fragmentShader: fragment,
        transparent: true,
        depthWrite: mirror === 0, // a reflection never hides a sheet
        side: DoubleSide,
      });
    this.sheet = new Mesh(shape, paint(0));
    this.sheet.userData.id = id;
    this.mirror = new Mesh(shape, paint(1));
    this.shadow = new Mesh(
      shape,
      new ShaderMaterial({
        uniforms: { ...shared, ...this.own },
        vertexShader: plainVertex,
        fragmentShader: shadowFragment,
        transparent: true,
        depthWrite: false,
      }),
    );
    this.shadow.scale.set(1.5, 1.4, 1);
    this.shadow.position.set(0.05, -0.12, -0.06);
    this.group = new Group();
    this.group.add(this.shadow, this.mirror, this.sheet);
    for (const mesh of this.group.children) mesh.frustumCulled = false;

    this.now = { x: 0, y: 0, z: 0, turn: 0, lean: 0, size: 1, show: 0, dim: 1 };
    this.speed = { x: 0, y: 0, z: 0, turn: 0, lean: 0, size: 0, show: 0, dim: 0 };
    this.goal = { ...this.now };
    this.wait = 0;
    this.leaving = false;
  }

  print({ title, passage }) {
    const key = `${title}/${passage?.map((run) => `${run.group ?? ""}${run.text}`).join("") ?? ""}`;
    // A page that already shows its text keeps it when only the title is known.
    if (key === this.printed || (!passage && this.printed)) return;
    this.printed = key;
    draw(this.canvas, this.id, title, passage ?? []);
    this.texture.needsUpdate = true;
  }

  place(values) {
    Object.assign(this.now, values);
  }

  /** Springs towards the goal. The faster it flies, the more the paper bends. */
  move(seconds, instantly) {
    this.wait -= seconds;
    if (instantly) Object.assign(this.now, this.goal);
    else if (this.wait <= 0) {
      for (let left = seconds; left > 0; left -= 1 / 120) {
        const step = Math.min(left, 1 / 120);
        for (const name of Object.keys(this.now)) {
          this.speed[name] += ((this.goal[name] - this.now[name]) * 34 - this.speed[name] * 10.5) * step;
          this.now[name] += this.speed[name] * step;
        }
      }
    }
    const { now } = this;
    this.group.position.set(now.x, now.y, now.z);
    this.group.rotation.set(now.lean, now.turn, 0, "YXZ");
    this.group.scale.setScalar(Math.max(0.01, now.size));
    const flying = instantly ? 0 : Math.hypot(this.speed.x, this.speed.z) * 0.035;
    this.own.uBend.value = 0.1 + Math.min(0.75, flying);
    this.own.uShow.value = Math.min(1, Math.max(0, now.show));
    this.own.uDim.value = now.dim;
    this.group.visible = now.show > 0.01;
    this.mirror.visible = now.y > GROUND + PAGE.height * 0.4; // only a page standing on the ground is reflected in it
  }

  get gone() {
    return this.leaving && this.now.show < 0.02;
  }

  middle(target = new Vector3()) {
    return target.copy(this.group.position);
  }

  dispose() {
    this.texture.dispose();
    for (const mesh of this.group.children) mesh.material.dispose();
  }
}

/** Prints the title and the passage, with a highlighter over the query words. */
function draw(canvas, id, title, passage) {
  const pen = canvas.getContext("2d");
  const { width, height } = PIXELS;
  const room = width - MARGIN * 2;
  pen.fillStyle = "#fbfaf8";
  pen.fillRect(0, 0, width, height);
  pen.textBaseline = "alphabetic";

  let size = 116;
  let lines = [];
  for (; size >= 52; size -= 8) {
    pen.font = `600 ${size}px ${SERIF}`;
    pen.letterSpacing = `${-size * 0.025}px`;
    lines = wrap(pen, title, room);
    if (lines.length <= 4 && lines.every((line) => pen.measureText(line).width <= room)) break;
  }
  pen.fillStyle = "#111113";
  let y = MARGIN + size * 0.86;
  for (const line of lines.slice(0, 5)) {
    pen.fillText(line, MARGIN, y, room);
    y += size * 1.06;
  }
  y += 34;

  // The largest type that holds the passage: a short one fills the page instead of leaving it half empty.
  const end = height - MARGIN - 50;
  const words = readWords(passage);
  let layout;
  for (const type of [50, 46, 42, 39, 36]) {
    layout = lay(pen, words, type, y, end);
    if (!layout.cut) break;
  }
  for (const item of layout.items) {
    pen.font = item.heading ? `650 ${Math.round(layout.size * 0.62)}px "Mona Sans Variable", sans-serif` : `400 ${layout.size}px ${SERIF}`;
    pen.letterSpacing = item.heading ? `${layout.size * 0.06}px` : "0px";
    if (item.group !== undefined) {
      pen.fillStyle = markOf(item.group);
      pen.beginPath();
      pen.roundRect(item.x - 6, item.y - layout.size, item.width + 12, layout.size * 1.34, 7);
      pen.fill();
    }
    pen.fillStyle = item.heading ? "#86868b" : item.group !== undefined ? "#000000" : "#3a3a3e";
    pen.fillText(item.text, item.x, item.y);
  }

  pen.font = `500 27px "Mona Sans Variable", sans-serif`;
  pen.fillStyle = "#86868b";
  pen.fillText(`Document ${id}`, MARGIN, height - MARGIN + 14);
}

/**
 * The passage as words with their colour. Text before a paragraph separator (U+2029) is the
 * heading of a section; it is marked so it can stand on a line of its own.
 */
function readWords(passage) {
  const words = [];
  let start = 0;
  for (const run of passage) {
    const group = run.group === undefined || run.group === null ? undefined : run.group;
    const parts = run.text.split("\u2029");
    parts.forEach((part, index) => {
      if (index > 0) {
        for (const word of words.slice(start)) word.heading = true;
        words.push({ text: "", end: true });
        start = words.length;
      }
      for (const piece of part.split(/(?<=\s)/)) {
        const previous = words.at(-1);
        // A space that begins a run belongs after the word before it.
        if (!piece.trim()) {
          if (previous && !previous.end) previous.text += piece;
        } else words.push({ text: piece, group });
      }
    });
  }
  const last = words.findLast((word) => !word.end);
  if (last && !/[.!?]["\u201d]?\s*$/.test(last.text)) last.text = `${last.text.trimEnd()}\u2026`;
  return words;
}

/** Places the words at one type size. `cut` tells that they didn't all fit above `end`. */
function lay(pen, words, size, top, end) {
  const { width } = PIXELS;
  const leading = Math.round(size * 1.6);
  const items = [];
  let x = MARGIN;
  let y = top + leading * 0.75;
  for (const word of words) {
    if (word.end) {
      // A heading stands alone; the paragraph after it begins on a new line.
      x = MARGIN;
      y += leading;
      continue;
    }
    pen.font = word.heading ? `650 ${Math.round(size * 0.62)}px "Mona Sans Variable", sans-serif` : `400 ${size}px ${SERIF}`;
    pen.letterSpacing = word.heading ? `${size * 0.06}px` : "0px";
    const text = word.heading ? word.text.toUpperCase() : word.text;
    const wide = pen.measureText(text.trimEnd()).width;
    if (x + wide > width - MARGIN && x > MARGIN) {
      x = MARGIN;
      y += leading;
    }
    if (y > end) {
      // The last word that fits ends the page.
      const kept = items.findLast((item) => !item.heading);
      if (kept && !kept.text.endsWith("\u2026")) kept.text = `${kept.text.replace(/[\s,;:]+$/, "")}\u2026`;
      return { items, size, cut: true };
    }
    items.push({ text: text.trimEnd(), x, y, width: wide, group: word.group, heading: word.heading });
    x += pen.measureText(text).width;
  }
  return { items, size, cut: false };
}

function wrap(pen, text, room) {
  const lines = [];
  for (const word of text.split(" ")) {
    const longer = lines.length ? `${lines.at(-1)} ${word}` : word;
    if (lines.length && pen.measureText(longer).width <= room) lines[lines.length - 1] = longer;
    else lines.push(word);
  }
  return lines;
}
