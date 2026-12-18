/** The archive: every article as one standing sheet, on the tiers of a round hall. */

const TIERS = 11;
const INNER = 11; // distance of the lowest tier from the middle of the hall
const STEP_BACK = 0.62;
const STEP_UP = 1.02;
const FLOOR = -3.4;

/**
 * Gives every article a seat. The direction comes from its place on the map, so neighbours on the
 * map are neighbours in the hall; within a column, articles near the middle of the map sit low.
 * Every seat is taken, so the hall looks even however the map is crowded.
 */
export function seatArticles(places) {
  const columns = Math.ceil(places.length / TIERS);
  const around = places
    .map(([id, x, y, title]) => ({ id, title, way: Math.atan2(y, x), far: Math.hypot(x, y) }))
    .toSorted((a, b) => a.way - b.way);
  const seats = [];
  for (let column = 0; column < columns; column += 1) {
    const stack = around.slice(column * TIERS, (column + 1) * TIERS).toSorted((a, b) => a.far - b.far);
    stack.forEach(({ id, title }, tier) => {
      seats.push({
        id,
        title,
        number: seats.length,
        angle: ((column + (tier % 2) * 0.5) / columns) * Math.PI * 2,
        radius: INNER + tier * STEP_BACK,
        y: FLOOR + tier * STEP_UP,
      });
    });
  }
  return seats;
}

/** Where a seat is while the hall is turned by `turn`. Angle 0 is straight ahead of the visitor. */
export function seatPlace(seat, turn) {
  const angle = seat.angle + turn;
  return { x: Math.sin(angle) * seat.radius, y: seat.y, z: -Math.cos(angle) * seat.radius, angle };
}

/** The same angle, written as the one closest to `near`. */
export function closestAngle(angle, near) {
  const round = Math.PI * 2;
  return angle + Math.round((near - angle) / round) * round;
}

/** Every sheet of the archive is printed with the same page. */
export const LEAVES = 1;

/**
 * A newspaper page, too small to read but plainly print: the name of the paper between two rules,
 * a heavy headline, a picture and three columns of text. White is paper, darker is ink.
 */
export function printLeaves() {
  const width = 420;
  const height = 552; // the shape of a sheet, 0.7 × 0.92
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const pen = canvas.getContext("2d");
  pen.fillStyle = "#fff";
  pen.fillRect(0, 0, width, height);
  let seed = 5;
  const next = () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
  const bar = (x, y, w, h, alpha) => {
    pen.fillStyle = `rgba(0,0,0,${alpha})`;
    pen.fillRect(x, y, w, h);
  };
  const margin = 30;
  const inner = width - margin * 2;

  // The name of the paper, between a heavy rule and a double rule.
  bar(margin, 28, inner, 4, 0.9);
  bar(margin + 70, 44, inner - 140, 26, 0.9);
  bar(margin, 82, inner, 2, 0.9);
  bar(margin, 87, inner, 1, 0.9);
  // The headline across the page.
  bar(margin, 104, inner * 0.94, 17, 0.85);
  bar(margin, 128, inner * 0.62, 17, 0.85);

  const gap = 16;
  const column = (inner - gap * 2) / 3;
  const top = 164;
  const bottom = height - 34;
  for (let c = 0; c < 3; c += 1) {
    const x = margin + c * (column + gap);
    let y = top;
    if (c < 2) {
      // The picture spans the first two columns.
      if (c === 0) bar(x, y, column * 2 + gap, 112, 0.42);
      y += 126;
    }
    if (c > 0) bar(x - gap / 2, top, 1, bottom - top, 0.35);
    while (y < bottom) {
      const lines = 4 + Math.floor(next() * 6);
      for (let i = 0; i < lines && y < bottom; i += 1) {
        bar(x, y, i === lines - 1 ? column * (0.3 + next() * 0.5) : column, 4, 0.6);
        y += 9;
      }
      y += 7;
    }
  }
  return canvas;
}

export const sheetVertex = /* glsl */ `
  attribute vec3 aSeat;  // angle, radius, height
  attribute float aFrom; // strength of the match, before and after the last search
  attribute float aTo;
  attribute float aLeaf; // which of the printed pages it shows
  uniform float uTurn, uClock, uTime, uOrigin, uWave, uRatio;
  uniform vec2 uPointer;
  varying float vStrength, vFacing, vAway, vBeam, vRise;
  varying vec2 vUv, vLeaf;
  varying vec3 vNormal2, vWorld;

  void main() {
    vUv = uv;
    vLeaf = (vec2(mod(aLeaf, ${LEAVES}.0), floor(aLeaf / ${LEAVES}.0)) + vec2(uv.x, 1.0 - uv.y)) / ${LEAVES}.0;
    float angle = aSeat.x + uTurn;

    // A new search spreads from the best match to both sides.
    float gap = abs(mod(aSeat.x - uOrigin + 3.14159, 6.28318) - 3.14159);
    float part = smoothstep(0.0, 1.0, clamp(uTime * 2.2 - gap * 0.55, 0.0, 1.0));
    float strength = mix(aFrom, aTo, part);

    // A slow wave runs around the hall and turns the sheets it passes, like a hand along a shelf.
    float beam = pow(max(cos(angle - uClock * 0.35 + (aSeat.z + 3.4) * 0.07), 0.0), 14.0);
    beam = max(beam, pow(max(cos(angle + 2.2 + uClock * 0.21), 0.0), 22.0) * 0.7) * uWave;

    vec3 seat = vec3(sin(angle) * aSeat.y, aSeat.z, -cos(angle) * aSeat.y);
    vec4 there = projectionMatrix * viewMatrix * vec4(seat, 1.0);
    vec2 off = (there.xy / there.w - uPointer) * vec2(uRatio, 1.0);
    float near = there.w > 0.0 ? exp(-dot(off, off) * 9.0) : 0.0;

    float facing = clamp(max(sqrt(strength) * 1.25, max(beam * 0.85, near)), 0.0, 1.0);
    float turn = angle + mix(0.42 + 0.12 * sin(angle * 5.0 + aSeat.z * 0.9 + uClock * 0.25 * uWave), 1.5708, facing);
    vec3 along = vec3(sin(turn), 0.0, -cos(turn));
    vec3 inward = vec3(-sin(angle), 0.0, cos(angle));

    float size = 1.0 + 0.3 * sqrt(strength) + 0.12 * near;
    // The stretch behind the visitor would stand in front of a camera that is far back.
    size *= step(-0.55, cos(angle));
    vec3 world = seat + inward * (sqrt(strength) * 2.2 + near * 0.6 + beam * 0.25);
    world += along * position.x * size;
    world.y += (position.y + 0.12 * sqrt(strength)) * size;

    vStrength = strength;
    vFacing = max(near, 0.0);
    vBeam = beam;
    vAway = angle;
    vRise = (aSeat.z + 3.4) / 10.2;
    vNormal2 = vec3(cos(turn), 0.0, sin(turn));
    vWorld = world;
    gl_Position = projectionMatrix * viewMatrix * vec4(world, 1.0);
  }
`;

export const sheetFragment = /* glsl */ `
  uniform vec3 uSky, uSheet, uLit, uRim, uInk;
  uniform float uNight, uHush;
  uniform vec3 uLamp;
  uniform sampler2D uLeaves;
  varying float vStrength, vFacing, vAway, vBeam, vRise;
  varying vec2 vUv, vLeaf;
  varying vec3 vNormal2, vWorld;

  void main() {
    vec3 toLamp = uLamp - vWorld;
    float reach = length(toLamp);
    float lamp = abs(dot(vNormal2, toLamp / reach)) * smoothstep(19.0, 3.0, reach);
    float rim = pow(abs(dot(vNormal2, normalize(vec3(-0.8, 0.0, 0.6)))), 3.0);

    // Newsprint in one even, medium tone, so every sheet reads clearly as the same page.
    // The light still moves across it, but only a little.
    vec3 color = uSheet * (0.84 + 0.2 * lamp + 0.3 * vBeam + 0.25 * vFacing);
    color += uRim * rim * 0.05 * uNight;
    color *= mix(0.9, 1.0, vUv.y); // each tier shades the feet of its sheets

    // The print. Mipmaps let it fade evenly on far sheets instead of flickering.
    float ink = 1.0 - texture2D(uLeaves, vLeaf).r;
    color = mix(color, uInk, ink * 0.85);

    float lit = smoothstep(0.0, 0.55, sqrt(vStrength));
    vec3 paper = mix(uLit * (0.86 + 0.14 * vUv.y), uInk, ink * 0.7);
    color = mix(color, paper, lit);

    // Only the top and bottom tiers fade, so the hall stays visible.
    float ends = smoothstep(0.0, 0.12, vRise) * (1.0 - smoothstep(0.8, 1.05, vRise) * 0.6);
    float depth = mix(0.85, 1.0, smoothstep(26.0, 12.0, distance(cameraPosition, vWorld)));
    color = mix(uSky, color, ends * depth * mix(uHush, 1.0, lit * 0.25));
    gl_FragColor = vec4(color, 1.0);
    #include <colorspace_fragment>
  }
`;
