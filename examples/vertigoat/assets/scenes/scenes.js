// Vertigoat's scenes, drawn as SVG in the brand's colours. Every scene is seeded: same options, same picture.
//   ridges(o)    layered alpine ridges, for places, launches and people
//   contours(o)  map contour lines around a summit, for plans, hiring, anything about finding a way
//   hairpins(o)  a mountain road from above, for releases, progress and routes
//   profile(o)   an altitude profile from your own numbers, for results
// Objects follow the same hand: flat shapes, one broken darker side away from the light, one signal orange part.
// Put your own page script in { } if its names could clash with the browser's (top, name, status).
// To make a new one: change the options (seed, peaks, route), or write another function in the same few shapes and colours.
const C = { night: "#14213D", signal: "#FF6B1A", snow: "#F7FAFC", ridge: "#2F6096", glacier: "#CFE3EF", ember: "#B84300" };

function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function mix(a, b, share) { const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); const x = p(a), y = p(b); return "#" + x.map((v, i) => Math.round(v * share + y[i] * (1 - share)).toString(16).padStart(2, "0")).join(""); }
const f = n => n.toFixed(1);
const line = pts => pts.map((p, i) => (i ? "L" : "M") + f(p[0]) + " " + f(p[1])).join("");

// A smooth line through points, as a dense list, so it can get thinner with distance
function curve(pts, n = 26) {
  const out = [], at = i => pts[Math.max(0, Math.min(pts.length - 1, i))];
  for (let i = 0; i < pts.length - 1; i++) for (let k = 0; k < n; k++) {
    const t = k / n, [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    out.push([0, 1].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t)));
  }
  return out.concat([pts[pts.length - 1]]);
}
// Stroke that tapers from w0 at the start to w1 at the end, as one filled shape
function taper(pts, w0, w1, fill) {
  const l = [], r = [];
  pts.forEach((p, i) => { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], m = Math.hypot(dx, dy) || 1, w = (w0 + (w1 - w0) * i / (pts.length - 1)) / 2;
    l.push([p[0] - dy / m * w, p[1] + dx / m * w]); r.push([p[0] + dy / m * w, p[1] - dx / m * w]); });
  const cap = (p, w) => `<circle cx="${f(p[0])}" cy="${f(p[1])}" r="${f(w / 2)}" fill="${fill}"/>`;
  return `<path d="${line(l.concat(r.reverse()))}Z" fill="${fill}"/>` + cap(pts[0], w0) + cap(pts[pts.length - 1], w1);
}
function wrap(w, h, body, bg) { return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true">${bg ? `<rect width="${w}" height="${h}" fill="${bg}"/>` : ""}${body}</svg>`; }

// layers: back to front. Each has peaks as [x, y] in shares of the frame; slopes fall away from them.
function ridges(o) {
  const { w, h, theme = "dark", seed = 7, layers, stars = theme === "dark" ? 46 : 0, starsTo = .5, quiet = [0, 0, 0, 0], over = "" } = o, r = rng(seed), dark = theme === "dark";
  const base = dark ? C.night : C.snow, u = Math.min(w, h) / 1080;
  const tones = dark ? [mix(C.ridge, C.night, .42), mix(C.ridge, C.night, .75), C.ridge, mix(C.night, "#000000", .82)] : [mix(C.glacier, C.snow, .7), mix(C.ridge, C.glacier, .3), C.ridge, C.night];
  let s = "";
  for (let i = 0; i < stars; i++) { // none behind the text: `quiet` is that area, as shares of the frame
    const x = r(), y = r() * starsTo, k = r(), a = r();
    if (!(x > quiet[0] && x < quiet[2] && y > quiet[1] && y < quiet[3])) s += `<circle cx="${f(x * w)}" cy="${f(y * h)}" r="${f((.8 + k * 1.7) * u)}" fill="${C.glacier}" opacity="${f(.25 + a * .6)}"/>`;
  }
  layers.forEach((L, li) => {
    const tone = tones[L.tone ?? li], slope = L.slope || .8, peaks = L.peaks.map(p => [p[0] * w, p[1] * h]);
    const jag = Array.from({ length: 90 }, () => r() - .5), step = w / 80;
    const y = x => { let v = Math.min(...peaks.map(p => p[1] + Math.abs(x - p[0]) * slope * (x > p[0] ? .92 : 1.08))); const near = Math.min(...peaks.map(p => Math.abs(x - p[0]))); const j = Math.floor(x / step) + 4;
      return v + (jag[(j + 90) % 90]) * Math.min(near * .16, 24 * u); };
    const xs = []; for (let x = -step; x <= w + step; x += step) xs.push(x); peaks.forEach(p => xs.push(p[0])); xs.sort((a, b) => a - b);
    const top = xs.map(x => [x, y(x)]), id = `r${seed}_${li}_${w}`;
    s += `<clipPath id="${id}"><path d="${line(top)}L${w + step} ${h}L${-step} ${h}Z"/></clipPath><g clip-path="url(#${id})"><rect width="${w}" height="${h}" fill="${tone}"/>`;
    const shade = L.shade || (dark ? mix(tone, C.night, .62) : mix(tone, C.night, .86));
    peaks.forEach((p, pi) => { // the side away from the light, with a broken edge down from the summit
      const spine = [[p[0], p[1] - 4]]; let x = p[0], yy = p[1]; let k = 0;
      while (yy < h) { const d = (34 + r() * 46) * u * (1 + k * .22); yy += d; x += (k % 2 ? 1 : -1) * d * (.38 + r() * .34) + d * .1; spine.push([x, yy]); k++; }
      const next = peaks.filter(q => q[0] > p[0]).sort((a, b) => a[0] - b[0])[0], end = next ? (p[0] + next[0]) / 2 + (next[1] - p[1]) / slope / 2 : w + 400;
      s += `<path d="${line(spine)}L${f(end - (h - p[1]) * .25)} ${h}L${f(end)} ${f(next ? p[1] + (end - p[0]) * slope * .8 : p[1])}L${f(end)} ${f(p[1] - 200)}Z" fill="${shade}"/>`;
      if (L.snow) { const c = L.snow * h, z = [[p[0], p[1] - 6], [p[0] + c * 1.15, p[1] + c * .95], [p[0] + c * .72, p[1] + c * .78], [p[0] + c * .45, p[1] + c * 1.12], [p[0] + c * .1, p[1] + c * .7], [p[0] - c * .22, p[1] + c * 1.05], [p[0] - c * .5, p[1] + c * .72], [p[0] - c * 1.0, p[1] + c * .98]];
        s += `<path d="${line(z)}Z" fill="${C.snow}"/><path d="${line([z[0], z[1], z[2], z[3], z[4], [p[0] + c * .16, p[1] + c * .4]])}Z" fill="${C.glacier}"/>`; }
    });
    s += `</g>`; if (L.over) s += L.over;
  });
  return wrap(w, h, s + over, base);
}

// summits: [x, y, height, spread] in shares of the frame. One line, `mark`, is the way up.
function contours(o) {
  const { w, h, theme = "dark", summits, levels = 15, mark = 9, clear = .45, side = "left", ink, over = "" } = o, dark = theme === "dark";
  const g = Math.max(5, Math.round(w / 260)), nx = Math.ceil(w / g) + 1, ny = Math.ceil(h / g) + 1, H = [];
  const z = (x, y) => summits.reduce((a, [sx, sy, sh, sp]) => { const dx = x - sx * w, dy = y - sy * h, d = Math.hypot(dx, dy) / (sp * Math.min(w, h)), t = Math.atan2(dy, dx); return a + sh * Math.exp(-d * d * (1 + .3 * Math.sin(3 * t + sx * 9) + .16 * Math.sin(5 * t + sy * 7))); }, 0);
  for (let j = 0; j < ny; j++) { H.push([]); for (let i = 0; i < nx; i++) H[j].push(z(i * g, j * g)); }
  const max = Math.max(...H.flat()); let s = "";
  for (let l = 1; l < levels; l++) {
    const v = max * l / levels; let d = "";
    for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const q = [H[j][i], H[j][i + 1], H[j + 1][i + 1], H[j + 1][i]], c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]], p = [];
      for (let e = 0; e < 4; e++) { const a = q[e], b = q[(e + 1) % 4]; if (a > v !== b > v) { const t = (v - a) / (b - a), A = c[e], B = c[(e + 1) % 4]; p.push([(A[0] + (B[0] - A[0]) * t) * g, (A[1] + (B[1] - A[1]) * t) * g]); } }
      for (let k = 0; k + 1 < p.length; k += 2) d += line([p[k], p[k + 1]]);
    }
    const on = l === mark, bold = l % 5 === 0;
    s += `<path d="${d}" fill="none" stroke-linecap="round" stroke="${on ? C.signal : ink || (dark ? C.glacier : C.ridge)}" stroke-width="${f((on ? 5 : bold ? 2.6 : 1.5) * Math.min(w, h) / 1080)}" opacity="${on ? 1 : (dark ? .2 : .3) + .35 * l / levels}"/>`;
  }
  const base = dark ? C.night : C.snow, dir = side === "left" ? `x1="0" x2="1" y1="0" y2="0"` : `x1="0" x2="0" y1="0" y2="1"`;
  s += `<linearGradient id="fade${w}" ${dir}><stop offset="${clear}" stop-color="${base}"/><stop offset="${Math.min(1, clear + .22)}" stop-color="${base}" stop-opacity="0"/></linearGradient><rect width="${w}" height="${h}" fill="url(#fade${w})"/>`;
  return wrap(w, h, s + over, base);
}

// path: the road's points in shares of the frame, from the near end to the far end
function hairpins(o) {
  const { w, h, theme = "light", path, near = .12, far = .035, over = "" } = o, dark = theme === "dark", m = Math.min(w, h);
  const pts = curve(path.map(p => [p[0] * w, p[1] * h]), 40), base = dark ? C.night : C.snow;
  const off = pts.map(p => [p[0] + m * .012, p[1] + m * .022]);
  let s = taper(off, near * m, far * m, dark ? mix(C.night, "#000000", .7) : mix(C.ridge, C.glacier, .35)) + taper(pts, near * m, far * m, dark ? C.ridge : C.night);
  // the centre line: dashes that shrink with distance, as on the horn in the logo
  let i = 0; while (i < pts.length - 4) { const t = i / pts.length, wd = near + (far - near) * t; let len = 0, j = i; const dash = wd * m * .75; while (j < pts.length - 1 && len < dash) { len += Math.hypot(pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]); j++; }
    s += `<path d="${line(pts.slice(i, j + 1))}" fill="none" stroke="${C.signal}" stroke-width="${f(wd * m * .1)}"/>`; let gap = 0; while (j < pts.length - 1 && gap < dash * .8) { gap += Math.hypot(pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]); j++; } i = Math.max(j, i + 1); }
  return wrap(w, h, s + over, base);
}

// values: your numbers, in order. Height is the number, so the picture is the chart.
function profile(o) {
  const { w, h, theme = "light", values, from = .5, to = .86, over = "" } = o, dark = theme === "dark", hi = Math.max(...values);
  const y = v => h * (to - (to - from) * v / hi), pts = values.map((v, i) => [w * i / (values.length - 1), y(v)]);
  const fill = dark ? C.ridge : C.glacier; let s = `<path d="${line(pts)}L${w} ${h}L0 ${h}Z" fill="${fill}"/>`;
  s += `<path d="${line(pts.map(([x, yy], i) => [x, yy + (h - yy) * (.34 + (i % 3) * .09)]))}L${w} ${h}L0 ${h}Z" fill="${dark ? mix(C.ridge, C.night, .5) : C.ridge}"/>`;
  s += `<path d="${line(pts.map(([x, yy], i) => [x, Math.min(h * .82, yy + (h - yy) * (.62 + (i % 2) * .08))]))}L${w} ${h}L0 ${h}Z" fill="${dark ? mix(C.night, "#000000", .8) : C.night}"/>`;
  s += `<path d="${line(pts)}" fill="none" stroke="${C.signal}" stroke-width="${f(Math.min(w, h) * .009)}" stroke-linejoin="round"/>`;
  return wrap(w, h, s + over, dark ? C.night : C.snow);
}

// Small things to put in a scene
const house = (x, y, k, lit) => `<g transform="translate(${f(x)} ${f(y)}) scale(${k})"><path d="M-26 0V-24L0 -46L26 -24V0Z" fill="${C.snow}"/><path d="M-34 -20L0 -50L34 -20L28 -14L0 -38L-28 -14Z" fill="${mix(C.night, "#000000", .8)}"/><rect x="-9" y="-22" width="18" height="22" fill="${lit ? C.signal : mix(C.ridge, C.night, .5)}"/></g>`;
const pin = (x, y, k) => `<g transform="translate(${f(x)} ${f(y)}) scale(${k})"><circle r="17" fill="${C.snow}"/><circle r="10" fill="${C.signal}"/></g>`;
