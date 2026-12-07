// Fast colour-manhwa recap engine (shared by pc_recap = real comic panels, pc_manhwa = redrawn art).
// One full-bleed 9:16 image per beat, a cut about every second, 1–3 word captions mid-frame, kana sound effects, HUD cards, punch-in + shake on every cut.
import { clamp, lerp, seg, ss, eo, hash, TAU } from '/core/lib.js';
// start({ mode: 'B', imgOf: beat => path of its image, endLines: [3 credit lines], end: {title1, title2, sub1, sub2}, base })
// mode 'B' = full-bleed redrawn art (the normal case); mode 'A' = crops cut from a real comic (needs beat.crop/f1/f2 and images that are wide strips)
export async function start({ mode, imgOf, endLines, end = { title1: 'THE END', title2: '', sub1: '', sub2: '' }, base = '' }) {
  const W = 1080, H = 1920, FPS = 30;
  const cv = document.getElementById('c'), g = cv.getContext('2d');
  await Promise.all([document.fonts.load('120px Dela'), document.fonts.load('700 80px Fredoka')]);
  const J = async f => (await fetch(base + f)).json();
  const BE = await J('beats.json'), WD = (await J('words.json')).words;
  const loadImg = src => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => { console.log('missing', src); r(null); }; i.src = src; });
  const NOEND = end === false;   // config end_card: false = no end card and no title at the end, just the last panel and a short tail
  const beats = BE.beats, DUR = BE.dur + (NOEND ? .8 : 2.2); window.DUR = DUR;
  // camera preset from config.json (copied into beats.json by make_beats.py): 'push' = every shot is a push-in, measured on a reference Short: total zoom per shot 1.55-2.2x (median 1.86), 60% of it in the first half (ease-out), no punch or shake
  // HARD RULE: the reference push camera is the default even when config.json has no camera block; only camera.preset 'legacy' (render.sh --allow-off-style) turns it off
  const CAM = BE.camera && BE.camera.preset === 'legacy' ? null : Object.assign({ preset: 'push', zoom: [1.9, 2.1], ease: 'ref' }, BE.camera || {});
  const IM = {}; await Promise.all(beats.map(async b => { const k = imgOf(b); if (k && !(k in IM)) IM[k] = await loadImg(base + k); }));
  const END = BE.dur;   // narration end; the end card shows from the last beat's start

  // —— captions: 1–3 uppercase words, break on punctuation ——
  const chunks = []; { let cur = []; for (const w of WD) { cur.push(w); const last = /[.,?!;:]$/.test(w.text); if (cur.length >= 3 || last || (cur.length === 2 && w.text.length > 7)) { chunks.push(cur); cur = []; } } if (cur.length) chunks.push(cur); }
  chunks.forEach((c, i) => { c.t0 = c[0].start; c.t1 = chunks[i + 1] ? chunks[i + 1][0].start : c[c.length - 1].end + .25; c.text = c.map(w => w.text.replace(/[.,?!;:]+$/, '')).join(' ').toUpperCase(); });

  const beatAt = t => { let i = 0; for (let k = 0; k < beats.length; k++) if (t >= beats[k].t0) i = k; return i; };
  // sub-cuts: a beat longer than 2.4 s gets a second, tighter angle
  const subOf = (b, t) => { const d = b.t1 - b.t0; if (!CAM && d > 2.4 && t >= b.t0 + d * .5) return { k: 1, ts: b.t0 + d * .5, te: b.t1 }; return { k: 0, ts: b.t0, te: d > 2.4 ? b.t0 + d * .5 : b.t1 }; };

  function drawImage(im, fx, fy, z, shk) {
    const w = im.width, h = im.height, cover = Math.max(W / w, H / h);
    g.save();
    if (cover > 3.3) {   // wide strip: keep the full width in a band, blurred copy behind
      g.filter = 'blur(40px) brightness(.55)'; const s2 = Math.max(W / w, H / h) * 1.3; g.drawImage(im, W / 2 - w * s2 / 2, H / 2 - h * s2 / 2, w * s2, h * s2); g.filter = 'none';
      const s = W / w * z, dw = w * s, dh = h * s, ox = dw > W ? -clamp(fx * dw - W / 2, 0, dw - W) : (W - dw) / 2; g.drawImage(im, ox, H / 2 - dh / 2, dw, dh);
    } else {
      const s = cover * z, vw = W / s, vh = H / s; const cx = clamp(fx * w, vw / 2, w - vw / 2), cy = clamp(fy * h, vh / 2, h - vh / 2);
      g.drawImage(im, cx - vw / 2, cy - vh / 2, vw, vh, 0, 0, W, H);
    }
    g.restore();
  }
  // radial speed lines (boil at 12 fps)
  function speedLines(t, a) {
    const seed = Math.floor(t * 12); g.save(); g.globalAlpha = a; g.fillStyle = '#fff';
    for (let i = 0; i < 64; i++) { const an = i / 64 * TAU + hash(i + seed * 7) * .06, r0 = 520 + hash(i * 3 + seed) * 260, r1 = 1400, w = .01 + hash(i * 5 + seed) * .018; g.beginPath(); g.moveTo(W / 2 + Math.cos(an - w) * r1, H / 2 + Math.sin(an - w) * r1); g.lineTo(W / 2 + Math.cos(an) * r0, H / 2 + Math.sin(an) * r0 * 1.15); g.lineTo(W / 2 + Math.cos(an + w) * r1, H / 2 + Math.sin(an + w) * r1); g.fill(); }
    g.restore();
  }
  const SFXCOL = ['#43c6ff', '#ffd23f', '#ff4fa3', '#ff8a2b', '#7dff6b'];
  const FAST = new Set(['ヒュンッ', 'ダダダ', 'ヒューン', 'ガバッ', 'ドーン', 'ヒュウゥ', 'ゴゴゴ', 'ワーワー']);
  const FLASH = new Set(['ドーン', 'ガーン', 'ゴゴゴ', 'ジャバー', 'ダダダ']);
  function sfx(str, b, t) {
    const u = t - b.t0 - .05, life = Math.min(1.5, (b.t1 - b.t0) + .5); if (u < 0 || u > life) return;
    const side = b.n % 2 ? 1 : -1, hz = mode === 'A' || ([...str].length <= 3 && str.length <= 4), x = mode === 'A' ? W / 2 + side * 120 : hz ? (side > 0 ? 740 : 340) : (side > 0 ? 900 : 180), y0 = mode === 'A' ? 1330 + hash(b.n * 3) * 120 : 250 + hash(b.n * 3) * 90, size = mode === 'A' ? Math.min(150, 860 / ([...str].length * .92)) : 150, col = SFXCOL[b.n % SFXCOL.length], seed = Math.floor(t * 12);
    const chars = [...str], a = 1 - clamp((u - (life - .2)) / .2);
    g.save(); g.globalAlpha = a; g.font = `${size}px Dela`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.translate(x, y0); g.rotate(side * .1);
    const horiz = hz;
    chars.forEach((ch, i) => {
      const lu = u - i * .05; if (lu < 0) return; const sc = lerp(2, 1, clamp(lu / .1)) + Math.sin(clamp(lu / .25) * Math.PI) * .1, jx = (hash(i + seed * 3) - .5) * 4, jy = (hash(i * 2 + seed * 5) - .5) * 4;
      const px = horiz ? (i - (chars.length - 1) / 2) * size * .92 : 0, py = horiz ? 0 : i * size * .98;
      g.save(); g.translate(px + jx, py + jy); g.rotate((hash(i * 7 + b.n) - .5) * .25); g.scale(sc, sc); g.lineJoin = 'round';
      g.lineWidth = size * .26; g.strokeStyle = '#101018'; g.strokeText(ch, 0, 0); g.lineWidth = size * .16; g.strokeStyle = '#fff'; g.strokeText(ch, 0, 0); g.fillStyle = col; g.shadowColor = col; g.shadowBlur = 24; g.fillText(ch, 0, 0); g.restore();
    });
    g.restore();
  }
  function hud(text, b, t) {
    const u = t - b.t0 - .1, life = Math.min(2.2, b.t1 - b.t0 + .6); if (u < 0 || u > life) return;
    const [title, main] = text.split('|'), warn = /WARN|BOSS|ELIM/.test(title), gold = /1ST/.test(title), col = gold ? '#ffd23f' : warn ? '#ff5a3c' : '#43d9ff';
    const k = eo(clamp(u / .15)), a = 1 - clamp((u - (life - .2)) / .2), w = 900, h = 250, x = W / 2 - w / 2, y = 200 + (1 - k) * -40;
    g.save(); g.globalAlpha = a * k; g.fillStyle = 'rgba(8,12,28,.82)'; g.strokeStyle = col; g.lineWidth = 8; g.shadowColor = col; g.shadowBlur = 30;
    g.beginPath(); g.roundRect(x, y, w, h, 18); g.fill(); g.stroke(); g.shadowBlur = 0;
    g.strokeStyle = col; g.lineWidth = 3; g.globalAlpha = a * k * .6; g.beginPath(); g.roundRect(x + 14, y + 14, w - 28, h - 28, 12); g.stroke();
    g.globalAlpha = a * k * .12; g.fillStyle = col; for (let yy = y + 20; yy < y + h - 20; yy += 8) g.fillRect(x + 20, yy, w - 40, 2);
    g.globalAlpha = a * k; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = col; g.font = '700 44px Fredoka'; g.fillText('[' + title + ']', W / 2, y + 78);
    g.fillStyle = '#fff'; let fs = 74; g.font = `700 ${fs}px Fredoka`; while (g.measureText(main).width > w - 80 && fs > 36) { fs -= 4; g.font = `700 ${fs}px Fredoka`; } g.fillText(main, W / 2, y + 170); g.restore();
  }
  function caption(t) {
    const c = chunks.find(c => t >= c.t0 && t < c.t1); if (!c || t > END + .2) return;
    const u = t - c.t0, k = clamp(u / .09), sc = lerp(1.3, 1, eo(k)), y = !NOEND && beatAt(t) === beats.length - 1 ? H * .83 : H * .53;
    g.save(); g.translate(W / 2, y); g.scale(sc, sc); g.textAlign = 'center'; g.textBaseline = 'middle';
    let fs = 96; g.font = `700 ${fs}px Fredoka`; while (g.measureText(c.text).width > 940 && fs > 40) { fs -= 4; g.font = `700 ${fs}px Fredoka`; }
    g.lineJoin = 'round'; g.shadowColor = 'rgba(0,0,0,.6)'; g.shadowBlur = 18; g.shadowOffsetY = 6; g.lineWidth = fs * .2; g.strokeStyle = '#0a0a0f'; g.strokeText(c.text, 0, 0); g.shadowBlur = 0; g.shadowOffsetY = 0; g.fillStyle = '#fff'; g.fillText(c.text, 0, 0); g.restore();
  }
  function endCard(t, b) {
    const u = t - b.t0, a = clamp(u / .35); g.save();
    const grd = g.createLinearGradient(0, 0, 0, H); grd.addColorStop(0, `rgba(10,8,30,${.88 * a})`); grd.addColorStop(1, `rgba(40,12,50,${.94 * a})`); g.fillStyle = grd; g.fillRect(0, 0, W, H);
    g.globalAlpha = a; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    const pop = (s, y, fs, col, t0) => { const k = eo(clamp((u - t0) / .2)); g.save(); g.globalAlpha = a * k; g.translate(W / 2, y); g.scale(lerp(1.25, 1, k), lerp(1.25, 1, k)); g.font = `700 ${fs}px Fredoka`; g.lineWidth = fs * .16; g.strokeStyle = '#0a0a0f'; g.strokeText(s, 0, 0); g.fillStyle = col; g.fillText(s, 0, 0); g.restore(); };
    const E = end; pop(E.title1, 640, 170, '#ffd23f', .1); pop(E.title2, 810, 150, '#ff8a2b', .25); pop(E.sub1, 980, 48, '#fff', .4); pop(E.sub2, 1070, 46, '#43d9ff', .55);
    g.globalAlpha = a * clamp((u - .6) / .3); g.font = '700 34px Fredoka'; g.fillStyle = '#d9d4ee'; endLines.forEach((s, i) => g.fillText(s, W / 2, 1320 + i * 56)); g.restore();
  }
  function render(t) {
    g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
    const i = beatAt(t), b = beats[i], sub = subOf(b, t), last = i === beats.length - 1;
    const key = imgOf(b), im = key ? IM[key] : null, ts = sub.ts, d = sub.te - sub.ts, p = clamp((t - ts) / Math.max(d, .3));
    const punch = CAM ? 1 : 1 + .07 * Math.exp(-(t - ts) / .09), shk = CAM ? 0 : 10 * Math.exp(-(t - ts) / .07) * (sub.k ? .5 : 1), seed = Math.floor(t * 30);
    if (im && CAM) {
      // one linear push-in over the whole shot (no easing, no clamp kinks): zoom and view centre both move linearly from the whole frame to the subject
      const pp = clamp((t - b.t0) / Math.max(b.t1 - b.t0, .3)), zf = b.zoom != null ? Math.max(b.zoom, 1) : lerp(CAM.zoom[0], CAM.zoom[1], hash(b.n * 13 + 5)), fc = b.focus || [.5, .5];
      const cfx = clamp(fc[0], .5 / zf, 1 - .5 / zf), cfy = clamp(fc[1], .5 / zf, 1 - .5 / zf);
      // 'ref' = measured on the reference Short: zoom speed starts about 1.4x the average and ends about 0.7x (gentle ease-out, never stops); zoom and drift to the subject share that curve
      const ep = CAM.ease === 'ref' ? pp + .22 * pp * (1 - pp) : CAM.ease === 'ease' ? 1 - Math.pow(1 - pp, 1.32) : pp;
      const z = lerp(1, zf, ep), cx = lerp(.5, cfx, ep), cy = lerp(.5, cfy, ep);
      g.fillStyle = '#fff'; g.fillRect(0, 0, W, H); g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
      g.drawImage(im, (cx - .5 / z) * im.width, (cy - .5 / z) * im.height, im.width / z, im.height / z, 0, 0, W, H);   // plain white page, no vignette
    } else if (im) {
      const f1 = b.f1 || [.5, .5], f2 = b.f2 || f1;
      const fa = mode === 'A' ? (sub.k ? f2 : f1) : (sub.k ? (b.bf2 || [.5, .4]) : [.5, .5]);
      const fb = mode === 'A' ? (sub.k ? [f2[0] + (f2[0] - f1[0]) * .15, f2[1]] : f2) : fa;
      const z0 = sub.k ? 1.4 : 1.0, z1 = sub.k ? 1.55 : 1.1;
      g.save(); g.translate(W / 2 + (hash(seed) - .5) * shk * 2, H / 2 + (hash(seed + 9) - .5) * shk * 2); g.scale(punch, punch); g.translate(-W / 2, -H / 2);
      drawImage(im, lerp(fa[0], fb[0], p), lerp(fa[1], fb[1], p), lerp(z0, z1, ss(p)), [0, 0]); g.restore();
      // vignette
      const vg = g.createRadialGradient(W / 2, H / 2, H * .35, W / 2, H / 2, H * .75); vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,.38)'); g.fillStyle = vg; g.fillRect(0, 0, W, H);
    }
    if (b.reset && t - b.t0 < .3) { g.fillStyle = `rgba(255,255,255,${.85 * (1 - (t - b.t0) / .3)})`; g.fillRect(0, 0, W, H); }   // story restarts after the cold-open hook
    if (b.sfx && FAST.has(b.sfx)) speedLines(t, .28 * (1 - clamp((t - b.t0) / (b.t1 - b.t0 + .01)) * .5));
    if (b.sfx && FLASH.has(b.sfx) && t - b.t0 < 2 / FPS) { g.fillStyle = 'rgba(255,255,255,.85)'; g.fillRect(0, 0, W, H); }
    if (b.sfx) sfx(b.sfx, b, t);
    if (b.hud) hud(b.hud, b, t);
    if (last && !NOEND) endCard(t, b); caption(t);
  }
  window.render = render;
  window.EV = beats.flatMap(b => [{ type: 'cut', t: b.t0, n: b.n }, ...(b.sfx ? [{ type: 'sfx', t: b.t0 + .05, name: b.sfx }] : []), ...(b.hud ? [{ type: 'hud', t: b.t0 + .1 }] : [])]);
  render(1); window.READY = true;
}
