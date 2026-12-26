/* Symplectic leaves, computed in the browser.
 *
 * On R^3 with the bracket {x,y} = e z, {y,z} = x, {z,x} = y, the function C = (x^2 + y^2 + e z^2)/2 commutes with
 * everything. Its level surfaces are made of the symplectic leaves: spheres for e = 1, the dual of so(3); cylinders for
 * e = 0, the dual of e(2); hyperboloids and cones for e = -1, the dual of sl(2,R).
 * The light follows the Hamiltonian flow of H = (a x^2 + b y^2 + c z^2)/2, that is p' = grad H x grad C.
 * For e = 1 these are Euler's equations of a free rigid body. */
(() => {
  const A = 1, B = 1.9, C = 3, HEIGHT = 1.75;
  const LEVELS = [0.3, 0.8, 1.5, 2.5, 0, -0.45]; /* values of 2C; the last two exist only for e < 0 */
  const SHARE = [0.1, 0.18, 0.27, 0.33, 0.06, 0.06];
  const VERT = `#version 300 es
  precision highp float;
  layout(location=0) in vec2 corner; layout(location=1) in vec4 p; layout(location=2) in vec4 q; layout(location=3) in vec4 m; layout(location=4) in float fq;
  uniform mat3 rot; uniform vec2 size, centre; uniform float scale, width;
  out float t, level, fade, period, phase, depth, side;
  vec3 proj(vec3 v) { vec3 r = rot * v; float k = 5.6 / (5.6 - r.z); return vec3(centre + r.xy * k * scale, r.z); }
  void main() {
    vec3 a = proj(p.xyz), b = proj(q.xyz); vec2 d = b.xy - a.xy; float l = max(length(d), 1e-4); d /= l; vec2 n = vec2(-d.y, d.x);
    vec3 c = corner.x < .5 ? a : b; depth = c.z; float w = width * (1. + .35 * c.z);
    vec2 px = c.xy + n * corner.y * w + d * (corner.x < .5 ? -.4 : .4);
    gl_Position = vec4(px / size * 2. - 1., 0., 1.);
    t = corner.x < .5 ? p.w : q.w; fade = corner.x < .5 ? m.y : fq; level = m.x; period = m.z; phase = m.w; side = corner.y;
  }`;
  const FRAG = `#version 300 es
  precision highp float;
  in float t, level, fade, period, phase, depth, side; out vec4 o; uniform vec3 ramp[4]; uniform float time;
  void main() {
    float s = mod(time + phase * period, period) - t; if (s < 0.) s += period;
    float light = exp(-s * 1.5) * (1. - exp(-(period - s) * 9.)), x = clamp(level, 0., 1.) * 3.;
    vec3 c = x < 1. ? mix(ramp[0], ramp[1], x) : x < 2. ? mix(ramp[1], ramp[2], x - 1.) : mix(ramp[2], ramp[3], x - 2.);
    float near = smoothstep(-2.1, 1.7, depth), a = fade * (.13 + .2 * near + light * (.35 + .65 * near)) * (1. - side * side * .55);
    o = vec4(mix(c, vec3(1.), light * .45) * a, a);
  }`;
  const rng = (s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const smooth = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };

  function orbits(count, steps) { /* start points: a level of C, a height and an angle, the same for every e */
    const r = rng(7), seeds = []; LEVELS.forEach((c, k) => { const n = Math.round(count * SHARE[k]); for (let i = 0; i < n; i++) seeds.push([c, k, 2 * ((i + r()) / n) - 1, r() * 2 * Math.PI, r()]); });
    const data = new Float32Array(seeds.length * steps * 13), LEN = 3.1, h = LEN / steps, P = new Float64Array(3), K = new Float64Array(3);
    const vel = (x, y, z, e, out) => { const u = (B * e - C) * y * z, v = (C - A * e) * x * z, w = (A - B) * x * y, l = Math.sqrt(u * u + v * v + w * w) || 1e-9; out[0] = u / l; out[1] = v / l; out[2] = w / l; return l; };
    const start = (c, u, f, e) => { /* returns the height, or null when this leaf does not exist */
      let z; if (c > 0) z = u * (e > 0 ? Math.min(HEIGHT, Math.sqrt(c / e)) : HEIGHT); else { if (e > -0.02) return null; const lo = Math.sqrt(c / e); if (lo > HEIGHT) return null; z = Math.sign(u) * (lo + (HEIGHT - lo) * Math.abs(u)); }
      const s = Math.sqrt(Math.max(0, c - e * z * z)); P[0] = s * Math.cos(f); P[1] = s * Math.sin(f); P[2] = z; return true; };
    return { data, instances: seeds.length * steps, fill(e) {
      let o = 0; const T = new Float64Array(steps + 1), X = new Float64Array((steps + 1) * 4), k2 = new Float64Array(3), k3 = new Float64Array(3), k4 = new Float64Array(3);
      for (const [c, k, u, f, ph] of seeds) {
        if (start(c, u, f, e) === null) { data.fill(0, o, o + steps * 13); o += steps * 13; continue; }
        const weak = k > 3 ? smooth(-e * 3) : 1; let t = 0;
        for (let i = 0; i <= steps; i++) {
          const end = Math.min(i, steps - i) / steps; X[4 * i] = P[0]; X[4 * i + 1] = P[1]; X[4 * i + 2] = P[2];
          X[4 * i + 3] = weak * smooth(end * 7) * smooth((HEIGHT + 0.12 - Math.abs(P[2])) * 3.2); T[i] = t;
          const l = vel(P[0], P[1], P[2], e, K), g = h / 2; t += Math.min(h / l, 0.25);
          vel(P[0] + g * K[0], P[1] + g * K[1], P[2] + g * K[2], e, k2); vel(P[0] + g * k2[0], P[1] + g * k2[1], P[2] + g * k2[2], e, k3); vel(P[0] + h * k3[0], P[1] + h * k3[1], P[2] + h * k3[2], e, k4);
          for (let j = 0; j < 3; j++) P[j] += h / 6 * (K[j] + 2 * k2[j] + 2 * k3[j] + k4[j]);
        }
        const level = [0, 0.33, 0.66, 1, 0.5, 0.15][k], period = T[steps] + 0.6;
        for (let i = 0; i < steps; i++) { const a = 4 * i; data[o] = X[a]; data[o + 1] = X[a + 1]; data[o + 2] = X[a + 2]; data[o + 3] = T[i]; data[o + 4] = X[a + 4]; data[o + 5] = X[a + 5]; data[o + 6] = X[a + 6]; data[o + 7] = T[i + 1]; data[o + 8] = level; data[o + 9] = X[a + 3]; data[o + 10] = period; data[o + 11] = ph; data[o + 12] = X[a + 7]; o += 13; }
      }
    } };
  }

  const still = matchMedia('(prefers-reduced-motion: reduce)');
  function scene(box) {
    const canvas = document.createElement('canvas'); canvas.setAttribute('aria-hidden', 'true');
    const gl = canvas.getContext('webgl2', { alpha: true, antialias: true, premultipliedAlpha: true, powerPreference: 'low-power' }); if (!gl) { box.classList.add('no-gl'); return null; }
    const make = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; }, prog = gl.createProgram();
    gl.attachShader(prog, make(gl.VERTEX_SHADER, VERT)); gl.attachShader(prog, make(gl.FRAGMENT_SHADER, FRAG)); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { box.classList.add('no-gl'); return null; }
    box.prepend(canvas); gl.useProgram(prog); const U = (n) => gl.getUniformLocation(prog, n), u = Object.fromEntries(['rot', 'size', 'centre', 'scale', 'width', 'time', 'ramp'].map((n) => [n, U(n)]));
    const small = Math.min(innerWidth, innerHeight) < 600, set = orbits(+box.dataset.orbits || (small ? 230 : 430), 84);
    const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, -1, 1, -1, 0, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, set.data.byteLength, gl.DYNAMIC_DRAW);
    [[1, 4, 0], [2, 4, 16], [3, 4, 32], [4, 1, 48]].forEach(([i, n, off]) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 52, off); gl.vertexAttribDivisor(i, 1); });
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const S = { e: +(box.dataset.e ?? 1), yaw: 0.5, tilt: 0.42, spin: 0.09, time: 40, seen: true, paused: still.matches, dirty: true, dt: 0 }; let shown = null, W = 0, H = 0, dpr = 1, last = 0, frame = 0;
    const size = () => { dpr = Math.min(devicePixelRatio || 1, 2); W = Math.max(1, Math.round(box.clientWidth * dpr)); H = Math.max(1, Math.round(box.clientHeight * dpr)); canvas.width = W; canvas.height = H; S.dirty = true; ask(); };
    const paint = () => { const s = getComputedStyle(document.documentElement), v = []; for (let i = 1; i < 5; i++) { const h = s.getPropertyValue('--leaf' + i).trim(); v.push(...[1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16) / 255)); } gl.uniform3fv(u.ramp, v); S.dirty = true; ask(); };
    function draw(now) {
      frame = 0; const dt = Math.min(0.05, (now - last) / 1000 || 0); last = now; if (S.step) S.step(dt);
      if (!S.paused) { S.time += dt * 0.8; if (!S.held) S.yaw += dt * S.spin; }
      if (shown !== S.e) { set.fill(S.e); gl.bufferSubData(gl.ARRAY_BUFFER, 0, set.data); shown = S.e; }
      const cy = Math.cos(S.yaw), sy = Math.sin(S.yaw), ct = Math.cos(S.tilt), st = Math.sin(S.tilt);
      /* the axis z points up on the screen */
      gl.uniformMatrix3fv(u.rot, false, [cy, st * sy, -ct * sy, -sy, st * cy, -ct * cy, 0, ct, st]);
      const wide = W / H > 1.15 && box.dataset.side !== 'middle', band = box.dataset.side === 'band';
      gl.uniform2f(u.size, W, H); gl.uniform2f(u.centre, W * (band ? 0.78 : wide ? 0.68 : 0.5), H * (band || box.dataset.side === 'middle' ? 0.5 : wide ? 0.555 : 0.7)); gl.uniform1f(u.scale, band ? Math.max(H * 0.36, W * 0.1) : Math.min(W * (wide ? 0.2 : 0.27), H * (wide ? 0.235 : box.dataset.side === 'middle' ? 0.27 : 0.2)) * (1 - 0.19 * smooth((1 - S.e) / 1.2) - 0.07 * Math.max(0, -S.e)));
      gl.uniform1f(u.width, 1.05 * dpr); gl.uniform1f(u.time, S.time); gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, set.instances);
      S.dirty = false; if (S.seen && (!S.paused || S.step || S.dirty)) ask();
    }
    function ask() { if (!frame && S.seen) frame = requestAnimationFrame(draw); }
    new ResizeObserver(size).observe(box); new IntersectionObserver((l) => { S.seen = l[l.length - 1].isIntersecting; last = performance.now(); ask(); }).observe(box);
    document.addEventListener('visibilitychange', () => { last = performance.now(); if (!document.hidden) ask(); });
    let at = null; canvas.addEventListener('pointerdown', (ev) => { at = [ev.clientX, ev.clientY]; S.held = true; canvas.setPointerCapture(ev.pointerId); });
    canvas.addEventListener('pointermove', (ev) => { if (!at) return; S.yaw += (ev.clientX - at[0]) * 0.008; S.tilt = Math.max(-1.5, Math.min(1.5, S.tilt + (ev.clientY - at[1]) * 0.006)); at = [ev.clientX, ev.clientY]; ask(); });
    for (const n of ['pointerup', 'pointercancel']) canvas.addEventListener(n, () => { at = null; S.held = false; });
    size(); paint(); return { S, ask, paint };
  }
  const all = [...document.querySelectorAll('[data-leaves]')].map((b) => ({ box: b, s: scene(b) }));

  /* ---------- season: the colours of the site ---------- */
  const seasons = document.querySelectorAll('[data-season-to]'), mark = () => seasons.forEach((b) => b.setAttribute('aria-pressed', b.dataset.seasonTo === document.documentElement.dataset.season));
  seasons.forEach((b) => b.addEventListener('click', () => { document.documentElement.dataset.season = b.dataset.seasonTo; try { sessionStorage.setItem('season', b.dataset.seasonTo); } catch (e) { /* not kept */ } mark(); all.forEach((x) => x.s && x.s.paint()); })); mark();

  /* ---------- the first page: from hyperboloids to spheres, then the reader decides ---------- */
  const slider = document.getElementById('shape'), words = document.getElementById('shape-words'), main = all.find((x) => x.box.id === 'hero'), pause = document.getElementById('pause');
  if (!slider || !main) return; if (!main.s) { document.querySelector('.controls').hidden = true; return; }
  const { S, ask } = main.s, tell = (e) => { const k = e > 0.03 ? 'up' : e < -0.03 ? 'down' : 'zero'; words.querySelectorAll('p').forEach((p) => { p.hidden = p.dataset.k !== k; }); document.querySelectorAll('[data-e-to]').forEach((b) => b.setAttribute('aria-pressed', Math.abs(+b.dataset.eTo - e) < 0.03)); };
  const go = (to, time) => { const from = S.e; let t = 0; if (still.matches || S.paused) { S.e = to; slider.value = to; tell(to); ask(); return; } S.step = (dt) => { t += dt / time; S.e = from + (to - from) * smooth(t); slider.value = S.e; tell(S.e); if (t >= 1) { S.e = to; S.step = null; } }; ask(); };
  slider.addEventListener('input', () => { S.step = null; let e = +slider.value; if (Math.abs(e) < 0.03) e = 0; S.e = e; tell(e); ask(); });
  document.querySelectorAll('[data-e-to]').forEach((b) => b.addEventListener('click', () => go(+b.dataset.eTo, 1.6)));
  const stop = pause.textContent, label = () => { pause.textContent = S.paused ? pause.dataset.play : stop; }; pause.addEventListener('click', () => { S.paused = !S.paused; label(); ask(); }); label();
  if (still.matches) { S.e = 1; slider.value = 1; tell(1); } else { S.e = -1; tell(-1); setTimeout(() => { if (!S.step && S.e === -1) go(1, 4.2); }, 900); }
  window.leaves = main.s;
})();
