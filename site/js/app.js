/* franceciv — la France comme une carte de jeu de stratégie.
   Rendu hexagonal sur <canvas>, données publiques (voir l'Almanach). */
(function () {
"use strict";

// ---------------------------------------------------------------- utilitaires
var $ = function (s) { return document.querySelector(s); };
var SQ3 = Math.sqrt(3);
var nf = new Intl.NumberFormat("fr-FR");
var nf1 = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 });
function fmt(n) { return nf.format(Math.round(n)); }
function fmtc(n) {
  n = Math.round(n);
  if (Math.abs(n) >= 1e9) return nf1.format(n / 1e9) + " Md";
  if (Math.abs(n) >= 1e6) return nf1.format(n / 1e6) + " M";
  if (Math.abs(n) >= 1e4) return nf.format(Math.round(n / 1e3)) + " k";
  return nf.format(n);
}
function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
function lerp(a, b, t) { return a + (b - a) * t; }
function hash(i) { var x = Math.sin(i * 12.9898) * 43758.5453; return x - Math.floor(x); }

function hex2rgb(h) {
  return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
}
function rgb2hex(c) {
  return "#" + c.map(function (v) { return ("0" + clamp(Math.round(v), 0, 255).toString(16)).slice(-2); }).join("");
}
function mix(a, b, t) {
  var A = hex2rgb(a), B = hex2rgb(b);
  return rgb2hex([lerp(A[0], B[0], t), lerp(A[1], B[1], t), lerp(A[2], B[2], t)]);
}
function shade(h, f) {
  var c = hex2rgb(h);
  return rgb2hex([c[0] * f, c[1] * f, c[2] * f]);
}
function rampAt(ramp, t) {
  t = clamp(t, 0, 1);
  var n = ramp.length - 1, i = Math.min(n - 1, Math.floor(t * n));
  return mix(ramp[i], ramp[i + 1], t * n - i);
}

// ---------------------------------------------------------------- état global
var W = null, cities = [], nation = null, lensFile = null, resFile = null, wonders = null;
var terroirs = null;
var allCom = null, allComState = 0;
var terr = null, terrFam = null;   // 0 pas charge, 1 en cours, 2 pret
var shownWonders = [];
var R, COLS, ROWS, HSP, VSP, WIDTH, HEIGHT, NCELL, HEXA;
var cityByCell = {}, resByCell = {};
var state = {
  lens: null, showRes: true, showMon: false, hover: -1, sel: null, selCity: null, lensVals: null, lensDom: null,
  showRivers: true, showDept: true, showCities: true, showDrom: true, showNames: true
};
var LAYERS = [
  { k: "showRes",    e: "\u26A1", t: "Ressources",               u: "centrales, barrages, \u00e9oliennes, solaire" },
  { k: "showMon",    e: "\ud83c\udfdb", t: "Merveilles",         u: "monuments class\u00e9s, base M\u00e9rim\u00e9e" },
  { k: "showRivers", e: "\ud83c\udf0a", t: "Rivi\u00e8res",     u: "r\u00e9seau hydrographique" },
  { k: "showDept",   e: "\u25ad", t: "Limites de d\u00e9partements", u: "et de r\u00e9gions" },
  { k: "showCities", e: "\ud83c\udfd9", t: "Noms de villes",     u: "988 communes de plus de 10 000 hab." },
  { k: "showNames",  e: "\ud83c\udff7", t: "Noms des territoires", u: "r\u00e9gions puis d\u00e9partements, en filigrane" },
  { k: "showDrom",   e: "\ud83c\udfdd", t: "Encarts outre-mer",  u: "Guadeloupe, Martinique, Guyane, R\u00e9union, Mayotte" }
];

var canvas = $("#map"), ctx = canvas.getContext("2d");
var cam = { x: 0, y: 0, s: 1 };            // centre en km, échelle px/km
var dpr = 1, VW = 0, VH = 0;
var cache = { cv: document.createElement("canvas"), key: "", x: 0, y: 0, w: 0, h: 0, s: 0 };
var cctx = cache.cv.getContext("2d");
var MARGIN = 170;                          // px de marge rendus autour du viewport

// ---------------------------------------------------------------- géométrie
function cellCentre(i) {
  var r = (i / COLS) | 0, c = i % COLS;
  return [(c + 0.5 * (r & 1)) * HSP + HSP / 2, r * VSP + R];
}
function cellAt(x, y) {
  var r = Math.round((y - R) / VSP);
  var best = -1, bd = 1e18;
  for (var rr = r - 1; rr <= r + 1; rr++) {
    if (rr < 0 || rr >= ROWS) continue;
    var c = Math.round((x - HSP / 2) / HSP - 0.5 * (rr & 1));
    for (var cc = c - 1; cc <= c + 1; cc++) {
      if (cc < 0 || cc >= COLS) continue;
      var j = rr * COLS + cc, p = cellCentre(j);
      var d = (p[0] - x) * (p[0] - x) + (p[1] - y) * (p[1] - y);
      if (d < bd) { bd = d; best = j; }
    }
  }
  return best;
}
function neighbours(i) {
  var r = (i / COLS) | 0, c = i % COLS, odd = r & 1, out = [];
  var d = [[1, 0], [-1, 0], [odd, -1], [odd - 1, -1], [odd, 1], [odd - 1, 1]];
  for (var k = 0; k < 6; k++) {
    var nc = c + d[k][0], nr = r + d[k][1];
    out.push(nc < 0 || nc >= COLS || nr < 0 || nr >= ROWS ? -1 : nr * COLS + nc);
  }
  return out;
}
var VERT = [[0, -1], [SQ3 / 2, -0.5], [SQ3 / 2, 0.5], [0, 1], [-SQ3 / 2, 0.5], [-SQ3 / 2, -0.5]];

// ---------------------------------------------------------------- couleurs
var SEA = "#1b4a68", COAST = "#2f7599", LAKE = "#3d87ac", FOREIGN = "#424a48";
var SEA_RAMP = ["#33768f", "#2e6d86", "#29647c", "#245b72", "#205368", "#1c4b5e",
                "#184455", "#153d4c", "#123644"];
var ELEV_RAMP = [
  [-10, "#7f9a57"], [80, "#8aa05b"], [200, "#97a65f"], [380, "#a6ab63"],
  [560, "#b2a866"], [760, "#bba368"], [1000, "#b99564"], [1400, "#ae8961"],
  [1800, "#a68e7c"], [2200, "#c1beb7"], [2700, "#e5e8e6"], [3600, "#f6f9f9"]
];
// grain de papier : luminance + bascule chaud/froid, quantifie pour grouper les fills
function tint(h, seed) {
  var c = hex2rgb(h);
  var a = Math.floor(hash(seed) * 7) / 6 - 0.5;
  var b = Math.floor(hash(seed * 1.7 + 11) * 5) / 4 - 0.5;
  var f = 1 + a * 0.115, w = b * 13;
  return rgb2hex([c[0] * f + w, c[1] * f + w * 0.3, c[2] * f - w * 0.55]);
}
function elevColor(e) {
  for (var i = 0; i < ELEV_RAMP.length - 1; i++) {
    if (e <= ELEV_RAMP[i + 1][0]) {
      var a = ELEV_RAMP[i], b = ELEV_RAMP[i + 1];
      return mix(a[1], b[1], (e - a[0]) / (b[0] - a[0]));
    }
  }
  return ELEV_RAMP[ELEV_RAMP.length - 1][1];
}
function landColor(e, rel, seed) {
  var col = elevColor(e);
  if (rel === 1) col = mix(col, "#7d8f4e", 0.10);
  else if (rel === 2) col = mix(col, "#9a8a6d", 0.18);
  else if (rel === 3) col = mix(col, "#eef1f1", 0.42);
  return tint(col, seed);
}
function lensColor(L, dom, v, seed) {
  if (v === null || v === undefined) return "#4d5146";
  if (L.scale === "cat") {
    var cc = L.cats && L.cats[v];
    return cc ? shade(cc.col, 0.9 + 0.16 * hash(seed)) : "#4d5146";
  }
  var t;
  if (L.scale === "log") {
    var lo = Math.log10(Math.max(dom[0], 0.3)), hi = Math.log10(Math.max(dom[1], 1));
    t = (Math.log10(Math.max(v, 0.3)) - lo) / (hi - lo);
  } else t = (v - dom[0]) / (dom[1] - dom[0] || 1);
  return shade(rampAt(L.ramp, t), 0.97 + 0.06 * hash(seed));
}
var baseCol = null, shadeF = null, seaDep = null;

// relief ombre : pente estimee sur les 6 voisins, lumiere au nord-ouest
function buildHillshade() {
  shadeF = new Float32Array(NCELL);
  var DX = HSP, DY = VSP, sdx = 3 * DX * DX, sdy = 4 * DY * DY;
  var ddx = [DX, -DX, DX / 2, -DX / 2, DX / 2, -DX / 2];
  var ddy = [0, 0, -DY, -DY, DY, DY];
  for (var i = 0; i < NCELL; i++) {
    shadeF[i] = 1;
    var wi = W.water[i];
    if (wi !== 0 && wi !== 4) continue;
    var z = W.elev[i], nb = neighbours(i), gx = 0, gy = 0, ok = 0;
    for (var k = 0; k < 6; k++) {
      var n = nb[k]; if (n < 0) continue;
      var dz = W.elev[n] - z;
      gx += dz * ddx[k]; gy += dz * ddy[k]; ok++;
    }
    if (ok < 3) continue;
    gx /= sdx; gy /= sdy;                       // metres par kilometre
    var lit = (gx + gy) * 0.5;
    shadeF[i] = Math.round((1 + clamp(lit / 45, -1, 1) * 0.22) * 40) / 40;
  }
}
function shadeHS(col, i, k) {
  if (!shadeF) return col;
  var f = 1 + (shadeF[i] - 1) * k;
  return f === 1 ? col : shade(col, f);
}

// profondeur : nombre de casiers depuis la terre la plus proche
function buildSeaDepth() {
  seaDep = new Uint8Array(NCELL);
  var q = [], head = 0, i, k, n, nb;
  for (i = 0; i < NCELL; i++) if (W.water[i] === 1 || W.water[i] === 2) seaDep[i] = 255;
  for (i = 0; i < NCELL; i++) {
    if (seaDep[i] !== 255) continue;
    nb = neighbours(i);
    for (k = 0; k < 6; k++) {
      n = nb[k];
      if (n >= 0 && W.water[n] !== 1 && W.water[n] !== 2) { seaDep[i] = 1; q.push(i); break; }
    }
  }
  while (head < q.length) {
    var c = q[head++], d = seaDep[c];
    if (d >= 9) continue;
    nb = neighbours(c);
    for (k = 0; k < 6; k++) {
      n = nb[k];
      if (n >= 0 && seaDep[n] === 255) { seaDep[n] = d + 1; q.push(n); }
    }
  }
  for (i = 0; i < NCELL; i++) if (seaDep[i] === 255) seaDep[i] = 9;
}
function seaColor(i) {
  var t = clamp((seaDep[i] - 1) / 8, 0, 1);
  return tint(rampAt(SEA_RAMP, t), i * 5.1);
}

function buildBaseColors() {
  buildHillshade(); buildSeaDepth();
  baseCol = new Array(NCELL);
  for (var i = 0; i < NCELL; i++) {
    var w = W.water[i], col;
    if (w === 1 || w === 2) col = seaColor(i);
    else if (w === 3) col = tint(LAKE, i * 4.7);
    else if (w === 4) col = shadeHS(shade(mix(landColor(W.elev[i], W.relief[i], i * 7.3), FOREIGN, 0.82), 0.62), i, 0.55);
    else col = shadeHS(landColor(W.elev[i], W.relief[i], i * 7.3), i, 1);
    baseCol[i] = col;
  }
}
function cellColor(i) {
  if (state.lens && W.water[i] === 0)
    return shadeHS(lensColor(state.lens, state.lensDom, state.lensVals[i], i * 3.1), i, 0.5);
  return baseCol[i];
}

// ---------------------------------------------------------------- caméra
var BOX = { x0: 0, y0: 0, x1: 0, y1: 0 };
function computeBox() {
  BOX.x0 = 0; BOX.y0 = 0; BOX.x1 = WIDTH; BOX.y1 = HEIGHT;
  (drom ? drom.islands : []).forEach(function (I) {
    BOX.x0 = Math.min(BOX.x0, I.ox - 26); BOX.y0 = Math.min(BOX.y0, I.oy - 34);
    BOX.x1 = Math.max(BOX.x1, I.ox + I.w + 26); BOX.y1 = Math.max(BOX.y1, I.oy + I.h + 26);
  });
}
function boxW() { return BOX.x1 - BOX.x0; }
function boxH() { return BOX.y1 - BOX.y0; }
function fitAll() {
  cam.s = Math.min((VW - 40) / boxW(), (VH - 90) / boxH());
  cam.x = (BOX.x0 + BOX.x1) / 2; cam.y = (BOX.y0 + BOX.y1) / 2;
}
function minScale() { return Math.min(VW / boxW(), VH / boxH()) * 0.85; }
function clampCam() {
  cam.s = clamp(cam.s, minScale(), 9);
  var hw = VW / cam.s / 2, hh = VH / cam.s / 2, mx = (BOX.x0 + BOX.x1) / 2, my = (BOX.y0 + BOX.y1) / 2;
  cam.x = clamp(cam.x, Math.min(BOX.x0 + hw, mx), Math.max(BOX.x1 - hw, mx));
  cam.y = clamp(cam.y, Math.min(BOX.y0 + hh, my), Math.max(BOX.y1 - hh, my));
}
function toScreen(x, y) { return [(x - cam.x) * cam.s + VW / 2, (y - cam.y) * cam.s + VH / 2]; }
function toWorld(px, py) { return [(px - VW / 2) / cam.s + cam.x, (py - VH / 2) / cam.s + cam.y]; }

// ---------------------------------------------------------------- encarts outre-mer
var drom = null;
function islGeom(I) {
  var RR = I.R * I.mag;
  return { R: RR, HS: SQ3 * RR, VS: 1.5 * RR };
}
function islCentre(I, i) {
  var g = islGeom(I), r = (i / I.cols) | 0, c = i % I.cols;
  return [I.ox + (c + 0.5 * (r & 1)) * g.HS + g.HS / 2, I.oy + r * g.VS + g.R];
}
function islCellAt(I, x, y) {
  var g = islGeom(I);
  var r = Math.round((y - I.oy - g.R) / g.VS);
  var best = -1, bd = 1e18;
  for (var rr = r - 1; rr <= r + 1; rr++) {
    if (rr < 0 || rr >= I.rows) continue;
    var c = Math.round((x - I.ox - g.HS / 2) / g.HS - 0.5 * (rr & 1));
    for (var cc = c - 1; cc <= c + 1; cc++) {
      if (cc < 0 || cc >= I.cols) continue;
      var j = rr * I.cols + cc, p = islCentre(I, j);
      var d = (p[0] - x) * (p[0] - x) + (p[1] - y) * (p[1] - y);
      if (d < bd) { bd = d; best = j; }
    }
  }
  return bd < g.R * g.R * 1.1 ? best : -1;
}
function islAt(x, y) {
  var isls = drom ? drom.islands : [];
  for (var k = 0; k < isls.length; k++) {
    var I = isls[k];
    if (x >= I.ox - 20 && x <= I.ox + I.w + 20 && y >= I.oy - 20 && y <= I.oy + I.h + 20) return I;
  }
  return null;
}
function islColor(I, i) {
  var w = I.water[i];
  if (w === 1) return SEA;
  if (w === 2) return COAST;
  if (state.lens) {
    var arr = I.lens[state.lens.id];
    if (!arr) return "#4d5146";
    return lensColor(state.lens, state.lensDom, arr[i], i * 3.1 + I.ox);
  }
  return landColor(I.elev[i], I.relief[i], i * 7.3 + I.ox);
}
function drawIslands(ctx, sx, sy) {
  var isls = (drom && state.showDrom) ? drom.islands : [];
  for (var k = 0; k < isls.length; k++) {
    var I = isls[k], g = islGeom(I);
    var x0 = sx(I.ox - 14), y0 = sy(I.oy - 14);
    var x1 = sx(I.ox + I.w + 14), y1 = sy(I.oy + I.h + 14);
    if (x1 < -40 || x0 > ctx.canvas.width || y1 < -40 || y0 > ctx.canvas.height) continue;
    ctx.save();
    ctx.fillStyle = "rgba(10,22,34,.55)";
    roundRect(ctx, x0, y0, x1 - x0, y1 - y0, 7); ctx.fill();
    ctx.strokeStyle = "rgba(201,164,92,.42)"; ctx.lineWidth = 1.1;
    roundRect(ctx, x0, y0, x1 - x0, y1 - y0, 7); ctx.stroke();
    ctx.restore();
    var groups = new Map(), rad = g.R * cam.s, grow = rad > 3 ? 1.012 : 1.04;
    for (var i = 0; i < I.water.length; i++) {
      if (I.water[i] === 1) continue;
      var col = islColor(I, i);
      var p = groups.get(col);
      if (!p) { p = new Path2D(); groups.set(col, p); }
      var ct = islCentre(I, i), cx = sx(ct[0]), cy = sy(ct[1]), rr = rad * grow;
      p.moveTo(cx, cy - rr); p.lineTo(cx + rr * SQ3 / 2, cy - rr / 2);
      p.lineTo(cx + rr * SQ3 / 2, cy + rr / 2); p.lineTo(cx, cy + rr);
      p.lineTo(cx - rr * SQ3 / 2, cy + rr / 2); p.lineTo(cx - rr * SQ3 / 2, cy - rr / 2);
      p.closePath();
    }
    groups.forEach(function (p, col) { ctx.fillStyle = col; ctx.fill(p); });
    var fs = clamp(14 * Math.pow(cam.s, 0.35), 9, 20);
    ctx.font = "600 " + fs.toFixed(1) + "px ui-serif, Georgia, serif";
    ctx.fillStyle = "rgba(226,208,170,.95)";
    ctx.textAlign = "left"; ctx.textBaseline = "alphabetic";
    ctx.fillText(I.nom.toUpperCase(), x0 + 3, y0 - 4);
  }
}

// ---------------------------------------------------------------- pictogrammes de terrain
// un glyphe par famille d'occupation du sol (Corine Land Cover 2018)
var TINK = {
  feuillus: "rgba(34,74,32,.58)", coniferes: "rgba(18,58,36,.62)", mixte: "rgba(26,66,34,.6)",
  broussaille: "rgba(58,88,42,.52)", champs: "rgba(104,80,26,.56)", vigne: "rgba(92,40,76,.58)",
  verger: "rgba(46,90,38,.54)", bocage: "rgba(50,84,38,.54)", prairie: "rgba(72,98,40,.56)",
  garrigue: "rgba(96,100,54,.52)", roche: "rgba(74,68,60,.6)", neige: "rgba(255,255,255,.82)",
  marais: "rgba(62,100,116,.58)", eau: "rgba(52,104,136,.52)", urbain: "rgba(58,48,40,.6)",
  carriere: "rgba(104,74,54,.54)"
};
function gTree(c, x, y, u) {           // feuillu : tronc + houppier
  c.fillRect(x - u * 0.07, y - u * 0.05, u * 0.14, u * 0.5);
  c.beginPath();
  c.arc(x, y - u * 0.3, u * 0.42, 0, 6.3);
  c.fill();
}
function gFir(c, x, y, u) {            // conifere : deux etages
  c.beginPath();
  c.moveTo(x, y - u * 0.9); c.lineTo(x + u * 0.42, y - u * 0.1); c.lineTo(x - u * 0.42, y - u * 0.1);
  c.closePath(); c.fill();
  c.beginPath();
  c.moveTo(x, y - u * 0.5); c.lineTo(x + u * 0.52, y + u * 0.42); c.lineTo(x - u * 0.52, y + u * 0.42);
  c.closePath(); c.fill();
}
function gField(c, x, y, u) {          // sillons
  c.lineWidth = Math.max(0.7, u * 0.16);
  c.beginPath();
  for (var k = -1; k <= 1; k++) {
    c.moveTo(x - u * 0.72, y + k * u * 0.4);
    c.lineTo(x + u * 0.72, y + k * u * 0.4 - u * 0.16);
  }
  c.stroke();
}
function gVine(c, x, y, u) {           // rangs de vigne
  var r = Math.max(0.55, u * 0.14);
  for (var k = -1; k <= 1; k++) for (var j = -1; j <= 1; j++) {
    c.beginPath();
    c.arc(x + j * u * 0.46, y + k * u * 0.42 - j * u * 0.1, r, 0, 6.3);
    c.fill();
  }
}
function gGrass(c, x, y, u) {          // touffe d'herbe
  c.lineWidth = Math.max(0.7, u * 0.19);
  c.beginPath();
  for (var k = -1; k <= 1; k++) {
    c.moveTo(x + k * u * 0.3, y + u * 0.34);
    c.quadraticCurveTo(x + k * u * 0.42, y + u * 0.02, x + k * u * 0.62, y - u * 0.3);
  }
  c.stroke();
}
function gBush(c, x, y, u) {           // buisson
  c.beginPath();
  c.arc(x - u * 0.26, y + u * 0.05, u * 0.3, Math.PI, 0);
  c.arc(x + u * 0.22, y + u * 0.05, u * 0.34, Math.PI, 0);
  c.lineTo(x - u * 0.56, y + u * 0.05);
  c.closePath(); c.fill();
}
function gRock(c, x, y, u) {
  c.beginPath();
  c.moveTo(x - u * 0.62, y + u * 0.42); c.lineTo(x - u * 0.12, y - u * 0.62);
  c.lineTo(x + u * 0.22, y - u * 0.12); c.lineTo(x + u * 0.66, y + u * 0.42);
  c.closePath(); c.fill();
}
function gSnow(c, x, y, u) {
  c.beginPath();
  c.moveTo(x - u * 0.68, y + u * 0.44); c.lineTo(x, y - u * 0.68); c.lineTo(x + u * 0.68, y + u * 0.44);
  c.closePath(); c.fill();
}
function gWave(c, x, y, u) {
  c.lineWidth = Math.max(0.7, u * 0.16);
  c.beginPath();
  for (var k = -1; k <= 1; k += 2) {
    c.moveTo(x - u * 0.66, y + k * u * 0.26);
    c.quadraticCurveTo(x - u * 0.22, y + k * u * 0.26 - u * 0.26, x, y + k * u * 0.26);
    c.quadraticCurveTo(x + u * 0.22, y + k * u * 0.26 + u * 0.26, x + u * 0.66, y + k * u * 0.26);
  }
  c.stroke();
}
function gHouse(c, x, y, u) {
  c.fillRect(x - u * 0.6, y - u * 0.08, u * 0.46, u * 0.5);
  c.fillRect(x + u * 0.08, y - u * 0.34, u * 0.5, u * 0.76);
  c.beginPath();
  c.moveTo(x - u * 0.66, y - u * 0.08); c.lineTo(x - u * 0.37, y - u * 0.46);
  c.lineTo(x - u * 0.08, y - u * 0.08); c.closePath(); c.fill();
}
var TGLY = {
  feuillus: gTree, verger: gTree, bocage: gTree, coniferes: gFir, mixte: gFir,
  broussaille: gBush, garrigue: gBush, champs: gField, vigne: gVine,
  prairie: gGrass, roche: gRock, neige: gSnow, marais: gWave, eau: gWave,
  urbain: gHouse, carriere: gRock
};
var TPOS = [[0, 0], [0.46, -0.27], [0.46, 0.27], [0, 0.54], [-0.46, 0.27], [-0.46, -0.27], [0, -0.54]];
function drawTerrain(c, sx, sy, r0, r1, c0, c1, rad) {
  if (!terr || rad < 7.5) return;
  var dom = terr.dom, part = terr.part;
  var al = state.lens ? 0.42 : 1;
  var u = rad * 0.27;
  c.save();
  c.lineCap = "round";
  for (var r = r0; r <= r1; r++) {
    for (var cc = c0; cc <= c1; cc++) {
      var i = r * COLS + cc, f = dom[i];
      if (f === undefined || f < 0) continue;
      var nom = terrFam[f], g = TGLY[nom];
      if (!g) continue;
      var nmax = rad >= 30 ? 7 : rad >= 19 ? 5 : rad >= 12 ? 3 : 2;
      var p = part[i];
      var n = Math.max(1, Math.round(nmax * (p >= 70 ? 1 : p >= 45 ? 0.72 : 0.45)));
      var cx = sx((cc + 0.5 * (r & 1)) * HSP + HSP / 2), cy = sy(r * VSP + R);
      c.globalAlpha = al;
      c.fillStyle = c.strokeStyle = TINK[nom] || "rgba(40,50,36,.5)";
      var off = hash(i * 1.37) * 7 | 0;
      var uu = u * (n >= 5 ? 0.62 : n >= 3 ? 0.78 : 1);
      for (var k = 0; k < n; k++) {
        var q = TPOS[(k + off) % 7];
        var jx = (hash(i * 3.1 + k) - 0.5) * rad * 0.16;
        var jy = (hash(i * 5.7 + k) - 0.5) * rad * 0.16;
        g(c, cx + q[0] * rad + jx, cy + q[1] * rad + jy, uu);
      }
      if (nom === "mixte") {              // forêt mixte : des feuillus parmi les résineux
        c.fillStyle = TINK.feuillus;
        for (k = 0; k < n; k += 2) {
          var q2 = TPOS[(k + off + 3) % 7];
          gTree(c, cx + q2[0] * rad, cy + q2[1] * rad, uu * 0.92);
        }
      }
    }
  }
  c.restore();
}

// ------------------------------------------- specialisation economique des villes
// Secteur ou la ville pese le plus par rapport a la moyenne des 988 villes
// (quotient de localisation, emplois au lieu de travail, INSEE 2022).
var SECT = {
  agriculture: ["🌾", "Agriculture"],
  agro: ["🥖", "Agroalimentaire"],
  industrie: ["🏭", "Industrie"],
  transport_mat: ["🚆", "Mat\u00e9riel de transport"],
  energie: ["⚡", "\u00c9nergie"],
  construction: ["🏗", "Construction"],
  commerce: ["🛒", "Commerce"],
  transports: ["🚛", "Transport & logistique"],
  hcr: ["🍽", "H\u00f4tels & restaurants"],
  information: ["💻", "Information & communication"],
  finance: ["🏦", "Finance & assurance"],
  immobilier: ["🏠", "Immobilier"],
  scientifique: ["🔬", "\u00c9tudes & ing\u00e9nierie"],
  soutien: ["🧰", "Services de soutien"],
  public: ["🏛", "Administration"],
  enseignement: ["🎓", "Enseignement"],
  sante: ["🏥", "Sant\u00e9 & social"],
  arts: ["🎭", "Arts & loisirs"],
  autres: ["⚙", "Autres services"]
};
var natShare = null;
function buildCitySpec() {
  var tot = {}, grand = 0, k, j;
  for (k = 0; k < cities.length; k++) {
    j = cities[k].jobs; if (!j) continue;
    for (var key in j) { tot[key] = (tot[key] || 0) + j[key]; grand += j[key]; }
  }
  if (!grand) return;
  natShare = {};
  for (key in tot) natShare[key] = tot[key] / grand;
  for (k = 0; k < cities.length; k++) {
    var c = cities[k]; j = c.jobs; if (!j) continue;
    var sum = 0;
    for (key in j) sum += j[key];
    if (sum < 400) continue;
    var bk = null, bq = 0;
    for (key in j) {
      var sh = j[key] / sum;
      if (sh < 0.035 || !natShare[key]) continue;
      var q = sh / natShare[key];
      if (q > bq) { bq = q; bk = key; }
    }
    if (bk && bq >= 1.25) { c.spec = bk; c.specq = bq; c.specsh = j[bk] / sum; }
  }
}
function specLine(c) {
  if (!c.spec) return "";
  var S = SECT[c.spec] || ["◆", c.spec];
  return "<h3>Sp\u00e9cialisation</h3><div class='spec'><i>" + S[0] + "</i><b>" + S[1] + "</b>" +
    "<em>" + nf1.format(c.specq) + "\u00d7 la moyenne</em></div>" +
    "<p class='muted'>" + nf1.format(c.specsh * 100) + "\u202f% des emplois de la commune, contre " +
    nf1.format(natShare[c.spec] * 100) + "\u202f% dans l'ensemble des villes de la carte.</p>";
}

// ------------------------------------------------------- systeme economique
// Tout vient de l'emploi au lieu de travail par secteur (NAF A38, INSEE 2023).
// natShare est calcule par buildCitySpec a partir des 988 villes ; pour les
// departements on utilise le quotient de localisation precalcule dans nation.eco.
var ECOG = [
  { k: "manuf", nom: "Industrie", emo: "\ud83c\udfed", col: "#d9823b",
    sect: ["agro", "industrie", "transport_mat"] },
  { k: "batiment", nom: "Construction & \u00e9nergie", emo: "\ud83c\udfd7", col: "#b98b55",
    sect: ["construction", "energie"] },
  { k: "marchand", nom: "Commerce, transport, tourisme", emo: "\ud83d\uded2", col: "#e0a24f",
    sect: ["commerce", "transports", "hcr"] },
  { k: "metro", nom: "Information, finance, \u00e9tudes", emo: "\ud83d\udd2c", col: "#4fa3e0",
    sect: ["information", "finance", "scientifique", "immobilier", "soutien"] },
  { k: "public", nom: "Administration, \u00e9cole, sant\u00e9", emo: "\ud83c\udfdb", col: "#8aa894",
    sect: ["public", "enseignement", "sante"] },
  { k: "agri", nom: "Agriculture", emo: "\ud83c\udf3e", col: "#7fbf3f", sect: ["agriculture"] },
  { k: "autres", nom: "Arts et autres services", emo: "\ud83c\udfad", col: "#c77fd0",
    sect: ["arts", "autres"] }
];
function ecoMix(jobs) {
  var tot = 0, k;
  for (k in jobs) tot += jobs[k];
  if (!tot) return null;
  return ECOG.map(function (G) {
    var v = 0;
    G.sect.forEach(function (x) { v += jobs[x] || 0; });
    return { G: G, v: v, p: 100 * v / tot };
  }).sort(function (a, b) { return b.v - a.v; });
}
// Profil economique d'un territoire : emplois, repartition, specialisation.
function ecoBlock(jobs, emplois, pop, deptCode) {
  if (!jobs || !nation) return "";
  var mix = ecoMix(jobs);
  if (!mix) return "";
  var tot = emplois || mix.reduce(function (a, b) { return a + b.v; }, 0);
  var h = "<h3>\u00c9conomie</h3>";
  if (pop) h += "<div class='ecohead'><span><b>" + fmt(Math.round(tot)) + "</b> emplois</span>" +
    "<span><b>" + nf1.format(100 * tot / pop) + "</b> pour 100 hab.</span></div>";
  var sp = deptCode && nation.eco && nation.eco.spec && nation.eco.spec[deptCode];
  if (sp) {
    var S = SECT[sp[0]] || ["\u25c6", nation.industries[sp[0]] || sp[0]];
    h += "<div class='spec'><i>" + S[0] + "</i><b>" + (nation.industries[sp[0]] || S[1]) + "</b>" +
      "<em>" + nf1.format(sp[1]) + "\u00d7 la moyenne</em></div>";
  }
  h += "<div class='ecomix'>";
  mix.forEach(function (m) {
    if (m.p < 0.6) return;
    h += "<div class='ecorow'><i>" + m.G.emo + "</i><b>" + m.G.nom + "</b>" +
      "<span class='ecobar'><u style='width:" + m.p.toFixed(1) + "%;background:" + m.G.col + "'></u></span>" +
      "<em>" + nf1.format(m.p) + "\u202f%</em></div>";
  });
  h += "</div><p class='muted'>Emploi au lieu de travail par secteur (NAF A38), " +
    "INSEE, recensement 2023. La sp\u00e9cialisation compare la part du secteur ici \u00e0 " +
    "sa part dans l'emploi national.</p>";
  return h;
}

// ------------------------------------------------- noms des territoires (filigrane)
// Les noms sont posés au pôle d'inaccessibilité de chaque territoire : le casier
// le plus loin de toute frontière, trouvé par un parcours en largeur depuis le bord.
var areaLab = null;
function buildAreaLabels() {
  areaLab = { reg: [], dep: [] };
  [["reg", W.reg, W.regions], ["dep", W.dept, W.departements]].forEach(function (S) {
    var key = S[0], own = S[1], tab = S[2];
    var dist = new Int16Array(NCELL), q = [], bb = [], i, k, n, nb;
    for (i = 0; i < NCELL; i++) dist[i] = -1;
    for (i = 0; i < NCELL; i++) {
      if (W.water[i] !== 0) continue;
      var g = own[i], p = cellCentre(i);
      var b = bb[g] || (bb[g] = [1e9, 1e9, -1e9, -1e9, 0]);
      if (p[0] < b[0]) b[0] = p[0];
      if (p[1] < b[1]) b[1] = p[1];
      if (p[0] > b[2]) b[2] = p[0];
      if (p[1] > b[3]) b[3] = p[1];
      b[4]++;
      nb = neighbours(i);
      for (k = 0; k < 6; k++) {
        n = nb[k];
        if (n < 0 || W.water[n] !== 0 || own[n] !== g) { dist[i] = 0; q.push(i); break; }
      }
    }
    for (var h = 0; h < q.length; h++) {
      var c0 = q[h], d0 = dist[c0];
      nb = neighbours(c0);
      for (k = 0; k < 6; k++) {
        n = nb[k];
        if (n < 0 || W.water[n] !== 0 || own[n] !== own[c0] || dist[n] >= 0) continue;
        dist[n] = d0 + 1; q.push(n);
      }
    }
    var best = [];
    for (i = 0; i < NCELL; i++) {
      if (W.water[i] !== 0 || dist[i] < 0) continue;
      var g2 = own[i];
      if (!best[g2] || dist[i] > best[g2].d) {
        var pp = cellCentre(i);
        best[g2] = { d: dist[i], x: pp[0], y: pp[1] };
      }
    }
    tab.forEach(function (t, gi) {
      var b2 = bb[gi], bs = best[gi];
      if (!b2 || !bs) return;
      areaLab[key].push({ nom: (t.nom || "").toUpperCase(), code: t.code || "",
        x: bs.x, y: bs.y, d: bs.d + 1,
        w: b2[2] - b2[0] + HSP, h: b2[3] - b2[1] + VSP, n: b2[4] });
    });
  });
}

var SERIF = '"Iowan Old Style", "Palatino Linotype", Palatino, "Hoefler Text", Georgia, serif';
function spacedText(c, txt, cx, cy, F, sp, rot) {
  c.save();
  c.translate(cx, cy);
  if (rot) c.rotate(-Math.PI / 2);
  c.font = "500 " + F.toFixed(1) + "px " + SERIF;
  c.textAlign = "left"; c.textBaseline = "middle";
  var ws = [], tot = 0, k;
  for (k = 0; k < txt.length; k++) { ws[k] = c.measureText(txt[k]).width; tot += ws[k]; }
  tot += sp * (txt.length - 1);
  var x = -tot / 2;
  for (k = 0; k < txt.length; k++) { c.fillText(txt[k], x, 0); x += ws[k] + sp; }
  c.restore();
}
function textW(c, txt, F, sp) {
  c.font = "500 " + F.toFixed(1) + "px " + SERIF;
  return c.measureText(txt).width + sp * (txt.length - 1);
}
// Les noms longs (BOURGOGNE-FRANCHE-COMTE) tiennent sur deux lignes, comme sur
// une vraie carte : on coupe au tiret ou a l'espace le plus proche du milieu.
var PARTIC = { DE: 1, DU: 1, DES: 1, D: 1, LA: 1, LE: 1, LES: 1, ET: 1, EN: 1,
  SUR: 1, SOUS: 1, AU: 1, AUX: 1, SAINT: 1, SAINTE: 1 };
function splitName(nom) {
  if (nom.length <= 13) return [nom];
  var cuts = [], k;
  for (k = 1; k < nom.length - 1; k++) if (nom[k] === "-" || nom[k] === " ") cuts.push(k);
  if (!cuts.length) return [nom];
  var mid = nom.length / 2, best = -1;
  for (k = 0; k < cuts.length; k++) {
    var g = nom.slice(0, cuts[k]), d = nom.slice(cuts[k] + 1);
    if (g.length < 3 || d.length < 3) continue;
    // une ligne ne doit pas se terminer par une particule : on coupe avant elle
    // (ILLE / ET-VILAINE, HAUTS / DE-FRANCE, SEINE / SAINT-DENIS)
    if (PARTIC[g.split(/[- ]/).pop()]) continue;
    if (best < 0 || Math.abs(cuts[k] - mid) < Math.abs(best - mid)) best = cuts[k];
  }
  if (best < 0) return [nom];
  return [nom.slice(0, best), nom.slice(best + 1)];
}
function measureAreaLabel(c, L, big) {
  var s = cam.s, lines = L.lines || (L.lines = splitName(L.nom));
  var rot = L.h > L.w * 1.5 && L.nom.length > 5 && lines.length === 1;
  var span = (rot ? L.h : L.w) * s * (lines.length > 1 ? 0.56 : 0.70);
  var lim = (rot ? VH : VW) * 0.46;
  var F = clamp(L.d * R * s * big / lines.length, 9, 48);
  var longest = lines[0], k;
  for (k = 1; k < lines.length; k++) if (lines[k].length > longest.length) longest = lines[k];
  var nat = textW(c, longest, F, 0);
  var target = Math.min(span, lim, nat * (lines.length > 1 ? 1.5 : 1.85));
  if (nat > target * 0.9) F *= target * 0.9 / nat;
  if (F < 8.5) return null;
  var sp = [], wmax = 0;
  for (k = 0; k < lines.length; k++) {
    var w0 = textW(c, lines[k], F, 0);
    sp[k] = clamp((target - w0) / Math.max(1, lines[k].length - 1), F * 0.09, F * 0.4);
    wmax = Math.max(wmax, w0 + sp[k] * (lines[k].length - 1));
  }
  var lh = F * 1.26, ht = (lines.length - 1) * lh + F;
  return { lines: lines, F: F, sp: sp, lh: lh, rot: rot,
    w: rot ? ht : wmax, h: rot ? wmax : ht };
}
function paintAreaLabel(c, M, px, py, alpha) {
  c.globalAlpha = alpha;
  c.fillStyle = "#fdf7e8";
  c.shadowColor = "rgba(6,16,24,.78)";
  c.shadowBlur = M.F * 0.55; c.shadowOffsetY = M.F * 0.06;
  var y0 = py - (M.lines.length - 1) * M.lh / 2;
  for (var k = 0; k < M.lines.length; k++) {
    if (M.rot) spacedText(c, M.lines[k], px, py, M.F, M.sp[k], true);
    else spacedText(c, M.lines[k], px, y0 + k * M.lh, M.F, M.sp[k], false);
  }
  c.shadowColor = "transparent"; c.shadowBlur = 0; c.shadowOffsetY = 0;
  c.globalAlpha = 1;
}
// L'opacite ne depend pas du zoom mais de la place que le territoire prend a
// l'ecran : le nom apparait quand il est assez grand pour etre lu et s'efface
// quand il deborde — les departements prennent alors le relais.
function labFill(L) {
  return Math.max(L.w, L.h) * cam.s / Math.max(620, VW);
}
function drawAreaNames(c, sx, sy) {
  if (!state.showNames || !areaLab) return;
  var cand = [], i, L, f, a;
  for (i = 0; i < areaLab.reg.length; i++) {
    L = areaLab.reg[i]; f = labFill(L);
    a = clamp((f - 0.035) / 0.03, 0, 1) * clamp((0.75 - f) / 0.3, 0, 1) * 0.47;
    if (a > 0.03) cand.push({ L: L, a: a, big: 1, pri: 2 });
  }
  for (i = 0; i < areaLab.dep.length; i++) {
    L = areaLab.dep[i]; f = labFill(L);
    a = clamp((f - 0.085) / 0.045, 0, 1) * clamp((1.6 - f) / 0.5, 0, 1) * 0.42;
    if (a > 0.03) cand.push({ L: L, a: a, big: 1.45, pri: 1 });
  }
  var placed = [];
  function free(x0, y0, x1, y1) {
    for (var k = 0; k < placed.length; k++) {
      var b = placed[k];
      if (x0 < b[2] && x1 > b[0] && y0 < b[3] && y1 > b[1]) return false;
    }
    return true;
  }
  // les plus grandes etiquettes passent en premier ; les autres se decalent
  // verticalement ou cedent la place, pour qu'aucun nom n'en chevauche un autre
  cand.sort(function (u, v) { return v.pri - u.pri || v.L.d - u.L.d; });
  for (i = 0; i < cand.length; i++) {
    L = cand[i].L;
    var px = sx(L.x), py = sy(L.y);
    if (px < -500 || py < -260 || px > cache.w + 500 || py > cache.h + 260) continue;
    var M = measureAreaLabel(c, L, cand[i].big);
    if (!M) continue;
    var hw = M.w / 2 + 5, hh = M.h / 2 + 3, dy = 0, ok = false;
    var tries = [0, -M.lh, M.lh, -M.lh * 2, M.lh * 2];
    for (var t = 0; t < tries.length; t++) {
      dy = tries[t];
      if (free(px - hw, py + dy - hh, px + hw, py + dy + hh)) { ok = true; break; }
    }
    if (!ok) continue;
    placed.push([px - hw, py + dy - hh, px + hw, py + dy + hh]);
    paintAreaLabel(c, M, px, py + dy, cand[i].a);
  }
}

// ---------------------------------------------------------------- rendu statique
function renderStatic() {
  var w = VW + MARGIN * 2, h = VH + MARGIN * 2;
  cache.cv.width = Math.ceil(w * dpr); cache.cv.height = Math.ceil(h * dpr);
  cache.cv.style.width = w + "px"; cache.cv.style.height = h + "px";
  cache.x = cam.x; cache.y = cam.y; cache.s = cam.s; cache.w = w; cache.h = h;
  cctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  cctx.clearRect(0, 0, w, h);
  cctx.fillStyle = SEA_RAMP[SEA_RAMP.length - 1]; cctx.fillRect(0, 0, w, h);

  var tl = [(0 - w / 2) / cam.s + cam.x, (0 - h / 2) / cam.s + cam.y];
  var br = [(w - w / 2) / cam.s + cam.x, (h - h / 2) / cam.s + cam.y];
  var r0 = clamp(Math.floor((tl[1] - R) / VSP) - 1, 0, ROWS - 1);
  var r1 = clamp(Math.ceil((br[1] - R) / VSP) + 1, 0, ROWS - 1);
  var c0 = clamp(Math.floor(tl[0] / HSP) - 1, 0, COLS - 1);
  var c1 = clamp(Math.ceil(br[0] / HSP) + 1, 0, COLS - 1);

  function sx(x) { return (x - cam.x) * cam.s + w / 2; }
  function sy(y) { return (y - cam.y) * cam.s + h / 2; }

  // 1. tuiles, groupées par couleur
  var groups = new Map();
  var rad = R * cam.s;
  var grow = rad > 3 ? 1.012 : 1.03;
  for (var r = r0; r <= r1; r++) {
    for (var c = c0; c <= c1; c++) {
      var i = r * COLS + c;
      var col = cellColor(i);
      var p = groups.get(col);
      if (!p) { p = new Path2D(); groups.set(col, p); }
      var cx = sx((c + 0.5 * (r & 1)) * HSP + HSP / 2), cy = sy(r * VSP + R);
      var rr = rad * grow;
      p.moveTo(cx, cy - rr);
      p.lineTo(cx + rr * SQ3 / 2, cy - rr / 2);
      p.lineTo(cx + rr * SQ3 / 2, cy + rr / 2);
      p.lineTo(cx, cy + rr);
      p.lineTo(cx - rr * SQ3 / 2, cy + rr / 2);
      p.lineTo(cx - rr * SQ3 / 2, cy - rr / 2);
      p.closePath();
    }
  }
  groups.forEach(function (p, col) { cctx.fillStyle = col; cctx.fill(p); });

  // 2. pictogrammes d'occupation du sol
  drawTerrain(cctx, sx, sy, r0, r1, c0, c1, rad);

  // 3. rivières
  var rv = state.showRivers ? W.rivers : [];
  cctx.lineCap = "round"; cctx.lineJoin = "round";
  for (var pass = 0; pass < 2; pass++) {
    for (var k = 0; k < rv.length; k++) {
      var riv = rv[k], rank = riv.rank;
      var wid = (rank <= 4 ? 2.4 : rank <= 6 ? 1.6 : 1.1) * clamp(cam.s * 0.9, 0.6, 3.4);
      if (rank > 5 && cam.s < 0.9) continue;
      cctx.lineWidth = pass === 0 ? wid + 2.1 : wid;
      cctx.strokeStyle = pass === 0 ? "rgba(10,28,42,.42)" : "#3f87b5";
      cctx.beginPath();
      var pts = riv.pts;
      cctx.moveTo(sx(pts[0]), sy(pts[1]));
      for (var q = 2; q < pts.length; q += 2) cctx.lineTo(sx(pts[q]), sy(pts[q + 1]));
      cctx.stroke();
    }
  }

  // 4. frontières : côte, départements, régions
  var coast = new Path2D(), dep = new Path2D(), reg = new Path2D();
  for (r = r0; r <= r1; r++) {
    for (c = c0; c <= c1; c++) {
      var ii = r * COLS + c;
      if (W.water[ii] !== 0) continue;
      var nb = neighbours(ii);
      var ccx2 = sx((c + 0.5 * (r & 1)) * HSP + HSP / 2), ccy2 = sy(r * VSP + R);
      for (var e = 0; e < 6; e++) {
        var n = nb[e];
        var va = VERT[e], vb = VERT[(e + 1) % 6];
        var x1 = ccx2 + va[0] * rad, y1 = ccy2 + va[1] * rad;
        var x2 = ccx2 + vb[0] * rad, y2 = ccy2 + vb[1] * rad;
        if (n < 0 || W.water[n] !== 0) { coast.moveTo(x1, y1); coast.lineTo(x2, y2); continue; }
        if (W.reg[n] !== W.reg[ii]) { reg.moveTo(x1, y1); reg.lineTo(x2, y2); }
        else if (W.dept[n] !== W.dept[ii]) { dep.moveTo(x1, y1); dep.lineTo(x2, y2); }
      }
    }
  }
  if (state.showDept) {
    cctx.strokeStyle = "rgba(246,236,214,.26)"; cctx.lineWidth = clamp(cam.s * 0.55, 0.6, 1.5);
    cctx.stroke(dep);
    cctx.strokeStyle = "rgba(237,214,163,.46)"; cctx.lineWidth = clamp(cam.s * 0.9, 1, 2.6);
    cctx.stroke(reg);
  }
  cctx.strokeStyle = "rgba(16,38,54,.5)"; cctx.lineWidth = clamp(cam.s * 0.8, 0.9, 2.2);
  cctx.stroke(coast);

  // 5. noms des régions / départements, en filigrane sous tout le reste
  drawAreaNames(cctx, sx, sy);

  // 6. encarts outre-mer
  drawIslands(cctx, sx, sy);

  cache.key = cacheKey();
}
function cacheKey() {
  return [cam.s.toFixed(4), state.lens ? state.lens.id : "t", VW, VH, dpr,
    state.showRivers ? 1 : 0, state.showDept ? 1 : 0, state.showDrom ? 1 : 0,
    state.showNames ? 1 : 0].join("|");
}

// ---------------------------------------------------------------- rendu dynamique
var RES_STYLE = {};
function draw() {
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, VW, VH);
  ctx.fillStyle = SEA_RAMP[SEA_RAMP.length - 1]; ctx.fillRect(0, 0, VW, VH);

  var need = cache.key !== cacheKey() ||
    Math.abs(cam.x - cache.x) * cam.s > MARGIN - 20 ||
    Math.abs(cam.y - cache.y) * cam.s > MARGIN - 20;
  if (need) renderStatic();
  var ox = VW / 2 - cache.w / 2 - (cam.x - cache.x) * cam.s;
  var oy = VH / 2 - cache.h / 2 - (cam.y - cache.y) * cam.s;
  ctx.drawImage(cache.cv, ox, oy, cache.w, cache.h);

  drawResources();
  drawWonders();
  drawCities();
  drawIslandCities();
  drawHighlight();
}

function drawIslandCities() {
  if (!state.showDrom || !state.showCities) return;
  var isls = drom ? drom.islands : [];
  for (var k = 0; k < isls.length; k++) {
    var I = isls[k], g = islGeom(I);
    var px0 = toScreen(I.ox, I.oy), px1 = toScreen(I.ox + I.w, I.oy + I.h);
    if (px1[0] < 0 || px0[0] > VW || px1[1] < 0 || px0[1] > VH) continue;
    var span = px1[0] - px0[0];
    var maxn = span < 110 ? 1 : span < 190 ? 2 : span < 320 ? 4 : I.cities.length;
    for (var n = 0; n < I.cities.length && n < maxn; n++) {
      var c = I.cities[n], p = islCentre(I, c.cell), sc = toScreen(p[0], p[1]);
      if (sc[1] < 52) continue;
      var fs = clamp(10.5 * Math.pow(cam.s, 0.3), 8.5, 15);
      ctx.font = "600 " + fs.toFixed(1) + "px ui-sans-serif, system-ui, sans-serif";
      var tw = ctx.measureText(c.nom).width, pad = 4, hh = fs + 5;
      ctx.fillStyle = "rgba(10,16,22,.84)";
      roundRect(ctx, sc[0] + 5, sc[1] - hh / 2, tw + pad * 2, hh, 3); ctx.fill();
      ctx.fillStyle = "#f2e6cc"; ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText(c.nom, sc[0] + 5 + pad, sc[1] + 0.5);
      ctx.beginPath(); ctx.arc(sc[0], sc[1], Math.max(1.6, g.R * cam.s * 0.3), 0, 6.3);
      ctx.fillStyle = "#f6ecd6"; ctx.fill();
      ctx.strokeStyle = "rgba(0,0,0,.6)"; ctx.lineWidth = 0.9; ctx.stroke();
    }
  }
}

function drawHighlight() {
  var rad = R * cam.s;
  function outline(i, col, lw) {
    var p = cellCentre(i), s = toScreen(p[0], p[1]);
    ctx.beginPath();
    for (var k = 0; k < 6; k++) {
      var v = VERT[k], x = s[0] + v[0] * rad, y = s[1] + v[1] * rad;
      k ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    }
    ctx.closePath(); ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.stroke();
  }
  if (state.sel && state.sel.kind === "dept") {
    var d = state.sel.idx;
    ctx.save(); ctx.lineWidth = clamp(cam.s * 1.3, 1.6, 4); ctx.strokeStyle = "rgba(255,226,166,.95)";
    var p = new Path2D(), tl = toWorld(-60, -60), br = toWorld(VW + 60, VH + 60);
    var r0 = clamp(Math.floor((tl[1] - R) / VSP) - 1, 0, ROWS - 1), r1 = clamp(Math.ceil((br[1] - R) / VSP) + 1, 0, ROWS - 1);
    var c0 = clamp(Math.floor(tl[0] / HSP) - 1, 0, COLS - 1), c1 = clamp(Math.ceil(br[0] / HSP) + 1, 0, COLS - 1);
    for (var r = r0; r <= r1; r++) for (var c = c0; c <= c1; c++) {
      var i = r * COLS + c; if (W.dept[i] !== d) continue;
      var nb = neighbours(i), s = toScreen((c + 0.5 * (r & 1)) * HSP + HSP / 2, r * VSP + R);
      for (var e = 0; e < 6; e++) {
        if (nb[e] >= 0 && W.dept[nb[e]] === d) continue;
        var va = VERT[e], vb = VERT[(e + 1) % 6];
        p.moveTo(s[0] + va[0] * rad, s[1] + va[1] * rad);
        p.lineTo(s[0] + vb[0] * rad, s[1] + vb[1] * rad);
      }
    }
    ctx.stroke(p); ctx.restore();
  }
  if (state.hover >= 0 && rad > 2.2) outline(state.hover, "rgba(255,255,255,.75)", 1.6);
  if (state.sel && state.sel.kind === "cell") outline(state.sel.cell, "rgba(255,226,166,.95)", 2.2);
}

// pastille de parchemin sous une icone, pour unifier les emoji
function medallion(x, y, r, tone) {
  ctx.beginPath(); ctx.arc(x, y, r, 0, 6.3);
  ctx.fillStyle = "rgba(8,14,20,.34)"; ctx.fill();
  ctx.beginPath(); ctx.arc(x, y - r * 0.08, r, 0, 6.3);
  ctx.fillStyle = tone || "rgba(240,229,203,.95)"; ctx.fill();
  ctx.lineWidth = Math.max(0.9, r * 0.15);
  ctx.strokeStyle = "rgba(46,34,18,.72)"; ctx.stroke();
}
// rang de chaque installation dans sa filiere, la plus puissante en premier
var resRank = null, resCount = null;
function buildResRank() {
  resRank = new Int32Array(resFile.items.length);
  resCount = {};
  var byType = {};
  resFile.items.forEach(function (it, i) { (byType[it.type] = byType[it.type] || []).push(i); });
  Object.keys(byType).forEach(function (t) {
    var a = byType[t];
    a.sort(function (x, y) { return (resFile.items[y].value || 0) - (resFile.items[x].value || 0); });
    a.forEach(function (i, r) { resRank[i] = r; });
    resCount[t] = a.length;
  });
}
// combien d'installations de chaque filiere sont montrees a ce niveau de zoom
var MINRES = 7;
function resShown(t) {
  var n = resCount[t] || 0;
  if (t === "nucleaire") return n;                       // les 18 sites, toujours
  var f = clamp(Math.pow(cam.s / 4.6, 1.45), 0, 1);
  return clamp(Math.round(n * f), Math.min(MINRES, n), n);
}
function drawResources() {
  if (!state.showRes || !resFile) return;
  if (!resRank) buildResRank();
  var items = resFile.items, sz = clamp(cam.s * 5.0, 10, 21);
  var lim = {};
  Object.keys(resFile.types).forEach(function (t) { lim[t] = resShown(t); });
  var grid = Object.create(null), cellpx = Math.max(10, sz * 0.92);
  ctx.save();
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  for (var k = 0; k < items.length; k++) {
    var it = items[k];
    var t = resFile.types[it.type];
    if (!t || resRank[k] >= lim[it.type]) continue;
    var s = toScreen(it.x, it.y);
    if (s[0] < -30 || s[0] > VW + 30 || s[1] < -30 || s[1] > VH + 30) continue;
    var gk = Math.round(s[0] / cellpx) + "_" + Math.round(s[1] / cellpx);
    if (grid[gk]) continue;
    grid[gk] = 1;
    ctx.globalAlpha = 1;
    medallion(s[0], s[1], sz * 0.6, "rgba(238,226,198,.96)");
    ctx.font = Math.round(sz * 0.72) + "px system-ui, 'Apple Color Emoji','Segoe UI Emoji'";
    ctx.fillText(t.emoji, s[0], s[1] - sz * 0.1);
  }
  ctx.restore();
}

var WEMO = {};
function drawWonders() {
  shownWonders = [];
  if (!state.showMon || !wonders) return;
  var sz = clamp(cam.s * 6.2, 12.5, 23);
  var step = Math.max(5.5, 44 / Math.max(cam.s, 0.18));
  var seen = Object.create(null), items = wonders.items;
  ctx.save();
  ctx.font = Math.round(sz) + "px system-ui, 'Apple Color Emoji','Segoe UI Emoji'";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.globalAlpha = 0.97;
  for (var k = 0; k < items.length; k++) {
    var it = items[k], sc = toScreen(it.x, it.y);
    if (sc[0] < -24 || sc[0] > VW + 24 || sc[1] < -24 || sc[1] > VH + 24) continue;
    var key = Math.floor(it.x / step) + "_" + Math.floor(it.y / step);
    if (seen[key]) continue;
    seen[key] = 1;
    medallion(sc[0], sc[1], sz * 0.52, "rgba(244,228,186,.96)");
    ctx.font = Math.round(sz * 0.64) + "px system-ui, 'Apple Color Emoji','Segoe UI Emoji'";
    ctx.fillText(WEMO[it.c] || "\u25C6", sc[0], sc[1] - sz * 0.08);
    shownWonders.push(it);
  }
  ctx.restore();
}

function cityFont(c) {
  var p = c.population;
  if (p > 1500000) return 16.5;
  if (p > 600000) return 14.5;
  if (p > 250000) return 13.2;
  if (p > 100000) return 12.3;
  return 11.4;
}
var POP_TONE = [[15000, "#8fae8a"], [40000, "#7fae9e"], [90000, "#79a6bd"],
  [200000, "#9c96c6"], [600000, "#c08fa8"], [1e9, "#d8b06a"]];
function popTone(p) {
  for (var k = 0; k < POP_TONE.length; k++) if (p < POP_TONE[k][0]) return POP_TONE[k][1];
  return "#d8b06a";
}
function drawCities() {
  if (!state.showCities) return;
  var boxes = [], s;
  var minPop = cam.s < 0.55 ? 200000 : cam.s < 0.9 ? 90000 : cam.s < 1.4 ? 45000 : cam.s < 2.2 ? 25000 : cam.s < 3.4 ? 16000 : 0;
  ctx.save();
  ctx.textBaseline = "middle";
  for (var k = 0; k < cities.length; k++) {
    var c = cities[k];
    if (c.population < minPop && !c.capitale) continue;
    s = toScreen(c.x, c.y);
    if (s[0] < -120 || s[0] > VW + 120 || s[1] < 52 || s[1] > VH + 40) continue;
    var fs = cityFont(c), label = c.nom;
    var pop = fmtc(c.population);
    ctx.fontVariantCaps = "normal";
    ctx.font = "600 " + (fs - 2.3).toFixed(1) + "px ui-sans-serif, system-ui, sans-serif";
    var pw = ctx.measureText(pop).width + 11;
    ctx.font = "600 " + fs + "px Georgia, 'Times New Roman', serif";
    ctx.fontVariantCaps = "small-caps";
    var tw = ctx.measureText(label).width + 13;
    var dot = clamp(2 + Math.log10(Math.max(c.population, 1000)) - 3, 2, 6.5) * clamp(cam.s * 0.7, 0.75, 1.5);
    var bh = Math.round(fs * 1.46), bw = pw + tw;
    var bx = s[0] + dot + 6, by = s[1] - bh / 2;
    var hit = false;
    for (var b = 0; b < boxes.length; b++) {
      var o = boxes[b];
      if (bx < o[0] + o[2] + 3 && bx + bw + 3 > o[0] && by < o[1] + o[3] + 2 && by + bh + 2 > o[1]) { hit = true; break; }
    }
    if (hit && !c.capitale) {
      if (cam.s > 1.5) {
        ctx.beginPath(); ctx.arc(s[0], s[1], dot * 0.55, 0, 7);
        ctx.fillStyle = "rgba(246,240,228,.6)"; ctx.fill();
      }
      continue;
    }
    boxes.push([bx, by, bw, bh]);
    // pastille sur le casier
    ctx.beginPath(); ctx.arc(s[0], s[1], dot, 0, 7);
    ctx.fillStyle = c.capitale ? "#f0d9a4" : "#f4efe3";
    ctx.fill();
    ctx.lineWidth = 1.4; ctx.strokeStyle = "rgba(20,14,6,.75)"; ctx.stroke();
    // ombre portee
    ctx.fillStyle = "rgba(6,10,16,.3)";
    roundRect(ctx, bx + 1, by + 1.6, bw, bh, 3.5); ctx.fill();
    // pastille population, a gauche, avec une pointe vers le casier
    ctx.beginPath();
    ctx.moveTo(bx - 3.6, by + bh / 2);
    ctx.lineTo(bx + 1.2, by);
    ctx.lineTo(bx + pw, by);
    ctx.lineTo(bx + pw, by + bh);
    ctx.lineTo(bx + 1.2, by + bh);
    ctx.closePath();
    ctx.fillStyle = c.capitale ? "#e7c270" : popTone(c.population);
    ctx.fill();
    // cartouche du nom
    ctx.fillStyle = "rgba(13,19,27,.9)";
    roundRect(ctx, bx + pw, by, tw, bh, 3.5); ctx.fill();
    ctx.lineWidth = 1;
    ctx.strokeStyle = c.capitale ? "rgba(236,205,140,.8)" : "rgba(0,0,0,.55)";
    roundRect(ctx, bx + pw - 0.5, by, tw + 0.5, bh, 3.5); ctx.stroke();
    // textes
    ctx.textAlign = "left";
    ctx.fontVariantCaps = "normal";
    ctx.font = "600 " + (fs - 2.3).toFixed(1) + "px ui-sans-serif, system-ui, sans-serif";
    ctx.fillStyle = "#2a1f0b";
    ctx.fillText(pop, bx + 5.5, by + bh / 2 + 0.5);
    ctx.font = "600 " + fs + "px Georgia, 'Times New Roman', serif";
    ctx.fontVariantCaps = "small-caps";
    ctx.fillStyle = c.capitale ? "#f8e7bd" : "#f0e8d6";
    ctx.fillText(label, bx + pw + 6.5, by + bh / 2 + 0.7);
    ctx.fontVariantCaps = "normal";
    if (c.capitale) {
      ctx.font = (fs - 3) + "px system-ui, sans-serif";
      ctx.fillStyle = "#f6d98f";
      ctx.fillText("\u2605", bx + pw + tw + 2.5, by + bh / 2 + 0.5);
    }
    // medaillon : secteur ou la ville est la plus specialisee
    if (c.spec && fs >= 10.5 && cam.s > 0.75) {
      var S = SECT[c.spec];
      if (S) {
        var mr = bh * 0.40, mx = bx + bw + mr + (c.capitale ? fs - 1 : 2), my = by + bh / 2;
        medallion(mx, my, mr, "rgba(236,224,196,.96)");
        ctx.font = (mr * 1.42).toFixed(1) + "px system-ui, 'Segoe UI Emoji', sans-serif";
        ctx.textAlign = "center";
        ctx.fillStyle = "#1a1308";
        ctx.fillText(S[0], mx, my + 0.2);
        ctx.textAlign = "left";
        boxes[boxes.length - 1][2] += mr * 2 + 3;
      }
    }
  }
  ctx.fontVariantCaps = "normal";
  ctx.restore();
}
function roundRect(g, x, y, w, h, r) {
  g.beginPath();
  g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}

var raf = 0;
var resLegS = -1;
function requestDraw() {
  if (!state.lens && state.showRes && Math.abs(cam.s - resLegS) > 0.001) { resLegS = cam.s; buildLegend(); }
  if (!raf) raf = requestAnimationFrame(function () { raf = 0; draw(); drawMinimap(); });
}

function resize() {
  dpr = Math.min(window.devicePixelRatio || 1, 2);
  VW = window.innerWidth; VH = window.innerHeight;
  canvas.width = Math.round(VW * dpr); canvas.height = Math.round(VH * dpr);
  canvas.style.width = VW + "px"; canvas.style.height = VH + "px";
  cache.key = "";
  clampCam(); requestDraw();
}

// ---------------------------------------------------------------- interaction
var drag = null, moved = false;
canvas.addEventListener("pointerdown", function (e) {
  canvas.setPointerCapture(e.pointerId);
  drag = { x: e.clientX, y: e.clientY, cx: cam.x, cy: cam.y }; moved = false;
  canvas.classList.add("drag");
});
canvas.addEventListener("pointermove", function (e) {
  if (drag) {
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) moved = true;
    cam.x = drag.cx - dx / cam.s; cam.y = drag.cy - dy / cam.s;
    clampCam(); hideTip(); requestDraw(); return;
  }
  var w = toWorld(e.clientX, e.clientY), i = cellAt(w[0], w[1]);
  if (i !== state.hover) { state.hover = i; requestDraw(); }
  showTip(e.clientX, e.clientY, i, w);
});
function endDrag(e) {
  if (!drag) return;
  var wasMoved = moved; drag = null; canvas.classList.remove("drag");
  if (!wasMoved) pick(e.clientX, e.clientY);
  pushHash();
}
canvas.addEventListener("pointerup", endDrag);
canvas.addEventListener("pointercancel", function () { drag = null; canvas.classList.remove("drag"); });
canvas.addEventListener("pointerleave", function () { hideTip(); state.hover = -1; requestDraw(); });
canvas.addEventListener("wheel", function (e) {
  e.preventDefault();
  var w = toWorld(e.clientX, e.clientY);
  var f = Math.exp(-e.deltaY * (e.deltaMode === 1 ? 0.05 : 0.0016));
  var ns = clamp(cam.s * f, minScale(), 9);
  var k = ns / cam.s;
  cam.x = w[0] - (w[0] - cam.x) / k; cam.y = w[1] - (w[1] - cam.y) / k;
  cam.s = ns; clampCam(); hideTip(); requestDraw(); pushHashSoon();
}, { passive: false });

function pick(px, py) {
  var w = toWorld(px, py);
  // encart outre-mer ?
  var I = islAt(w[0], w[1]);
  if (I) {
    var bc = null, bcd = 24 * 24;
    for (var q = 0; q < I.cities.length; q++) {
      var cc2 = I.cities[q], pc = islCentre(I, cc2.cell), sc2 = toScreen(pc[0], pc[1]);
      var dd2 = (sc2[0] - px) * (sc2[0] - px) + (sc2[1] - py) * (sc2[1] - py);
      if (dd2 < bcd) { bcd = dd2; bc = cc2; }
    }
    if (bc) { openIslandCity(I, bc); return; }
    var ic = islCellAt(I, w[0], w[1]);
    if (ic >= 0 && I.water[ic] === 0) { openIsland(I, ic); return; }
    openIsland(I); return;
  }
  // merveille à proximité ?
  if (state.showMon && shownWonders.length) {
    var wb = null, wd = 15 * 15;
    for (var q2 = 0; q2 < shownWonders.length; q2++) {
      var wi = shownWonders[q2], sw = toScreen(wi.x, wi.y);
      var dw = (sw[0] - px) * (sw[0] - px) + (sw[1] - py) * (sw[1] - py);
      if (dw < wd) { wd = dw; wb = wi; }
    }
    if (wb) { openWonder(wb); return; }
  }
  // ressource à proximité ?
  if (state.showRes && resFile) {
    var rb = null, rd = 15 * 15;
    for (var j = 0; j < resFile.items.length; j++) {
      var itm = resFile.items[j], si = toScreen(itm.x, itm.y);
      var dd = (si[0] - px) * (si[0] - px) + (si[1] - py) * (si[1] - py);
      if (dd < rd) { rd = dd; rb = itm; }
    }
    if (rb) { openResource(rb); return; }
  }
  // ville à proximité ?
  var best = null, bd = 26 * 26;
  for (var k = 0; k < cities.length; k++) {
    var c = cities[k], s = toScreen(c.x, c.y);
    var d = (s[0] - px) * (s[0] - px) + (s[1] - py) * (s[1] - py);
    if (d < bd) { bd = d; best = c; }
  }
  if (best) { openCity(best); return; }
  var i = cellAt(w[0], w[1]);
  if (i < 0) return;
  if (W.water[i] === 0) openDept(W.dept[i], i);
  else openCell(i);
}

// ---------------------------------------------------------------- infobulle
var tipEl = $("#tooltip");
function hideTip() { tipEl.hidden = true; }
function reliefName(i) { return W.tables.relief[W.relief[i]].nom; }
function showTip(px, py, i, w) {
  if (i < 0) { hideTip(); return; }
  var html = "", wa = W.water[i];
  if (wa === 0) {
    var d = W.departements[W.dept[i]];
    var reg = W.regions[W.reg[i]];
    var cm = W.com[i] >= 0 ? W.communes[W.com[i]] : null;
    html += "<h4>" + (cm ? cm[0] : d.nom) + "</h4>";
    html += "<div class='row'><span>Département</span><b>" + d.nom + " (" + d.code + ")</b></div>";
    html += "<div class='row'><span>Région</span><b>" + reg.nom + "</b></div>";
    html += "<div class='row'><span>Altitude</span><b>" + fmt(W.elev[i]) + " m</b></div>";
    html += "<div class='row'><span>Relief</span><b>" + reliefName(i) + "</b></div>";
    html += "<div class='row'><span>Population du casier</span><b>" + fmt(W.pop[i]) + "</b></div>";
    html += "<div class='row'><span>Densité</span><b>" + nf1.format(W.pop[i] / HEXA) + " hab/km²</b></div>";
    if (state.lens) {
      var v = state.lensVals[i];
      html += "<div class='row' style='margin-top:4px'><span>" + state.lens.nom + "</span><b>" +
        (v === null || v === undefined ? "—" : fmtLens(state.lens, v)) + "</b></div>";
    }
    var rs = resByCell[i];
    if (rs) html += "<div class='tag'>" + rs.map(function (x) {
      return resFile.types[x.type].emoji + " " + x.nom;
    }).join(" · ") + "</div>";
  } else if (wa === 4) {
    html = "<h4>" + (W.countries[W.etr[i]] || "Étranger") + "</h4><div class='row'><span>Hors France métropolitaine</span></div>";
  } else if (wa === 3) {
    html = "<h4>" + (W.lake[i] >= 0 ? W.lakenames[W.lake[i]] : "Lac") + "</h4><div class='row'><span>Eau intérieure</span></div>";
  } else {
    html = "<h4>" + (wa === 2 ? "Littoral" : "Haute mer") + "</h4>";
  }
  tipEl.innerHTML = html; tipEl.hidden = false;
  var r = tipEl.getBoundingClientRect();
  tipEl.style.left = Math.min(px + 16, VW - r.width - 10) + "px";
  tipEl.style.top = Math.min(py + 16, VH - r.height - 10) + "px";
}

// ---------------------------------------------------------------- panneaux
var panel = $("#panel");
function closePanel() {
  panel.hidden = true; document.body.classList.remove("panel-open");
  state.sel = null; state.selCity = null; requestDraw();
}
function panelShell(title, sub, body) {
  panel.innerHTML = "<button class='close' data-close>✕</button><h2>" + title + "</h2>" +
    "<div class='sub'>" + sub + "</div>" + body;
  panel.hidden = false;
  document.body.classList.add("panel-open");
  panel.querySelector("[data-close]").onclick = closePanel;
  Array.prototype.forEach.call(panel.querySelectorAll("[data-dept]"), function (b) {
    b.onclick = function () { openDept(+b.dataset.dept); };
  });
  Array.prototype.forEach.call(panel.querySelectorAll("[data-city]"), function (b) {
    b.onclick = function () { var c = cities[+b.dataset.city]; flyTo(c.x, c.y); openCity(c); };
  });
}
function kv(k, v) { return "<div class='kv'><span>" + k + "</span><b>" + v + "</b></div>"; }

var STATDEF = [
  ["niveau_vie", "💶", "Niveau de vie médian", "eur"],
  ["pauvrete", "🪫", "Taux de pauvreté", "pct100"],
  ["diplome", "🎓", "Diplômés du supérieur", "pct"],
  ["age65", "👵", "65 ans et plus", "pct"],
  ["jeunes", "🧒", "Moins de 15 ans", "pct"],
  ["secondaires", "🏖", "Résidences secondaires", "pct"],
  ["vacants", "🪟", "Logements vacants", "pct"],
  ["voiture", "🚗", "Voiture pour le travail", "pct"],
  ["transports", "🚇", "Transports en commun", "pct"],
  ["sur_place", "🏠", "Travaillent sur place", "pct"],
  ["solde_naturel", "👶", "Solde naturel (‰/an)", "f1"],
  ["nouveaux", "📦", "Nouveaux arrivants", "pct"],
  ["temperature", "🌡", "Température moyenne", "deg"],
  ["pluie", "🌧", "Précipitations", "mm"],
  ["soleil", "☀", "Ensoleillement", "hrs"],
  ["gel", "❄", "Jours de gelée", "jrs"],
  ["chaleur", "🔥", "Jours à 30 °C", "jrs"],
  ["monuments", "🏛", "Monuments historiques", "n"]
];
var CANDCOL = { "Macron": "#f0a73a", "Le Pen": "#2f4f8f", "Mélenchon": "#c2362c", "Zemmour": "#6d4b8f",
  "Pécresse": "#3f7fb5", "Jadot": "#4e9e52", "Lassalle": "#b98a3e", "Roussel": "#9e2b2b",
  "Dupont-Aignan": "#5f7f9e", "Hidalgo": "#d6618f", "Poutou": "#7a3030", "Arthaud": "#8f3b3b" };
function statBlock(st, title) {
  if (!st) return "";
  var ref = (nation && nation.stats) || {};
  var rows = STATDEF.map(function (d) {
    var v = st[d[0]];
    if (v === undefined || v === null) return "";
    var r = ref[d[0]], ext = "";
    // un total (nombre de monuments) ne se compare pas à un total national
    var ABS = { deg: " °C", mm: " mm", hrs: " h", jrs: " j" };
    if (d[3] !== "n" && r !== undefined && r !== null && r !== 0) {
      var diff, suf;
      if (ABS[d[3]]) { diff = v - r; suf = ABS[d[3]]; }
      else if (d[3] === "pct") { diff = (v - r) * 100; suf = " pt"; }
      else if (d[3] === "pct100") { diff = v - r; suf = " pt"; }
      else { diff = 100 * (v / r - 1); suf = " %"; }
      var seuil = ABS[d[3]] ? (d[3] === "deg" ? 0.2 : 1) : 0.5;
      if (Math.abs(diff) >= seuil) ext = " <i style='font-style:normal;color:" +
        (diff > 0 ? "#9fd0a2" : "#e2a07f") + ";font-size:11px'>" + (diff > 0 ? "+" : "") +
        (ABS[d[3]] && d[3] !== "deg" ? fmt(Math.round(diff)) : nf1.format(diff)) + suf + "</i>";
    }
    return "<div class='kv'><span>" + d[1] + " " + d[2] + "</span><b>" + fmtVal(d[3], v) + ext + "</b></div>";
  }).join("");
  if (!rows) return "";
  return "<h3>" + (title || "Portrait") + "</h3><div class='statgrid'>" + rows + "</div>" +
    "<p class='muted' style='font-size:11px;margin-top:6px'>En petit : l'écart avec la France métropolitaine.</p>";
}
function elecBlock(e) {
  if (!e) return "";
  var h = "<h3>Présidentielle 2022</h3>";
  if (e.t2) {
    var m = e.t2[0] * 100, l = e.t2[1] * 100;
    h += "<div class='elecbar'><i style='width:" + m.toFixed(1) + "%;background:#f0a73a'></i>" +
      "<i style='width:" + l.toFixed(1) + "%;background:#2f4f8f'></i></div>" +
      "<div class='elecrow'><i class='sw' style='background:#f0a73a'></i><span class='nm'>Macron (2ᵉ tour)</span><b>" +
      nf1.format(m) + " %</b></div>" +
      "<div class='elecrow'><i class='sw' style='background:#2f4f8f'></i><span class='nm'>Le Pen (2ᵉ tour)</span><b>" +
      nf1.format(l) + " %</b></div>";
  }
  if (e.t1 && e.t1.length) {
    h += "<div class='muted' style='margin:9px 0 3px;font-size:11.5px'>1ᵉʳ tour, suffrages exprimés</div>";
    h += e.t1.map(function (r) {
      return "<div class='elecrow'><i class='sw' style='background:" + (CANDCOL[r[0]] || "#8a8f84") +
        "'></i><span class='nm'>" + r[0] + "</span><b>" + nf1.format(r[1] * 100) + " %</b></div>";
    }).join("");
  }
  if (e.abst !== null && e.abst !== undefined)
    h += "<div class='kv' style='margin-top:8px'><span>🚫 Abstention au 1ᵉʳ tour</span><b>" +
      nf1.format(e.abst * 100) + " %</b></div>";
  if (e.ins) h += "<div class='kv'><span>Inscrits</span><b>" + fmt(e.ins) + "</b></div>";
  h += "<p class='muted' style='font-size:11px;margin-top:6px'>Ministère de l'intérieur, résultats définitifs par commune.</p>";
  return h;
}

function yieldCards(y) {
  if (!y || !nation || !nation.yields) return "";
  return "<h3>Rendements</h3><div class='ylist'>" + nation.yields.map(function (Y) {
    var v = y[Y.key];
    if (v === undefined || v === null) return "";
    return "<div class='ycard'><div class='lab'>" + Y.emoji + " " + Y.label + "</div><div class='val'>" +
      (Y.unit === "eur" ? fmtc(v) + " €" : fmtc(v)) + "</div></div>";
  }).join("") + "</div>";
}
function jobList(jobs, total) {
  if (!jobs || !nation || !nation.industries) return "";
  var keys = Object.keys(jobs).sort(function (a, b) { return jobs[b] - jobs[a]; });
  var max = jobs[keys[0]] || 1;
  return "<h3>Emplois par secteur</h3>" + keys.map(function (k) {
    var v = jobs[k];
    if (!v) return "";
    return "<div class='jobrow'><div class='n'>" + (nation.industries[k] || k) +
      "<div class='bar'><i style='width:" + (100 * v / max).toFixed(1) + "%;background:" +
      (nation.industry_colors && nation.industry_colors[k] || "#c9a45c") + "'></i></div></div><b>" + fmt(v) + "</b></div>";
  }).join("");
}

function openCity(c) {
  state.selCity = c; state.sel = { kind: "cell", cell: c.cell };
  var d = W.departements[c.dept];
  var body = "";
  body += kv("Population de la commune", fmt(c.population) + " hab.");
  if (c.pop15) body += kv("Population dans 15 km", fmt(c.pop15) + " hab.");
  body += kv("Densité communale", fmt(c.population / c.km2) + " hab/km²");
  body += kv("Superficie", nf1.format(c.km2) + " km²");
  body += kv("Altitude du casier", fmt(W.elev[c.cell]) + " m");
  body += kv("Code INSEE", c.code);
  body += yieldCards(c.yields);
  body += statBlock(c.stats);
  body += elecBlock(c.stats && c.stats.elec);
  body += ecoBlock(c.jobs, c.emplois, c.population, null) + specLine(c);
  body += jobList(c.jobs);
  body += "<h3>Situation</h3><div class='chips'><span class='chip' data-dept='" + c.dept + "'>" +
    d.nom + " (" + d.code + ")</span><span class='chip'>" + W.regions[d.reg].nom + "</span></div>";
  var rs = resByCell[c.cell];
  if (rs) body += "<h3>Ressources sur place</h3><div class='muted'>" + rs.map(function (x) {
    return resFile.types[x.type].emoji + " " + x.nom + " — " + fmt(x.value) + " " + resFile.types[x.type].unit;
  }).join("<br>") + "</div>";
  body += solBlock([c.cell]);
  body += terroirBlock([c.cell]);
  panelShell(c.nom, (c.capitale ? "Capitale · " : c.prefecture ? "Préfecture · " : "Commune · ") +
    d.nom, body);
  requestDraw();
}

function openDept(di, cell) {
  state.sel = { kind: "dept", idx: di };
  state.selCity = null;
  var d = W.departements[di], reg = W.regions[d.reg];
  var body = "";
  body += kv("Population", fmt(d.population) + " hab.");
  body += kv("Superficie", fmt(d.km2) + " km²");
  body += kv("Densité", nf1.format(d.population / d.km2) + " hab/km²");
  body += kv("Communes", fmt(d.communes));
  body += kv("Casiers sur la carte", fmt(d.hexes));
  body += kv("Altitude moyenne", fmt(d.alt_moy) + " m");
  body += kv("Point le plus haut (casier)", fmt(d.alt_max) + " m");
  body += yieldCards(d.yields);
  body += statBlock(d.stats);
  body += elecBlock(d.stats && d.stats.elec);
  body += ecoBlock(d.jobs, d.emplois, d.population, d.code);
  body += jobList(d.jobs);
  var top = cities.filter(function (c) { return c.dept === di; })
    .sort(function (a, b) { return b.population - a.population; }).slice(0, 7);
  if (top.length) {
    body += "<h3>Principales communes</h3>" + top.map(function (c) {
      return "<div class='kv'><span class='chip' data-city='" + cities.indexOf(c) + "'>" + c.nom +
        "</span><b>" + fmt(c.population) + "</b></div>";
    }).join("");
  }
  if (cell !== undefined) {
    var cm = W.com[cell] >= 0 ? W.communes[W.com[cell]] : null;
    body += "<h3>Casier cliqué</h3>" + kv("Commune la plus proche", cm ? cm[0] : "—") +
      kv("Altitude", fmt(W.elev[cell]) + " m") + kv("Relief", reliefName(cell)) +
      kv("Population du casier", fmt(W.pop[cell]));
  }
  if (terroirs) {
    var dc = [];
    for (var q = 0; q < NCELL; q++) if (W.water[q] === 0 && W.dept[q] === di) dc.push(q);
    body += solBlock(dc, "Occupation du sol du département");
    body += terroirBlock(dc, "Appellations du département");
  }
  body += "<p class='muted' style='margin-top:14px'>Population et superficie : somme des communes du département (INSEE, populations légales ; contours IGN).</p>";
  panelShell(d.nom, "Département " + d.code + " · " + reg.nom, body);
  requestDraw();
}

function openResource(it) {
  state.sel = { kind: "cell", cell: it.cell };
  state.selCity = null;
  var T = resFile.types[it.type];
  var body = kv("Puissance installée", fmt(it.value) + " " + T.unit);
  body += kv("Commune", it.commune + " (" + it.dept + ")");
  if (it.detail) body += "<p class='muted' style='margin-top:8px'>" + it.detail + "</p>";
  var same = resFile.items.filter(function (x) { return x.type === it.type; });
  var rank = same.indexOf(it) + 1;
  body += "<h3>Dans sa filière</h3>" +
    kv("Rang national (sites cartographiés)", rank + "ᵉ sur " + same.length) +
    kv("Total de la filière sur la carte", fmt(same.reduce(function (a, b) { return a + b.value; }, 0)) + " MW");
  body += "<p class='muted' style='margin-top:12px'>" + (T.description || "") + "</p>";
  panelShell(T.emoji + " " + it.nom, T.nom, body);
  requestDraw();
}

function openCommune(k) {
  var A = allCom, i = A.h[k];
  state.sel = { kind: "cell", cell: i }; state.selCity = null;
  var d = W.departements.filter(function (x) { return x.code === A.d[k]; })[0];
  var pop = A.p[k], km2 = A.s[k];
  var body = kv("Population de la commune", fmt(pop) + " hab.");
  body += kv("Superficie", nf1.format(km2) + " km\u00b2");
  if (km2 > 0) body += kv("Densit\u00e9 communale", fmt(Math.round(pop / km2)) + " hab/km\u00b2");
  body += kv("Code INSEE", A.c[k]);
  if (A.m[k]) body += kv("\uD83C\uDFDB Monuments historiques", fmt(A.m[k]));
  body += "<h3>Dans ce casier</h3>";
  body += kv("D\u00e9partement", (d ? d.nom + " (" + d.code + ")" : "\u2014"));
  body += kv("Altitude", fmt(W.elev[i]) + " m");
  body += kv("Relief", reliefName(i));
  body += kv("Population du casier", fmt(W.pop[i]) + " hab.");
  body += kv("Densit\u00e9 du casier", nf1.format(W.pop[i] / HEXA) + " hab/km\u00b2");
  if (state.lens) {
    var v = state.lensVals[i];
    body += kv(state.lens.emoji + " " + state.lens.nom,
      (v === null || v === undefined ? "\u2014" : fmtLens(state.lens, v)));
  }
  body += solBlock([i]);
  body += terroirBlock([i]);
  body += "<p class='muted' style='margin-top:12px'>Les indicateurs d\u00e9taill\u00e9s \u2014 niveau de vie, dipl\u00f4mes, " +
    "\u00e9lections, climat \u2014 sont publi\u00e9s ici <b>par casier</b> et <b>par ville de plus de 10 000 habitants</b>. " +
    "Pour une commune plus petite, ouvrez son casier ou son d\u00e9partement&nbsp;: " +
    "<a href='#' data-godept='1'>" + (d ? d.nom : "le d\u00e9partement") + "</a>.</p>";
  panelShell(A.n[k], "Commune \u00b7 " + (d ? d.nom : ""), body);
  var a = panel.querySelector("[data-godept]");
  if (a) a.onclick = function (e) { e.preventDefault(); openDept(W.dept[i], i); };
  requestDraw();
}

function terroirsOf(cells) {
  if (!terroirs) return null;
  var vu = {}, vin = [], autre = [];
  for (var k = 0; k < cells.length; k++) {
    var h = terroirs.hits[cells[k]];
    if (!h) continue;
    for (var j = 0; j < h.length; j++) {
      var id = h[j];
      if (vu[id]) continue;
      vu[id] = 1;
      (terroirs.apps[id].v ? vin : autre).push(terroirs.apps[id]);
    }
  }
  if (!vin.length && !autre.length) return null;
  vin.sort(function (a, b) { return a.d.localeCompare(b.d, "fr"); });
  autre.sort(function (a, b) { return a.f.localeCompare(b.f, "fr") || a.d.localeCompare(b.d, "fr"); });
  return { vin: vin, autre: autre };
}
function liste(arr, max) {
  var n = arr.length, vus = arr.slice(0, max).map(function (a) { return a.d; });
  return vus.join(" · ") + (n > max ? " <span class='muted'>… et " + (n - max) + " autres</span>" : "");
}
var FAMNOM = {
  feuillus: "For\u00eat de feuillus", coniferes: "For\u00eat de conif\u00e8res", mixte: "For\u00eat mixte",
  broussaille: "For\u00eat en r\u00e9g\u00e9n\u00e9ration", champs: "Terres labour\u00e9es", vigne: "Vignes",
  verger: "Vergers et oliviers", bocage: "Agroforesterie", prairie: "Prairies et pelouses",
  garrigue: "Landes et garrigues", roche: "Rochers et sols nus", neige: "Glaciers et neiges",
  marais: "Marais et tourbi\u00e8res", eau: "Eaux int\u00e9rieures", urbain: "Tissu urbain et activit\u00e9s",
  carriere: "Carri\u00e8res et d\u00e9charges"
};
var FAMEMO = {
  feuillus: "\ud83c\udf33", coniferes: "\ud83c\udf32", mixte: "\ud83c\udf32", broussaille: "\ud83c\udf3f",
  champs: "\ud83c\udf3e", vigne: "\ud83c\udf47", verger: "\ud83c\udf4e", bocage: "\ud83c\udf33",
  prairie: "\ud83c\udf31", garrigue: "\ud83c\udf3f", roche: "\ud83e\udea8", neige: "\u2744",
  marais: "\ud83d\udca7", eau: "\ud83c\udf0a", urbain: "\ud83c\udfd7", carriere: "\u26cf"
};
// occupation du sol d'un ou plusieurs casiers (Corine Land Cover 2018)
function solBlock(cells, titre) {
  if (!terr || !terr.det) return "";
  var acc = {}, n = 0;
  cells.forEach(function (i) {
    var d = terr.det[i];
    if (!d || !d.length) return;
    n++;
    d.forEach(function (pr) { acc[pr[0]] = (acc[pr[0]] || 0) + pr[1]; });
  });
  if (!n) return "";
  var ks = Object.keys(acc).sort(function (a, b) { return acc[b] - acc[a]; }).slice(0, 6);
  var h = "<h3>" + (titre || "Occupation du sol") + "</h3>";
  ks.forEach(function (k) {
    var p = acc[k] / n, nom = terr.fams[k];
    if (p < 2) return;
    h += "<div class='solrow'><i>" + (FAMEMO[nom] || "") + "</i><b>" + (FAMNOM[nom] || nom) + "</b>" +
      "<span class='solbar'><u style='width:" + Math.min(100, p).toFixed(0) + "%'></u></span>" +
      "<em>" + Math.round(p) + "\u202f%</em></div>";
  });
  h += "<p class='muted'>Corine Land Cover 2018" +
    (n > 1 ? " \u2014 moyenne sur " + fmt(n) + " casiers" : "") + ".</p>";
  return h;
}
function terroirBlock(cells, titre) {
  var T = terroirsOf(cells);
  if (!T) return "";
  var h = "<h3>" + (titre || "Appellations") + "</h3>";
  if (T.vin.length) {
    h += "<div class='kv'><span>🍇 Appellations viticoles</span><b>" + fmt(T.vin.length) + "</b></div>";
    h += "<p class='applist'>" + liste(T.vin, 14) + "</p>";
  }
  if (T.autre.length) {
    h += "<div class='kv'><span>🧀 Autres AOC / IGP</span><b>" + fmt(T.autre.length) + "</b></div>";
    h += "<p class='applist'>" + liste(T.autre, 12) + "</p>";
  }
  h += "<p class='muted' style='font-size:11px;margin-top:4px'>Aires délimitées par l’INAO qui touchent " +
    (cells.length > 1 ? "ce territoire" : "ce casier") + ".</p>";
  return h;
}

function openWonder(w) {
  var cat = (wonders.cats || []).filter(function (c) { return c.k === w.c; })[0] || { l: "Monument", e: "🏛" };
  state.sel = null; state.selCity = null;
  var body = kv("Commune", w.v || "—");
  if (w.s) body += kv("Siècle principal", w.s + "ᵉ siècle");
  body += kv("Protection", "classé au titre des monuments historiques");
  var same = wonders.items.filter(function (x) { return x.c === w.c; }).length;
  body += "<h3>Dans sa catégorie</h3>" + kv(cat.l, fmt(same) + " merveilles sur la carte");
  body += "<p class='muted' style='margin-top:12px'>Les merveilles sont les immeubles <b>classés</b> " +
    "au titre des monuments historiques (base Mérimée, ministère de la Culture), limités aux " +
    "catégories repérables de loin. Les <b>" + fmt(43342) + "</b> monuments géolocalisés, " +
    "classés comme inscrits, alimentent la lentille « Monuments historiques ».</p>";
  panelShell(cat.e + " " + w.t, cat.l, body);
  requestDraw();
}

function openIslandCity(I, c) {
  state.sel = null; state.selCity = null;
  var body = kv("Population de la commune", fmt(c.population) + " hab.");
  if (c.km2) body += kv("Superficie", nf1.format(c.km2) + " km²");
  if (c.km2) body += kv("Densité communale", fmt(c.population / c.km2) + " hab/km²");
  body += kv("Altitude du casier", fmt(I.elev[c.cell]) + " m");
  body += kv("Code INSEE", c.code);
  body += statBlock(c.stats);
  body += elecBlock(c.stats && c.stats.elec);
  body += "<p class='muted' style='margin-top:12px'>Commune de " + I.nom + ", représentée sur l'encart " +
    "au 1/" + Math.round(1 / I.mag * 100) / 100 + "ᵉ de l'échelle de la métropole — un casier d'outre-mer " +
    "couvre <b>" + nf1.format(I.hex_area_km2) + " km²</b>, pas 93,5.</p>";
  panelShell(c.nom, "Commune · " + I.nom, body);
  requestDraw();
}
function openIsland(I, cell) {
  state.sel = null; state.selCity = null;
  var body = kv("Population", fmt(I.population) + " hab.");
  body += kv("Superficie", fmt(I.km2) + " km²");
  body += kv("Densité", nf1.format(I.population / I.km2) + " hab/km²");
  body += kv("Communes", fmt(I.ncom));
  body += kv("Point le plus haut (casier)", fmt(Math.max.apply(null, I.elev)) + " m");
  body += kv("Taille d'un casier", nf1.format(I.hex_area_km2) + " km²");
  body += statBlock(I.stats);
  body += elecBlock(I.stats && I.stats.elec);
  if (I.cities.length) {
    body += "<h3>Principales communes</h3>" + I.cities.slice(0, 8).map(function (c, k) {
      return "<div class='kv'><span class='chip' data-isc='" + k + "'>" + c.nom + "</span><b>" +
        fmt(c.population) + "</b></div>";
    }).join("");
  }
  if (cell !== undefined && cell >= 0) {
    var cm = I.com[cell] >= 0 ? I.communes[I.com[cell]] : null;
    body += "<h3>Casier cliqué</h3>" + kv("Commune", cm ? cm[0] : "—") +
      kv("Altitude", fmt(I.elev[cell]) + " m") +
      kv("Population du casier", fmt(I.pop[cell]));
    if (state.lens && I.lens[state.lens.id])
      body += kv(state.lens.emoji + " " + state.lens.nom, fmtLens(state.lens, I.lens[state.lens.id][cell]));
  }
  body += "<p class='muted' style='margin-top:14px'>Département et région d'outre-mer, dessiné en encart à sa " +
    "propre échelle. Les casiers y sont plus petits qu'en métropole : les totaux restent exacts, les " +
    "densités aussi, mais un casier d'outre-mer n'est pas comparable à un casier métropolitain.</p>";
  panelShell(I.nom, "Département et région d'outre-mer · " + I.code, body);
  var pel = $("#panel");
  Array.prototype.forEach.call(pel.querySelectorAll("[data-isc]"), function (b) {
    b.onclick = function () { openIslandCity(I, I.cities[+b.dataset.isc]); };
  });
  requestDraw();
}
function openCell(i) {
  state.sel = { kind: "cell", cell: i };
  var wa = W.water[i], title, sub, body = "";
  if (wa === 4) { title = W.countries[W.etr[i]] || "Étranger"; sub = "Hors France métropolitaine"; }
  else if (wa === 3) { title = W.lake[i] >= 0 ? W.lakenames[W.lake[i]] : "Lac"; sub = "Eau intérieure"; }
  else { title = wa === 2 ? "Littoral" : "Haute mer"; sub = "Domaine maritime"; }
  body += kv("Casier", "93,5 km²");
  body += "<p class='muted'>" + W.tables.water[wa].regle + "</p>";
  panelShell(title, sub, body);
  requestDraw();
}

// ---------------------------------------------------------------- lentilles
function fmtLens(L, v) {
  if (v === null || v === undefined) return "—";
  if (L.format === "deg") return nf1.format(v) + " °C";
  if (L.format === "cat") { var c = L.cats && L.cats[v]; return c ? c.nom : "—"; }
  if (L.format === "pct") return nf1.format(v * 100) + " %";
  if (L.format === "pct100") return nf1.format(v) + " %";
  if (L.format === "eur") return fmt(v) + " €";
  if (L.format === "f1") return nf1.format(v);
  return fmt(v);
}
function fmtVal(kind, v) {
  if (v === null || v === undefined) return "—";
  if (kind === "deg") return nf1.format(v) + " °C";
  if (kind === "mm") return fmt(v) + " mm";
  if (kind === "hrs") return fmt(v) + " h";
  if (kind === "jrs") return fmt(v) + " j";
  if (kind === "pct") return nf1.format(v * 100) + " %";
  if (kind === "pct100") return nf1.format(v) + " %";
  if (kind === "eur") return fmt(v) + " €";
  if (kind === "f1") return nf1.format(v);
  return fmt(v);
}
function expandLens(L) {
  var vals = new Array(NCELL).fill(null);
  if (L.by === "cell") {
    for (var i = 0; i < NCELL; i++) vals[i] = (W.water[i] === 0) ? L.values[i] : null;
  } else if (L.by === "dept") {
    for (var i = 0; i < NCELL; i++) {
      if (W.water[i] !== 0) continue;
      var v = L.values[W.departements[W.dept[i]].code];
      vals[i] = (v === undefined) ? null : v;
    }
  } else if (L.by === "commune") {
    for (var i = 0; i < NCELL; i++) {
      if (W.water[i] !== 0 || W.com[i] < 0) continue;
      var v2 = L.values[W.communes[W.com[i]][1]];
      vals[i] = (v2 === undefined) ? null : v2;
    }
  }
  return vals;
}
function setLens(id) {
  var L = id ? lensFile.lenses.filter(function (x) { return x.id === id; })[0] : null;
  state.lens = L;
  if (L) {
    state.lensVals = expandLens(L);
    var dom = L.domain;
    if (!dom) {
      var vs = state.lensVals.filter(function (v) { return v !== null && v !== undefined; }).sort(function (a, b) { return a - b; });
      dom = [vs[Math.floor(vs.length * 0.02)], vs[Math.floor(vs.length * 0.98)]];
    }
    state.lensDom = dom;
  }
  cache.key = "";
  buildLensDock(); buildLegend(); requestDraw(); pushHash();
}
var QUICK = ["densite", "emploi_dens", "niveau_vie", "vignoble", "t2_2022", "evolution"];
var DOCKNAME = { niveau_vie: "Niveau de vie", vignoble: "Vignoble", emploi_dens: "Emplois",
  t2_2022: "\u00c9lections 2022", evolution: "\u00c9volution",
  temperature: "Temp\u00e9rature", monuments: "Monuments" };
function lensById(id) { return (lensFile ? lensFile.lenses : []).filter(function (x) { return x.id === id; })[0]; }
function buildLensDock() {
  var q = $("#lens-quick");
  q.innerHTML = "";
  var b0 = document.createElement("button");
  b0.className = "lens-btn" + (state.lens ? "" : " on");
  b0.textContent = "🗺 Relief";
  b0.onclick = function () { setLens(null); };
  q.appendChild(b0);
  var shown = QUICK.slice();
  if (state.lens && shown.indexOf(state.lens.id) < 0) shown.push(state.lens.id);
  shown.forEach(function (id) {
    var L = lensById(id);
    if (!L) return;
    var b = document.createElement("button");
    b.className = "lens-btn" + (state.lens && state.lens.id === L.id ? " on" : "");
    b.textContent = (L.emoji || "") + " " + (DOCKNAME[L.id] || L.nom);
    b.title = L.nom + (L.description ? " \u2014 " + L.description : "");
    b.onclick = function () { setLens(state.lens && state.lens.id === L.id ? null : L.id); };
    q.appendChild(b);
  });
  var lm = $("#btn-lensmenu");
  if (lm && lensFile) lm.innerHTML = "\u229e Lentilles <b>" + lensFile.lenses.length + "</b>";
  $("#btn-res").classList.toggle("on", state.showRes);
  var bm = $("#btn-mon"); if (bm) bm.classList.toggle("on", state.showMon);
  var bl = $("#btn-layers");
  if (bl) {
    var n = LAYERS.filter(function (L) { return state[L.k]; }).length;
    bl.classList.remove("on");
    bl.innerHTML = "\ud83d\uddc2 Calques <b>" + n + "</b>";
    bl.title = n + " calque" + (n > 1 ? "s" : "") + " sur " + LAYERS.length + " affich\u00e9" + (n > 1 ? "s" : "") + " (C)";
  }
  if (!$("#layers").hidden) buildLayers();
}
function buildLayers() {
  var el = $("#layers-body");
  el.innerHTML = LAYERS.map(function (L) {
    return "<div class='lay" + (state[L.k] ? " on" : "") + "' data-k='" + L.k + "'>" +
      "<span class='em'>" + L.e + "</span><span class='tx'><b>" + L.t + "</b><i>" + L.u + "</i></span>" +
      "<span class='sw'></span></div>";
  }).join("");
  Array.prototype.forEach.call(el.querySelectorAll("[data-k]"), function (d) {
    d.onclick = function () {
      state[d.dataset.k] = !state[d.dataset.k];
      cache.key = ""; buildLayers(); buildLensDock(); buildLegend(); requestDraw();
    };
  });
}
function toggleLayers() {
  var el = $("#layers");
  if (el.hidden) { buildLayers(); el.hidden = false; } else el.hidden = true;
}
function buildLensMenu() {
  var el = $("#lensmenu-body");
  if (!lensFile) return;
  var groups = [], byg = {};
  lensFile.lenses.forEach(function (L) {
    var g = L.groupe || "Autres";
    if (!byg[g]) { byg[g] = []; groups.push(g); }
    byg[g].push(L);
  });
  var html = "<div class='lgroup'>Fond de carte</div><div class='lgrid'>" +
    "<button class='lcard" + (state.lens ? "" : " on") + "' data-lens=''><span class='em'>🗺</span>" +
    "<span><span class='t'>Relief</span><span class='u'>altitude et classes de relief</span></span></button></div>";
  groups.forEach(function (g) {
    html += "<div class='lgroup'>" + g + "</div><div class='lgrid'>" + byg[g].map(function (L) {
      var ramp = (L.scale === "cat" ? L.cats.slice(0, 6).map(function (c) { return c.col; }) : L.ramp) || [];
      return "<button class='lcard" + (state.lens && state.lens.id === L.id ? " on" : "") + "' data-lens='" + L.id + "'>" +
        "<span class='em'>" + (L.emoji || "") + "</span><span><span class='t'>" + L.nom + "</span>" +
        "<span class='u'>" + (L.unit || "") + "</span>" +
        "<span class='mini'>" + ramp.map(function (c) { return "<i style='background:" + c + "'></i>"; }).join("") + "</span>" +
        "</span></button>";
    }).join("") + "</div>";
  });
  el.innerHTML = html;
  Array.prototype.forEach.call(el.querySelectorAll("[data-lens]"), function (b) {
    b.onclick = function () { setLens(b.dataset.lens || null); closeModals(); };
  });
}
function resLegend() {
  if (!resRank) buildResRank();
  var T = resFile.types, tot = resFile.totaux || {};
  var ks = Object.keys(T).sort(function (a, b) { return (tot[b] || 0) - (tot[a] || 0); });
  var all = ks.every(function (t) { return resShown(t) >= (resCount[t] || 0); });
  var h = "<h4>\u26a1 Ressources \u00e9lectriques</h4><div class='reslist'>";
  ks.forEach(function (t) {
    var n = resCount[t] || 0, m = resShown(t);
    h += "<span><i>" + T[t].emoji + "</i><b>" + T[t].nom + "</b>" +
      "<u>" + (tot[t] >= 1000 ? nf1.format(tot[t] / 1000) + " GW" : fmt(tot[t] || 0) + " MW") + "</u>" +
      "<em>" + (m >= n ? fmt(n) : fmt(m) + " / " + fmt(n)) + "</em></span>";
  });
  var shown = ks.reduce(function (a, t) { return a + Math.min(resShown(t), resCount[t] || 0); }, 0);
  h += "</div><p>" + (all
    ? "Les " + fmt(resFile.items.length) + " installations de 10 MW ou plus sont affich\u00e9es."
    : fmt(shown) + " installations sur " + fmt(resFile.items.length) + " \u2014 les plus puissantes de " +
      "chaque fili\u00e8re. <b>Zoomez</b> pour en voir davantage.") + "</p>";
  return h;
}
function buildLegend() {
  var el = $("#legend");
  if (!state.lens) {
    if (state.showRes && resFile) { el.hidden = false; el.innerHTML = resLegend(); }
    else el.hidden = true;
    return;
  }
  var L = state.lens, d = state.lensDom;
  el.hidden = false;
  var mid;
  if (L.scale === "cat") {
    var seen = {}, i;
    for (i = 0; i < NCELL; i++) { var vv = state.lensVals[i]; if (vv !== null && vv !== undefined) seen[vv] = (seen[vv] || 0) + 1; }
    var ks = Object.keys(seen).sort(function (a, b) { return seen[b] - seen[a]; });
    mid = "<div class='catlegend'>" + ks.map(function (k) {
      var c = L.cats[k]; if (!c) return "";
      return "<span><i style='background:" + c.col + "'></i>" + c.nom + " <b style='color:var(--ink)'>" +
        fmt(seen[k]) + "</b></span>";
    }).join("") + "</div>";
  } else {
    mid = "<div class='ramp'>" + L.ramp.map(function (c) { return "<i style='background:" + c + "'></i>"; }).join("") + "</div>" +
      "<div class='ends'><span>" + fmtLens(L, d[0]) + "</span><span>" + L.unit + "</span><span>" + fmtLens(L, d[1]) + "</span></div>";
  }
  el.innerHTML = "<h4>" + (L.emoji || "") + " " + L.nom + "</h4>" + mid +
    "<p>" + (L.description || "") + "</p>";
}

// ---------------------------------------------------------------- minicarte
var mm = $("#minimap"), mctx = mm.getContext("2d"), mmReady = false;
function buildMinimap() {
  var w = 168, h = 160, s = Math.min(w / boxW(), h / boxH());
  mm.width = w * 2; mm.height = h * 2; mctx.setTransform(2, 0, 0, 2, 0, 0);
  mctx.fillStyle = SEA; mctx.fillRect(0, 0, w, h);
  var ox = (w - boxW() * s) / 2 - BOX.x0 * s, oy = (h - boxH() * s) / 2 - BOX.y0 * s;
  for (var i = 0; i < NCELL; i++) {
    var wa = W.water[i];
    if (wa === 1) continue;
    var p = cellCentre(i);
    mctx.fillStyle = wa === 0 ? baseCol[i] : wa === 4 ? "#333a33" : wa === 3 ? LAKE : COAST;
    mctx.fillRect(ox + p[0] * s - s * R, oy + p[1] * s - s * R, s * R * 2.1, s * R * 2.1);
  }
  (drom ? drom.islands : []).forEach(function (I) {
    var g = islGeom(I);
    for (var k = 0; k < I.water.length; k++) {
      if (I.water[k] !== 0) continue;
      var c = islCentre(I, k);
      mctx.fillStyle = landColor(I.elev[k], I.relief[k], k * 7.3 + I.ox);
      mctx.fillRect(ox + c[0] * s - s * g.R, oy + c[1] * s - s * g.R, s * g.R * 2.2, s * g.R * 2.2);
    }
  });
  mm._s = s; mm._ox = ox; mm._oy = oy; mmReady = true;
}
function drawMinimap() {
  if (!mmReady) return;
  var w = 168, h = 160, s = mm._s, ox = mm._ox, oy = mm._oy;
  if (!mm._img) mm._img = mctx.getImageData(0, 0, mm.width, mm.height);
  mctx.putImageData(mm._img, 0, 0);
  mctx.setTransform(2, 0, 0, 2, 0, 0);
  var vw = VW / cam.s * s, vh = VH / cam.s * s;
  mctx.strokeStyle = "rgba(255,230,180,.95)"; mctx.lineWidth = 1.3;
  mctx.strokeRect(ox + cam.x * s - vw / 2, oy + cam.y * s - vh / 2, vw, vh);
}
mm.addEventListener("pointerdown", function (e) {
  var r = mm.getBoundingClientRect();
  cam.x = (e.clientX - r.left - mm._ox) / mm._s;
  cam.y = (e.clientY - r.top - mm._oy) / mm._s;
  clampCam(); requestDraw(); pushHash();
});

// ---------------------------------------------------------------- recherche
var si = $("#search-input"), sr = $("#search-results"), searchIdx = [];
function buildSearch() {
  searchIdx = [];
  cities.forEach(function (c, k) {
    searchIdx.push({ t: c.nom, s: W.departements[c.dept].nom, n: norm(c.nom), go: function () { flyTo(c.x, c.y, 3.2); openCity(c); } });
  });
  W.departements.forEach(function (d, k) {
    searchIdx.push({ t: d.nom, s: "Département " + d.code, n: norm(d.nom), go: function () { zoomDept(k); } });
  });
  (drom ? drom.islands : []).forEach(function (I) {
    searchIdx.push({ t: I.nom, s: "Outre-mer · " + I.code, n: norm(I.nom), go: function () { zoomIsland(I); } });
    var vus = {};
    I.cities.forEach(function (c) {
      vus[c.code] = 1;
      searchIdx.push({ t: c.nom, s: I.nom, n: norm(c.nom), go: function () { zoomIsland(I); openIslandCity(I, c); } });
    });
    (I.communes || []).forEach(function (cm) {
      if (vus[cm[1]]) return;
      searchIdx.push({ t: cm[0], s: "Commune \u00b7 " + I.nom + " \u00b7 " + fmt(cm[2]) + " hab.",
        n: norm(cm[0]), w: 0.5, go: function () { zoomIsland(I); } });
    });
  });
  W.regions.forEach(function (r, k) {
    searchIdx.push({ t: r.nom, s: "Région", n: norm(r.nom), go: function () { zoomRegion(k); } });
  });
  var WRANK = {};
  if (wonders) (wonders.cats || []).forEach(function (c) { WRANK[c.k] = c.r; });
  if (wonders) wonders.items.forEach(function (w) {
    searchIdx.push({ t: w.t, s: (WEMO[w.c] || "\u25C6") + " " + (w.v || ""), n: norm((w.v || "") + " " + w.t), w: 1 + (WRANK[w.c] || 0),
      go: function () { state.showMon = true; buildLensDock(); flyTo(w.x, w.y, 4.2); openWonder(w); } });
  });
}
// On ramene traits d'union, apostrophes et espaces a un seul separateur, des deux
// cotes : "neuville de poitou" doit trouver Neuville-de-Poitou, et "cote d or" la
// C\u00f4te-d'Or. La requete et l'index passent par la meme fonction.
function norm(s) {
  return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[-'\u2019.]/g, " ").replace(/\s+/g, " ").trim();
}
var comByCode = {};
function indexCommunes() {
  cities.forEach(function (c) { comByCode[c.code] = 1; });
  var A = allCom;
  for (var k = 0; k < A.n.length; k++) {
    if (comByCode[A.c[k]]) continue;          // deja dans les villes
    (function (k) {
      searchIdx.push({ t: A.n[k], s: "Commune \u00b7 " + A.d[k] + " \u00b7 " + fmt(A.p[k]) + " hab.",
        n: norm(A.n[k]), w: 0.5,
        go: function () {
          var i = A.h[k], r = (i / COLS) | 0, c = i % COLS;
          flyTo((c + 0.5 * (r & 1)) * HSP + HSP / 2, r * VSP + R, 3.4);
          openCommune(k);
        } });
    })(k);
  }
}
function ensureCommunes(then) {
  if (allComState === 2) { then && then(); return; }
  if (allComState === 1) return;
  allComState = 1;
  load("communes", true).then(function (a) {
    if (!a) { allComState = 0; return; }
    allCom = a; allComState = 2; indexCommunes(); then && then();
  });
}
function runSearch() {
  var q = norm(si.value.trim());
  if (q.length < 2) { sr.hidden = true; return; }
  function rank(a, b) {
    return ((a.w || 0) - (b.w || 0)) || (a.n.length - b.n.length);
  }
  var hits = searchIdx.filter(function (x) { return x.n.indexOf(q) === 0; }).sort(rank)
    .concat(searchIdx.filter(function (x) { return x.n.indexOf(q) > 0; })
      .sort(function (a, b) {
        return (a.n.indexOf(q) - b.n.indexOf(q)) || rank(a, b);
      })).slice(0, 14);
  if (!hits.length) { sr.hidden = true; return; }
  sr.innerHTML = hits.map(function (h, i) {
    return "<div class='sr-item' data-i='" + i + "'><span>" + h.t + "</span><span class='t'>" + h.s + "</span></div>";
  }).join("");
  Array.prototype.forEach.call(sr.children, function (el, i) {
    el.onclick = function () { hits[i].go(); sr.hidden = true; si.blur(); };
  });
  sr.hidden = false;
}
si.addEventListener("input", function () {
  if (si.value.trim().length >= 2) ensureCommunes(runSearch);
  runSearch();
});
si.addEventListener("keydown", function (e) {
  if (e.key === "Escape") { si.value = ""; sr.hidden = true; si.blur(); }
  if (e.key === "Enter" && sr.firstChild) sr.firstChild.click();
});

function zoomIsland(I) {
  var s = Math.min((VW - 160) / (I.w + 60), (VH - 180) / (I.h + 60));
  flyTo(I.ox + I.w / 2, I.oy + I.h / 2, clamp(s, minScale(), 9));
  openIsland(I);
}
function flyTo(x, y, s) {
  cam.x = x; cam.y = y;
  if (s) cam.s = Math.max(cam.s, s);
  clampCam(); requestDraw(); pushHash();
}
function deptBounds(di) {
  var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (var i = 0; i < NCELL; i++) if (W.dept[i] === di) {
    var p = cellCentre(i);
    if (p[0] < x0) x0 = p[0]; if (p[0] > x1) x1 = p[0];
    if (p[1] < y0) y0 = p[1]; if (p[1] > y1) y1 = p[1];
  }
  return [x0, y0, x1, y1];
}
function zoomDept(di) {
  var b = deptBounds(di);
  cam.x = (b[0] + b[2]) / 2; cam.y = (b[1] + b[3]) / 2;
  cam.s = clamp(Math.min(VW * 0.62 / (b[2] - b[0] + 30), VH * 0.62 / (b[3] - b[1] + 30)), minScale(), 9);
  clampCam(); openDept(di); requestDraw(); pushHash();
}
function zoomRegion(ri) {
  var x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (var i = 0; i < NCELL; i++) if (W.reg[i] === ri) {
    var p = cellCentre(i);
    if (p[0] < x0) x0 = p[0]; if (p[0] > x1) x1 = p[0];
    if (p[1] < y0) y0 = p[1]; if (p[1] > y1) y1 = p[1];
  }
  cam.x = (x0 + x1) / 2; cam.y = (y0 + y1) / 2;
  cam.s = clamp(Math.min(VW * 0.7 / (x1 - x0 + 40), VH * 0.7 / (y1 - y0 + 40)), minScale(), 9);
  clampCam(); requestDraw(); pushHash();
}

// ---------------------------------------------------------------- almanach
var PEDIA = [];
function buildPedia() {
  PEDIA = [];
  PEDIA.push({ id: "intro", t: "La carte", html: function () {
    return "<h2>franceciv</h2><p>La France métropolitaine redessinée comme la carte d'un jeu de stratégie " +
      "4X : un pavage d'hexagones, des villes, des rendements, des ressources et des lentilles thématiques. " +
      "Tout ce qui est affiché provient de données publiques — rien n'est inventé.</p>" +
      "<h3>Le pavage</h3><p>La carte est une grille de <b>" + fmt(COLS) + " × " + fmt(ROWS) + "</b> hexagones " +
      "« pointe en haut » de <b>" + R + " km</b> de rayon, soit <b>" + nf1.format(HEXA) + " km²</b> par casier. " +
      "Les coordonnées sont projetées en <b>Lambert-93</b> (EPSG:2154), la projection légale française. " +
      "<b>" + fmt(W.dept.filter(function (d) { return d >= 0; }).length) + "</b> casiers tombent en France " +
      "métropolitaine, sur <b>" + fmt(NCELL) + "</b> au total.</p>" +
      "<h3>Comment un casier reçoit son département</h3><p>Sept points sont testés par casier (le centre et les " +
      "six sommets) contre les contours départementaux de l'IGN. Il faut au moins trois touches pour que le " +
      "casier soit « France » ; il prend alors le département majoritaire.</p>" +
      "<h3>Ce que la carte n'est pas</h3><p>Un casier de 93,5 km² lisse tout ce qui est plus petit que lui : " +
      "un village, une usine, un col. Les chiffres d'un casier sont une répartition de données communales ou " +
      "départementales, pas une mesure prise sur place.</p>";
  } });
  PEDIA.push({ id: "relief", t: "Terrain & relief", html: function () {
    var t = "<h2>Terrain</h2><p>L'altitude vient du modèle numérique de terrain <b>Copernicus DEM (GLO-90)</b>, " +
      "interrogé via l'API d'élévation d'Open-Meteo. Treize points sont échantillonnés par casier : le centre, " +
      "les six sommets et les six milieux d'arêtes — <b>" + fmt(77116) + "</b> points au total. " +
      "L'altitude affichée est leur moyenne.</p>" +
      "<h3>Classes de relief</h3><table><tr><th>Classe</th><th>Règle</th></tr>";
    W.tables.relief.forEach(function (r) { t += "<tr><td><b>" + r.nom + "</b></td><td>" + r.regle + "</td></tr>"; });
    t += "</table><h3>Eau</h3><table><tr><th>Classe</th><th>Règle</th></tr>";
    W.tables.water.forEach(function (r) { t += "<tr><td><b>" + r.nom + "</b></td><td>" + r.regle + "</td></tr>"; });
    t += "</table><h3>Couleurs</h3><p>En vue « Relief », la teinte suit l'altitude : vert en plaine, ocre puis " +
      "brun en moyenne montagne, gris et blanc au-dessus de 2 300 m. Le relief assombrit légèrement la tuile, " +
      "et un bruit déterministe lui donne du grain.</p>" +
      "<h3>Rivières</h3><p>" + W.rivers.length + " tronçons issus de <b>Natural Earth 1:10M</b> " +
      "(<i>rivers, lake centerlines</i> et <i>rivers Europe</i>), reprojetés en Lambert-93 et conservés " +
      "lorsqu'au moins 45 % de leurs points tombent sur un casier français.</p>";
    return t;
  } });
  PEDIA.push({ id: "pop", t: "Population", html: function () {
    return "<h2>Population</h2><p>La France métropolitaine comptait <b>" + fmt(nation.population) +
      "</b> habitants répartis dans <b>" + fmt(nation.communes) + "</b> communes, sur <b>" + fmt(nation.km2) +
      "</b> km².</p>" +
      "<h3>Du territoire communal au casier</h3><p>Chaque commune est localisée par son centre géographique " +
      "(API Géo / IGN). Chaque casier est rattaché à la commune dont le centre est le plus proche, à l'intérieur " +
      "de son département. La population d'une commune est répartie à parts égales entre les casiers qui la " +
      "prennent pour plus proche voisine ; si aucun ne le fait — c'est le cas des communes plus petites que la " +
      "maille — elle est versée au casier qui contient son centre. La somme sur la carte est donc exactement " +
      "la population métropolitaine, à l'habitant près.</p>" +
      "<h3>Densité</h3><p>Population du casier divisée par " + nf1.format(HEXA) + " km². Pour Paris, la carte " +
      "additionne plusieurs arrondissements et communes limitrophes dans un même casier : la densité lue est " +
      "celle du casier, pas celle d'une commune.</p>";
  } });
  PEDIA.push({ id: "villes", t: "Villes", html: function () {
    return "<h2>Villes</h2><p><b>" + fmt(cities.length) + "</b> communes sont portées sur la carte. " +
      "La population affichée est celle de la <b>commune</b> (populations légales INSEE), pas celle de " +
      "l'agglomération : Marseille pèse plus que Lyon sur ce critère alors que l'aire lyonnaise est plus " +
      "peuplée.</p><h3>Bassin de 15 km</h3><p>Pour corriger cet effet de découpage, chaque ville porte aussi " +
      "la somme des populations communales dont le centre tombe à moins de <b>15 km</b> du sien. C'est un " +
      "calcul fait ici, pas une définition officielle — l'INSEE utilise les <i>unités urbaines</i> et les " +
      "<i>aires d'attraction des villes</i>, qui suivent les limites communales et le flux des navetteurs.</p>" +
      "<h3>Lire une bannière</h3><ul>" +
      "<li>Le <b>chiffre</b> est la population communale ; sa <b>couleur</b> dit la classe de taille, " +
      "du vert (moins de 15 000) au doré (plus de 600 000).</li>" +
      "<li>L'<b>étoile</b> \u2605 marque la capitale.</li>" +
      "<li>Le <b>médaillon</b> de droite donne le secteur où la ville est la plus spécialisée : " +
      "la part de ses emplois dans ce secteur rapportée à la part moyenne des 988 villes de la carte " +
      "(emplois au lieu de travail, INSEE 2022). Le Havre \U0001F69B, Cannes \U0001F37D, Dunkerque \U0001F3ED.</li>" +
      "<li>Les <b>grands noms en filigrane</b> sont les régions, puis les départements quand on zoome.</li></ul>" +
      "<h3>Seuils d'affichage</h3><p>Les bannières apparaissent par paliers de zoom et s'effacent lorsqu'elles " +
      "se recouvrent : la plus peuplée gagne. Dézoomée, la carte ne montre que les grandes villes ; " +
      "zoomée, elle descend jusqu'aux communes de 10 000 habitants.</p>";
  } });
  if (lensFile && lensFile.lenses.length) PEDIA.push({ id: "lens", t: "Lentilles", html: function () {
    var t = "<h2>Lentilles</h2><p>Une lentille recolore les casiers selon une variable. " +
      "Il y en a <b>" + lensFile.lenses.length + "</b>. Sauf mention contraire, l'échelle est bornée aux " +
      "3<sup>e</sup> et 97<sup>e</sup> centiles pour qu'une poignée de valeurs extrêmes n'écrase pas le reste.</p>";
    var groups = [], byg = {};
    lensFile.lenses.forEach(function (L) {
      var g = L.groupe || "Autres";
      if (!byg[g]) { byg[g] = []; groups.push(g); }
      byg[g].push(L);
    });
    groups.forEach(function (g) {
      t += "<h3>" + g + "</h3><table><tr><th>Lentille</th><th>Unité</th><th>Maille</th><th>Source</th></tr>";
      byg[g].forEach(function (L) {
        t += "<tr><td><b>" + (L.emoji || "") + " " + L.nom + "</b><br><span style='opacity:.7'>" +
          (L.description || "") + "</span></td><td>" + L.unit + "</td><td>" +
          ({ cell: "casier", dept: "département", commune: "commune" }[L.by] || L.by) +
          "</td><td>" + (L.source || "") + "</td></tr>";
      });
      t += "</table>";
    });
    return t;
  } });
  if (resFile && resFile.items.length) PEDIA.push({ id: "res", t: "Ressources", html: function () {
    var t = "<h2>Ressources</h2><p>" + (resFile.note || "") + "</p><table><tr><th></th><th>Type</th><th>Sites</th><th>Total</th></tr>";
    Object.keys(resFile.types).forEach(function (k) {
      var T = resFile.types[k];
      var its = resFile.items.filter(function (x) { return x.type === k; });
      t += "<tr><td style='font-size:17px'>" + T.emoji + "</td><td><b>" + T.nom + "</b><br><span style='opacity:.7'>" +
        (T.description || "") + "</span></td><td>" + its.length + "</td><td>" +
        fmt(its.reduce(function (a, b) { return a + (b.value || 0); }, 0)) + " " + T.unit + "</td></tr>";
    });
    return t + "</table>";
  } });
  if (lensById("temperature")) PEDIA.push({ id: "clim", t: "Climat", html: function () {
    var ns = (nation && nation.stats) || {};
    var t = "<h2>Le climat, normales 1991-2020</h2>" +
      "<p>Cinq lentilles viennent des <b>données climatologiques mensuelles de Météo-France</b>, " +
      "publiées en open data. Pour chaque poste de mesure, on a repris les trente années " +
      "1991-2020 mois par mois, en ne gardant que les postes qui ont au moins vingt années " +
      "complètes pour chacun des douze mois. C'est la définition d'une « normale ».</p>" +
      "<table><tr><th>Lentille</th><th>Postes</th><th>Moyenne du pays</th></tr>" +
      "<tr><td>🌡 Température moyenne</td><td>1 684</td><td>" + fmtVal("deg", ns.temperature) + "</td></tr>" +
      "<tr><td>🌧 Précipitations</td><td>3 151</td><td>" + fmtVal("mm", ns.pluie) + "</td></tr>" +
      "<tr><td>❄ Jours de gelée</td><td>1 685</td><td>" + fmtVal("jrs", ns.gel) + "</td></tr>" +
      "<tr><td>🔥 Jours à 30 °C ou plus</td><td>1 686</td><td>" + fmtVal("jrs", ns.chaleur) + "</td></tr>" +
      "<tr><td>☀ Ensoleillement</td><td>119</td><td>" + fmtVal("hrs", ns.soleil) + "</td></tr></table>" +
      "<h3>Comment on passe d'un poste à un casier</h3>" +
      "<p>Les postes ne sont pas répartis régulièrement et un casier n'en contient généralement aucun. " +
      "Pour chaque variable on ajuste d'abord une droite sur l'<b>altitude</b> des postes — pour la " +
      "température elle vaut −4,4 °C par millier de mètres, ce qui est le gradient attendu. " +
      "On interpole ensuite ce qui reste, l'écart de chaque poste à cette droite, en pondérant par " +
      "l'inverse du carré de la distance aux <b>douze postes les plus proches</b>. La valeur du casier " +
      "est la somme des deux, bornée aux valeurs réellement mesurées par les postes.</p>" +
      "<h3>Ce qu'il faut savoir</h3>" +
      "<p>L'ensoleillement ne repose que sur <b>119 postes</b> : Météo-France ne mesure la durée " +
      "d'insolation que sur une petite partie du réseau. Cette carte-là est donc beaucoup plus " +
      "lissée que les autres, et il ne faut pas en lire le détail local.</p>" +
      "<p>Une normale 1991-2020 n'est pas le climat d'aujourd'hui : la décennie écoulée est déjà " +
      "plus chaude que la moyenne de cette période. Et une valeur de casier est une moyenne sur " +
      "93,5 km² : en montagne, l'écart entre le fond de vallée et la crête dépasse largement " +
      "ce que le casier peut montrer.</p>";
    return t;
  } });
  if (terr) PEDIA.push({ id: "sol", t: "Occupation du sol", html: function () {
    var FN = {
      feuillus: "For\u00eat de feuillus", coniferes: "For\u00eat de conif\u00e8res", mixte: "For\u00eat mixte",
      broussaille: "For\u00eat en r\u00e9g\u00e9n\u00e9ration", champs: "Terres labour\u00e9es", vigne: "Vignes",
      verger: "Vergers et oliviers", bocage: "Agroforesterie", prairie: "Prairies et pelouses",
      garrigue: "Landes et garrigues", roche: "Rochers et sols nus", neige: "Glaciers et neiges",
      marais: "Marais et tourbi\u00e8res", eau: "Eaux int\u00e9rieures", urbain: "Tissu urbain et activit\u00e9s",
      carriere: "Carri\u00e8res et d\u00e9charges"
    };
    var cnt = {}, tot = 0;
    terr.dom.forEach(function (d) { if (d >= 0) { cnt[d] = (cnt[d] || 0) + 1; tot++; } });
    var ks = Object.keys(cnt).sort(function (a, b) { return cnt[b] - cnt[a]; });
    var t = "<h2>Ce qui couvre le sol</h2>" +
      "<p>Chaque casier porte son occupation du sol r\u00e9elle, tir\u00e9e de <b>Corine Land Cover 2018</b>, " +
      "l'inventaire europ\u00e9en en 44 postes publi\u00e9 par le minist\u00e8re de la Transition \u00e9cologique " +
      "et diffus\u00e9 par la G\u00e9oplateforme de l'IGN. La couche a \u00e9t\u00e9 lue \u00e0 " +
      "<b>350 m\u00e8tres</b> de r\u00e9solution, soit environ <b>800 points</b> par casier, et les 44 postes " +
      "ont \u00e9t\u00e9 regroup\u00e9s en seize familles. Les " + fmt(tot) + " casiers terrestres sont tous " +
      "renseign\u00e9s.</p>" +
      "<p>Les <b>pictogrammes dessin\u00e9s sur la carte</b> \u2014 arbres, sapins, sillons, rangs de vigne, " +
      "touffes d'herbe, rochers \u2014 ne sont pas d\u00e9coratifs : ils repr\u00e9sentent la famille " +
      "majoritaire du casier, et leur nombre suit la part qu'elle occupe. Ils apparaissent d\u00e8s qu'on " +
      "zoome assez pour les lire.</p>" +
      "<table><tr><th>Famille majoritaire</th><th>Casiers</th><th>Part du pays</th></tr>";
    ks.forEach(function (k) {
      t += "<tr><td>" + (FN[terr.fams[k]] || terr.fams[k]) + "</td><td>" + fmt(cnt[k]) +
        "</td><td>" + (100 * cnt[k] / tot).toFixed(1).replace(".", ",") + " %</td></tr>";
    });
    t += "</table><h3>Ce qu'il faut savoir</h3>" +
      "<p>Corine Land Cover ne descend pas sous <b>25 hectares</b> : un village, une petite for\u00eat ou " +
      "un bosquet dispara\u00eet dans la classe voisine. C'est pourquoi si peu de casiers sont \u00ab urbains \u00bb " +
      "alors que des maisons, il y en a partout : il faut qu'une ville remplisse une bonne part des 93,5 km\u00b2 " +
      "du casier pour l'emporter.</p>" +
      "<p>Le classement retenu est celui de la famille la plus \u00e9tendue, pas le seul usage du casier. " +
      "Quatre lentilles donnent la part r\u00e9elle : \ud83c\udf33 For\u00eat, \ud83c\udf3e Terres cultiv\u00e9es, " +
      "\ud83c\udfd7 Sols artificialis\u00e9s et \ud83e\udea8 Milieux naturels ouverts.</p>" +
      "<p class='muted'>Les Landes de Gascogne ressortent en \u00ab for\u00eat en r\u00e9g\u00e9n\u00e9ration \u00bb " +
      "et non en conif\u00e8res : c'est exact, Corine Land Cover y classe de vastes surfaces en peuplement " +
      "jeune apr\u00e8s les coupes et la temp\u00eate Klaus.</p>";
    return t;
  } });
  if (terroirs) PEDIA.push({ id: "terr", t: "Terroirs", html: function () {
    var A = terroirs.apps, nv = 0, byf = {}, nh = 0, mx = 0, tot = 0;
    A.forEach(function (a) { if (a.v) nv++; byf[a.f] = (byf[a.f] || 0) + 1; });
    for (var k in terroirs.hits) { var n = terroirs.hits[k].length; nh++; tot += n; if (n > mx) mx = n; }
    var fs = Object.keys(byf).sort(function (a, b) { return byf[b] - byf[a]; });
    var t = "<h2>Terroirs et appellations</h2>" +
      "<p>L'<b>INAO</b>, l'Institut national de l'origine et de la qualit\u00e9, publie en open data " +
      "la <b>d\u00e9limitation des aires g\u00e9ographiques des signes de qualit\u00e9</b> : AOC, AOP et IGP. " +
      "Ce sont de vrais polygones, dessin\u00e9s commune par commune et parfois parcelle par parcelle, " +
      "en projection Lambert-93. Le fichier en compte <b>" + fmt(A.length) + "</b>, dont <b>" + fmt(nv) +
      "</b> viticoles.</p>" +
      "<p>Pour chaque casier on tire <b>sept points</b> \u2014 le centre et six points \u00e0 mi-rayon \u2014 " +
      "et on teste lesquels tombent dans quelle aire. Un casier est compt\u00e9 dans une appellation d\u00e8s " +
      "qu'un de ces points y tombe. R\u00e9sultat : <b>" + fmt(nh) + "</b> casiers portent au moins une " +
      "appellation, soit " + (100 * nh / 5932).toFixed(1).replace(".", ",") + " % du territoire, avec " +
      (tot / nh).toFixed(1).replace(".", ",") + " appellations en moyenne et jusqu'\u00e0 <b>" + mx + "</b> pour un seul casier.</p>" +
      "<h3>Les deux lentilles</h3>" +
      "<p><b>\ud83c\udf47 Vignoble</b> ne compte que les appellations viticoles \u2014 vins, mais aussi " +
      "eaux-de-vie de vin et de marc : cognac, armagnac, fine de Bourgogne. C'est la carte du vin " +
      "fran\u00e7ais telle que l'INAO la d\u00e9limite, pas une estimation de surface plant\u00e9e. " +
      "<b>\ud83e\uddc0 Terroirs</b> compte tout le reste : fromages, viandes, charcuteries, huiles, " +
      "miels, cidres, sels, poissons.</p>" +
      "<table><tr><th>Famille</th><th>Appellations</th></tr>";
    fs.forEach(function (f) { t += "<tr><td>" + f + "</td><td>" + fmt(byf[f]) + "</td></tr>"; });
    t += "</table>" +
      "<h3>Ce qu'il faut savoir</h3>" +
      "<p>Une aire d'appellation n'est pas une surface cultiv\u00e9e : l'aire de l'AOC Bordeaux " +
      "couvre presque tout le d\u00e9partement de la Gironde, vignes ou non. Les grands crus, eux, sont " +
      "d\u00e9limit\u00e9s \u00e0 la parcelle : Pomerol ou Margaux ne touchent qu'un ou deux casiers, " +
      "ce qui est exact. Et comme les aires se superposent, un casier de la C\u00f4te-d'Or peut porter " +
      "l'appellation r\u00e9gionale, la communale, le premier cru et le grand cru \u00e0 la fois : " +
      "c'est pourquoi Beaune en compte plus de cent.</p>" +
      "<p class='muted'>Cliquez sur une ville, une commune ou un d\u00e9partement : ses appellations " +
      "sont list\u00e9es dans le panneau.</p>";
    return t;
  } });
  if (wonders) PEDIA.push({ id: "patri", t: "Patrimoine", html: function () {
    var by = {};
    wonders.items.forEach(function (w) { by[w.c] = (by[w.c] || 0) + 1; });
    var t = "<h2>Les merveilles</h2>" +
      "<p>La base <b>Mérimée</b> du ministère de la Culture recense 46 326 immeubles protégés au " +
      "titre des monuments historiques. 43 342 d'entre eux portent des coordonnées exploitables en " +
      "métropole : ce sont eux qui alimentent la lentille « Monuments historiques », qui compte " +
      "simplement combien tombent dans chaque casier.</p>" +
      "<p>Les <b>merveilles</b> dessinées sur la carte sont un sous-ensemble choisi par une règle, " +
      "pas à la main : tous les monuments <b>classés</b> (et non simplement inscrits) appartenant " +
      "à une catégorie repérable de loin, plus toutes les cathédrales et basiliques. Soit " +
      fmt(wonders.items.length) + " merveilles. Plus on zoome, plus il s'en affiche : à petite " +
      "échelle la carte ne garde qu'une merveille par zone, la plus importante.</p>" +
      "<table><tr><th></th><th>Catégorie</th><th>Merveilles</th></tr>";
    (wonders.cats || []).forEach(function (c) {
      if (!by[c.k]) return;
      t += "<tr><td style='font-size:17px'>" + c.e + "</td><td>" + c.l + "</td><td>" + fmt(by[c.k]) + "</td></tr>";
    });
    t += "</table><p class='muted'>Le bouton « 🏛 Merveilles », ou la touche W, les affiche. " +
      "Toutes sont dans la recherche : tapez un nom de château ou d'abbaye.</p>";
    return t;
  } });
  if (nation && nation.eco) PEDIA.push({ id: "eco", t: "\u00c9conomie", html: function () {
    var E = nation.eco, t = "";
    t += "<h2>\u00c9conomie</h2><p>La France m\u00e9tropolitaine compte <b>" + fmt(E.emplois) +
      "</b> emplois au lieu de travail, soit <b>" + nf1.format(E.actifs_pour_100) +
      "</b> pour 100 habitants. Tout ce qui suit vient d'une seule source : le recensement " +
      "INSEE 2023, emploi par secteur d'activit\u00e9 (NAF A38).</p>";

    t += "<h3>O\u00f9 travaille la France</h3><div class='ecomix'>";
    var mx = E.secteurs[0][1];
    E.secteurs.forEach(function (r) {
      t += "<div class='ecorow'><i></i><b>" + (nation.industries[r[0]] || r[0]) + "</b>" +
        "<span class='ecobar'><u style='width:" + (100 * r[1] / mx).toFixed(1) + "%;background:" +
        (nation.industry_colors[r[0]] || "#c9a45c") + "'></u></span><em>" + nf1.format(r[2]) + "\u202f%</em></div>";
    });
    t += "</div><p class='muted'>Sant\u00e9, commerce et administration font \u00e0 eux trois plus du " +
      "tiers de l'emploi du pays. L'industrie manufacturi\u00e8re en fait moins d'un dixi\u00e8me.</p>";

    t += "<h3>Les cinq rendements</h3><p>Chaque ville et chaque d\u00e9partement porte cinq rendements, " +
      "regroupements de ces m\u00eames secteurs. Leur d\u00e9finition pr\u00e9cise est dans la page " +
      "<b>Rendements</b>.</p><div class='ecomix'>";
    var ymax = 0;
    nation.yields.forEach(function (Y) { ymax = Math.max(ymax, nation.national[Y.key] || 0); });
    nation.yields.forEach(function (Y) {
      var v = nation.national[Y.key] || 0;
      t += "<div class='ecorow'><i>" + Y.emoji + "</i><b>" + Y.label + "</b>" +
        "<span class='ecobar'><u style='width:" + (100 * v / ymax).toFixed(1) + "%;background:" +
        Y.color + "'></u></span><em>" + fmtc(v) + "</em></div>";
    });
    t += "</div>";

    function classement(titre, lensId, cle, suff, note) {
      var rows = E.tops[cle] || [];
      if (!rows.length) return "";
      var h = "<h3>" + titre + "</h3><div class='ecorank'>";
      var mxv = rows[0][2] || 1;
      rows.forEach(function (r, i) {
        h += "<div class='ecorow clic' data-godept='" + r[0] + "' data-golens='" + lensId + "'>" +
          "<i>" + (i + 1) + "</i><b>" + r[1] + " <span class='muted'>(" + r[0] + ")</span></b>" +
          "<span class='ecobar'><u style='width:" + (100 * r[2] / mxv).toFixed(1) + "%'></u></span>" +
          "<em>" + nf1.format(r[2]) + suff + "</em></div>";
      });
      h += "</div>" + (note ? "<p class='muted'>" + note + "</p>" : "");
      return h;
    }
    t += classement("Les p\u00f4les d'emploi", "emploi_dens", "emploi_dens", " / 100 hab.",
      "Paris compte presque autant d'emplois que d'habitants : 1,8 million d'emplois pour " +
      "2,1 millions de r\u00e9sidents. \u00c0 l'autre bout, l'Aisne, l'Oise et l'Eure en comptent un tiers " +
      "de ce qu'elles logent d'habitants \u2014 on y habite, on travaille ailleurs. " +
      "Cliquez une ligne pour y aller.");
    t += classement("Les d\u00e9partements les plus industriels", "eco_manuf", "eco_manuf", "\u202f%",
      "Part de l'emploi dans l'industrie manufacturi\u00e8re. Le haut du classement n'est pas " +
      "dans les anciens bassins mini\u00e8rs mais dans l'Ouest et l'Est ruraux.");
    t += classement("Les plus agricoles", "eco_agri", "eco_agri", "\u202f%", "");
    t += classement("Les plus m\u00e9tropolitains", "eco_metro", "eco_metro", "\u202f%",
      "Information-communication, finance-assurance, \u00e9tudes et ing\u00e9nierie.");
    t += classement("Les plus touristiques", "eco_tourisme", "eco_tourisme", "\u202f%",
      "Part de l'h\u00e9bergement et de la restauration : montagne, littoral, Paris.");
    t += classement("Les plus logistiques", "eco_logistique", "eco_logistique", "\u202f%",
      "Roissy et le port de Gennevilliers placent le Val-d'Oise et la Seine-Saint-Denis en t\u00eate.");
    t += classement("O\u00f9 l'emploi public et social p\u00e8se le plus", "eco_public", "eco_public", "\u202f%",
      "Administration, enseignement, sant\u00e9 et action sociale. Cette part monte l\u00e0 o\u00f9 " +
      "l'emploi priv\u00e9 est rare : elle mesure autant la pr\u00e9sence publique que l'absence du reste.");

    t += "<h3>Les douze premiers bassins d'emploi</h3><table><tr><th>Commune</th><th>Emplois</th>" +
      "<th>Pour 100 hab.</th></tr>";
    E.villes.forEach(function (v) {
      t += "<tr><td><b>" + v[0] + "</b></td><td>" + fmt(v[1]) + "</td><td>" + fmt(v[2]) + "</td></tr>";
    });
    t += "</table><p class='muted'>Emplois de la <b>commune</b>, pas de l'agglom\u00e9ration : " +
      "La D\u00e9fense est compt\u00e9e \u00e0 Puteaux et Courbevoie, pas \u00e0 Paris.</p>";

    t += "<h3>Ce que ces chiffres ne disent pas</h3><p>" + E.note + " Une commune-dortoir affiche donc " +
      "peu d'emplois m\u00eame si beaucoup d'actifs y vivent. Rien ici ne mesure la <b>richesse produite</b> : " +
      "l'INSEE ne publie pas de PIB par d\u00e9partement dans les jeux utilis\u00e9s par cette carte. " +
      "Un emploi industriel et un emploi de service comptent pour un, quelle que soit leur valeur " +
      "ajout\u00e9e. Pour le revenu des habitants, voir les lentilles <b>Niveau de vie</b> et " +
      "<b>Taux de pauvret\u00e9</b>, qui viennent de Filosofi et se lisent au lieu de r\u00e9sidence.</p>";
    return t;
  } });
  if (nation && nation.yields) PEDIA.push({ id: "rend", t: "Rendements", html: function () {
    var t = "<h2>Rendements</h2><p>Comme dans un jeu de stratégie, chaque ville et chaque département porte " +
      "cinq rendements. Ici ce ne sont pas des points mais des <b>emplois au lieu de travail</b>, comptés par " +
      "l'INSEE au recensement de 2023 et répartis selon la nomenclature d'activités <b>NAF A38</b>. " +
      "La France métropolitaine en compte <b>" + fmt(nation.emplois) + "</b>.</p>" +
      "<table><tr><th></th><th>Rendement</th><th>Secteurs comptés</th><th>France</th></tr>";
    nation.yields.forEach(function (Y) {
      t += "<tr><td style='font-size:17px'>" + Y.emoji + "</td><td><b>" + Y.label + "</b></td><td>" +
        (Y.description || "") + "</td><td>" + fmt(nation.national[Y.key]) + "</td></tr>";
    });
    t += "</table><h3>Ce qui n'est pas compté</h3><p>Les cinq rendements ne couvrent pas tout l'emploi : " +
      "l'administration publique, l'enseignement, la santé, l'action sociale, les services administratifs et " +
      "les autres services restent en dehors. Ils apparaissent en revanche dans le détail « emplois par secteur » " +
      "de chaque fiche. La somme des cinq rendements vaut donc moins que l'emploi total.</p>" +
      "<h3>Lieu de travail, pas lieu de résidence</h3><p>Un emploi est compté là où il s'exerce. Une commune-dortoir " +
      "affiche donc peu d'emplois même si beaucoup d'actifs y vivent, et un pôle d'emploi en affiche plus que " +
      "d'habitants : La Défense, Toulouse-Blagnac ou une centrale nucléaire font gonfler leur commune.</p>" +
      "<h3>Décimales</h3><p>Le recensement est une enquête : l'INSEE publie des effectifs pondérés, non entiers. " +
      "Les nombres affichés sont arrondis à l'unité, ce qui explique de petits écarts dans les totaux.</p>";
    return t;
  } });
  if (nation && nation.stats && nation.stats.elec) PEDIA.push({ id: "elec", t: "Élections", html: function () {
    var e = nation.stats.elec;
    var t = "<h2>Présidentielle 2022</h2><p>Les résultats définitifs des <b>10 et 24 avril 2022</b>, publiés " +
      "commune par commune par le ministère de l'Intérieur, sont répartis sur les casiers exactement comme la " +
      "population : chaque commune verse ses voix aux casiers qu'elle touche. <b>34 728</b> des 34 746 communes " +
      "métropolitaines ont été appariées ; les autres ont changé de code depuis 2022.</p>" +
      "<h3>Premier tour, France métropolitaine</h3><table><tr><th></th><th>Candidat</th><th>Suffrages exprimés</th></tr>";
    e.t1.forEach(function (r) {
      t += "<tr><td><span style='display:inline-block;width:10px;height:10px;border-radius:2px;background:" +
        (CANDCOL[r[0]] || "#8a8f84") + "'></span></td><td><b>" + r[0] + "</b></td><td>" +
        nf1.format(r[1] * 100) + " %</td></tr>";
    });
    t += "</table><p>Abstention au premier tour : <b>" + nf1.format(e.abst * 100) + " %</b> des " +
      fmt(e.ins) + " inscrits métropolitains.</p>";
    if (e.t2) t += "<h3>Second tour</h3><p>Emmanuel Macron <b>" + nf1.format(e.t2[0] * 100) + " %</b>, " +
      "Marine Le Pen <b>" + nf1.format(e.t2[1] * 100) + " %</b> des suffrages exprimés en métropole " +
      "(58,5 / 41,5 avec l'outre-mer et les Français de l'étranger, que cette carte ne couvre pas).</p>";
    t += "<h3>Trois lentilles</h3><p><b>Qui arrive en tête</b> colorie chaque casier par le candidat le mieux " +
      "placé au premier tour : c'est une carte catégorielle, pas une carte de score — un casier « Le Pen » peut " +
      "l'être avec 24 % comme avec 45 %. <b>Macron / Le Pen</b> donne le score du second tour, avec le blanc " +
      "de l'échelle exactement à 50 %. <b>Abstention</b> rapporte les abstentionnistes aux inscrits.</p>" +
      "<p class='muted'>Un casier n'est pas une circonscription : il ne sert qu'à regarder la géographie du vote, " +
      "pas à recompter une élection.</p>";
    return t;
  } });
  if (drom && drom.islands.length) PEDIA.push({ id: "om", t: "Outre-mer", html: function () {
    var t = "<h2>Les cinq départements d'outre-mer</h2>" +
      "<p>La Guadeloupe, la Martinique, la Guyane, La Réunion et Mayotte sont dessinées en <b>encarts</b>, " +
      "à gauche de la métropole. Chacune a sa propre grille hexagonale et sa propre échelle : un casier " +
      "métropolitain couvre 93,5 km², un casier guyanais bien davantage, un casier mahorais beaucoup moins. " +
      "C'est le prix à payer pour que des territoires 300 fois plus petits que la France restent lisibles.</p>" +
      "<table><tr><th>Territoire</th><th>Habitants</th><th>Superficie</th><th>Communes</th><th>Casier</th><th>Point haut</th></tr>";
    drom.islands.forEach(function (I) {
      t += "<tr><td><b>" + I.nom + "</b> (" + I.code + ")</td><td>" + fmt(I.population) + "</td><td>" +
        fmt(I.km2) + " km²</td><td>" + I.ncom + "</td><td>" + nf1.format(I.hex_area_km2) + " km²</td><td>" +
        fmt(Math.max.apply(null, I.elev)) + " m</td></tr>";
    });
    var tot = drom.islands.reduce(function (a, I) { return a + I.population; }, 0);
    t += "</table><p>Soit <b>" + fmt(tot) + "</b> habitants, qui s'ajoutent aux " +
      fmt(nation.population) + " de la métropole.</p>" +
      "<h3>Ce qu'on y voit et ce qu'on n'y voit pas</h3>" +
      "<p>Les lentilles de population, de logement, d'emploi, de revenus et d'élections fonctionnent sur les " +
      "encarts quand l'INSEE publie la donnée pour ces communes. Les lentilles bâties sur des séries " +
      "métropolitaines — l'évolution depuis 1968, le chômage par casier, les ressources électriques — " +
      "restent vides outre-mer : les casiers y apparaissent alors en gris.</p>" +
      "<p class='muted'>Les chiffres nationaux affichés en haut de l'écran (population, emplois, rendements) " +
      "sont ceux de la <b>France métropolitaine seule</b>, pour rester cohérents avec la grande carte. " +
      "Les totaux d'outre-mer sont dans ce tableau et dans chaque fiche.</p>" +
      "<h3>Comment les encarts sont construits</h3>" +
      "<p>Mêmes règles qu'en métropole : contours départementaux de l'IGN, altitudes Copernicus DEM via " +
      "Open-Meteo (13 points par casier), communes et populations légales de l'INSEE via geo.api.gouv.fr, " +
      "résultats électoraux du ministère de l'Intérieur.</p>";
    return t;
  } });
  PEDIA.push({ id: "vie", t: "Niveau de vie", html: function () {
    return "<h2>Niveau de vie et pauvreté</h2>" +
      "<p>Le <b>niveau de vie</b> est le revenu disponible d'un ménage — salaires, revenus du patrimoine, " +
      "prestations sociales, impôts directs déduits — divisé par son nombre d'unités de consommation. " +
      "L'INSEE le calcule dans le dispositif <b>Filosofi</b>, à partir des déclarations fiscales et des " +
      "fichiers sociaux ; les chiffres affichés sont ceux de l'année <b>2023</b>.</p>" +
      "<h3>Pourquoi la carte a des trous</h3><p>Le secret statistique interdit de publier le revenu médian " +
      "des communes trop petites : l'INSEE le diffuse pour environ <b>30 800</b> des 34 746 communes " +
      "métropolitaines. Les casiers sans aucune commune renseignée restent gris.</p>" +
      "<h3>Une moyenne de médianes</h3><p>Un casier recouvre souvent plusieurs communes. On ne peut pas " +
      "additionner des médianes : la valeur affichée est la <b>moyenne des médianes communales, pondérée par " +
      "la population</b>. C'est une approximation honnête, pas la médiane réelle du casier.</p>" +
      "<h3>Le taux de pauvreté</h3><p>Part de la population vivant sous <b>60 % du niveau de vie médian " +
      "national</b>. L'INSEE ne le publie que pour les communes assez peuplées : la carte le montre donc " +
      "au <b>département</b>, où il est complet. Les fiches de ville affichent le taux communal quand il existe.</p>" +
      "<p class='muted'>Aucun total national n'est calculé ici à partir de ces données : la population de " +
      "référence de Filosofi n'est pas celle du recensement, et une moyenne pondérée maison donnerait un " +
      "chiffre faux. Pour le taux national, se reporter aux publications de l'INSEE.</p>";
  } });
  PEDIA.push({ id: "src", t: "Sources", html: function () {
    var rows = [
      ["Contours des départements et régions", "IGN / OpenStreetMap via france-geojson (Grégoire David)", "Licence ouverte"],
      ["Communes : code, nom, population, superficie, centre", "API Géo (Etalab) — populations légales INSEE", "Licence ouverte"],
      ["Altitude", "Copernicus DEM GLO-90, via l'API d'élévation Open-Meteo", "Copernicus / CC-BY"],
      ["Rivières, lacs, contours des pays voisins", "Natural Earth 1:10M", "Domaine public"],
      ["Climat : normales 1991-2020", "Météo-France, données climatologiques de base — mensuelles", "Licence ouverte"],
      ["Monuments historiques", "Base Mérimée, ministère de la Culture — immeubles protégés", "Licence ouverte"],
      ["Projection", "Lambert-93 (EPSG:2154), implémentée à la main (Lambert conique conforme sécante). Les encarts d'outre-mer utilisent chacun une projection locale équirectangulaire.", "—"]
    ];
    if (nation && nation.sources) rows = rows.concat(nation.sources);
    var t = "<h2>Sources</h2><table><tr><th>Donnée</th><th>Source</th><th>Licence</th></tr>";
    rows.forEach(function (r) { t += "<tr><td>" + r[0] + "</td><td>" + r[1] + "</td><td>" + r[2] + "</td></tr>"; });
    t += "</table><h3>Vérifier</h3><p>Chaque chiffre affiché peut être retrouvé dans les fichiers " +
      "<code>data/*.json</code> servis avec cette page. Rien n'est calculé dans le navigateur à part " +
      "les densités, les sommes et le rendu.</p>" +
      "<h3>Inspiration</h3><p>Cette carte reprend l'idée de <b>usaciv</b> d'Andrej Karpathy, qui dessine " +
      "les États-Unis comme une carte de jeu 4X. Le code et les données ici sont indépendants.</p>";
    return t;
  } });
}
var pediaPage = "intro";
function openPedia(id) {
  pediaPage = id || pediaPage;
  var nav = $("#pedia-nav"), body = $("#pedia-body");
  nav.innerHTML = "";
  PEDIA.forEach(function (p) {
    var b = document.createElement("button");
    b.textContent = p.t; b.className = p.id === pediaPage ? "on" : "";
    b.onclick = function () { openPedia(p.id); };
    nav.appendChild(b);
  });
  var pg = PEDIA.filter(function (p) { return p.id === pediaPage; })[0] || PEDIA[0];
  body.innerHTML = pg.html();
  Array.prototype.forEach.call(body.querySelectorAll("[data-godept]"), function (el) {
    el.onclick = function () {
      var code = el.dataset.godept, di = -1;
      W.departements.forEach(function (d, k) { if (d.code === code) di = k; });
      if (di < 0) return;
      if (el.dataset.golens) setLens(el.dataset.golens);
      closeModals();
      zoomDept(di);
    };
  });
  body.scrollTop = 0;
  $("#pedia").hidden = false;
}

// ---------------------------------------------------------------- bandeau national
function renderTopbar() {
  if (!nation) return;
  var el = $("#yields"), h = "";
  h += "<div class='y clic' data-pedia='pop' title='Almanach : Population'>👥 <b>" + fmtc(nation.population) + "</b> hab.</div>";
  h += "<div class='y clic' data-pedia='intro' title='Almanach : La carte'>🗺 <b>" + fmtc(nation.km2) + "</b> km²</div>";
  h += "<div class='y clic' data-pedia='villes' title='Almanach : Villes'>🏘 <b>" + fmt(nation.communes) + "</b> communes</div>";
  if (nation.yields && nation.national) {
    nation.yields.forEach(function (Y) {
      var v = nation.national[Y.key];
      if (v === undefined || v === null) return;
      h += "<div class='y clic' data-pedia='eco' title='" + (Y.description || "").replace(/"/g, "") + "'>" + Y.emoji +
        " <b>" + (Y.unit === "eur" ? fmtc(v) + " €" : fmtc(v)) + "</b></div>";
    });
  }
  el.innerHTML = h;
  Array.prototype.forEach.call(el.querySelectorAll("[data-pedia]"), function (d) {
    d.onclick = function () { buildPedia(); openPedia(d.dataset.pedia); };
  });
}

// ---------------------------------------------------------------- URL
var hashT = 0;
function pushHashSoon() { clearTimeout(hashT); hashT = setTimeout(pushHash, 400); }
function pushHash() {
  var p = [Math.round(cam.x), Math.round(cam.y), cam.s.toFixed(3)];
  if (state.lens) p.push(state.lens.id);
  history.replaceState(null, "", "#" + p.join(","));
}
function readHash() {
  var p = (location.hash || "").slice(1).split(",");
  if (p.length >= 3 && !isNaN(+p[0])) {
    cam.x = +p[0]; cam.y = +p[1]; cam.s = +p[2];
    if (p[3]) setTimeout(function () { setLens(p[3]); }, 0);
    clampCam(); return true;
  }
  return false;
}

var toastEl = $("#toast"), toastT = 0;
function toast(msg, ms) {
  if (!toastEl) return;
  toastEl.textContent = msg; toastEl.hidden = false;
  clearTimeout(toastT);
  toastT = setTimeout(function () { toastEl.hidden = true; }, ms || 4200);
}

// ---------------------------------------------------------------- métriques
function METRICS(kind) {
  var m = [];
  if (kind === "ville") {
    m.push({ k: "population", n: "Population de la commune", f: "n", g: function (c) { return c.population; } });
    m.push({ k: "pop15", n: "Population dans 15 km", f: "n", g: function (c) { return c.pop15; } });
    m.push({ k: "densite", n: "Densité communale (hab/km²)", f: "n", g: function (c) { return c.population / c.km2; } });
    m.push({ k: "km2", n: "Superficie (km²)", f: "f1", g: function (c) { return c.km2; } });
    m.push({ k: "alt", n: "Altitude du casier (m)", f: "n", g: function (c) { return W.elev[c.cell]; } });
    m.push({ k: "emplois", n: "Emplois au lieu de travail", f: "n", g: function (c) { return c.emplois; } });
  } else {
    m.push({ k: "population", n: "Population", f: "n", g: function (d) { return d.population; } });
    m.push({ k: "densite", n: "Densité (hab/km²)", f: "f1", g: function (d) { return d.population / d.km2; } });
    m.push({ k: "km2", n: "Superficie (km²)", f: "n", g: function (d) { return d.km2; } });
    m.push({ k: "communes", n: "Nombre de communes", f: "n", g: function (d) { return d.communes; } });
    m.push({ k: "alt_moy", n: "Altitude moyenne (m)", f: "n", g: function (d) { return d.alt_moy; } });
    m.push({ k: "alt_max", n: "Point le plus haut (m)", f: "n", g: function (d) { return d.alt_max; } });
    m.push({ k: "emplois", n: "Emplois au lieu de travail", f: "n", g: function (d) { return d.emplois; } });
  }
  (nation && nation.yields || []).forEach(function (Y) {
    m.push({ k: "y_" + Y.key, n: Y.emoji + " " + Y.label + " (emplois)", f: "n",
      g: function (o) { return o.yields && o.yields[Y.key]; } });
  });
  STATDEF.forEach(function (d) {
    m.push({ k: "s_" + d[0], n: d[1] + " " + d[2], f: d[3], g: function (o) { return o.stats && o.stats[d[0]]; } });
  });
  m.push({ k: "e_t2", n: "🗳 Macron au 2ᵉ tour 2022", f: "pct",
    g: function (o) { return o.stats && o.stats.elec && o.stats.elec.t2 ? o.stats.elec.t2[0] : null; } });
  m.push({ k: "e_abs", n: "🚫 Abstention au 1ᵉʳ tour 2022", f: "pct",
    g: function (o) { return o.stats && o.stats.elec ? o.stats.elec.abst : null; } });
  m.push({ k: "e_top", n: "🏁 En tête au 1ᵉʳ tour 2022", f: "txt",
    g: function (o) { return o.stats && o.stats.elec && o.stats.elec.t1 && o.stats.elec.t1.length ? o.stats.elec.t1[0][1] : null; },
    lab: function (o) { return o.stats && o.stats.elec && o.stats.elec.t1 && o.stats.elec.t1.length ? o.stats.elec.t1[0][0] : "—"; } });
  return m;
}

// ---------------------------------------------------------------- explorateur
var expState = { kind: "ville", metric: "population", desc: true, min: 0 };
function openExplorer() {
  buildExplorer();
  $("#explorer").hidden = false;
}
function buildExplorer() {
  var ms = METRICS(expState.kind);
  if (!ms.filter(function (m) { return m.k === expState.metric; }).length) expState.metric = ms[0].k;
  var ctl = $("#explorer-ctl");
  ctl.innerHTML =
    "<select id='exp-kind'><option value='ville'" + (expState.kind === "ville" ? " selected" : "") + ">Les 988 villes</option>" +
    "<option value='dept'" + (expState.kind === "dept" ? " selected" : "") + ">Les 96 départements</option></select>" +
    "<select id='exp-metric'>" + ms.map(function (m) {
      return "<option value='" + m.k + "'" + (m.k === expState.metric ? " selected" : "") + ">" + m.n + "</option>";
    }).join("") + "</select>" +
    "<select id='exp-dir'><option value='1'" + (expState.desc ? " selected" : "") + ">Du plus grand au plus petit</option>" +
    "<option value='0'" + (expState.desc ? "" : " selected") + ">Du plus petit au plus grand</option></select>" +
    (expState.kind === "ville" ? "<select id='exp-min'>" + [0, 20000, 50000, 100000].map(function (v) {
      return "<option value='" + v + "'" + (v === expState.min ? " selected" : "") + ">" +
        (v ? "au-dessus de " + fmt(v) + " hab." : "toutes les villes") + "</option>";
    }).join("") + "</select>" : "");
  ctl.querySelector("#exp-kind").onchange = function (e) { expState.kind = e.target.value; buildExplorer(); };
  ctl.querySelector("#exp-metric").onchange = function (e) { expState.metric = e.target.value; buildExplorer(); };
  ctl.querySelector("#exp-dir").onchange = function (e) { expState.desc = e.target.value === "1"; buildExplorer(); };
  var mn = ctl.querySelector("#exp-min");
  if (mn) mn.onchange = function (e) { expState.min = +e.target.value; buildExplorer(); };

  var M = ms.filter(function (m) { return m.k === expState.metric; })[0];
  var items = expState.kind === "ville"
    ? cities.filter(function (c) { return c.population >= expState.min; }).map(function (c, i) {
        return { o: c, nom: c.nom, sub: W.departements[c.dept].code, go: function () { closeModals(); flyTo(c.x, c.y, 3.2); openCity(c); } };
      })
    : W.departements.map(function (d, i) {
        return { o: d, nom: d.nom, sub: d.code, go: function () { closeModals(); zoomDept(i); } };
      });
  items = items.filter(function (it) { var v = M.g(it.o); return v !== null && v !== undefined && !isNaN(v); });
  items.forEach(function (it) { it.v = M.g(it.o); });
  items.sort(function (a, b) { return expState.desc ? b.v - a.v : a.v - b.v; });
  var mx = Math.max.apply(null, items.map(function (i) { return Math.abs(i.v); })) || 1;
  $("#explorer-body").innerHTML = "<table class='exp'><thead><tr><th></th><th>" +
    (expState.kind === "ville" ? "Ville" : "Département") + "</th><th></th><th style='text-align:right'>" +
    M.n + "</th></tr></thead><tbody>" + items.map(function (it, i) {
      return "<tr data-i='" + i + "'><td class='r'>" + (i + 1) + "</td><td>" + it.nom + "</td>" +
        "<td class='r'>" + it.sub + "</td><td class='n'>" +
        (M.f === "txt" ? M.lab(it.o) + " <span style='color:var(--ink-faint)'>" + nf1.format(it.v * 100) + " %</span>"
                       : fmtVal(M.f, it.v)) +
        "<div class='expbar' style='width:" + (100 * Math.abs(it.v) / mx).toFixed(1) + "%'></div></td></tr>";
    }).join("") + "</tbody></table>";
  Array.prototype.forEach.call($("#explorer-body").querySelectorAll("tr[data-i]"), function (tr) {
    tr.onclick = function () { items[+tr.dataset.i].go(); };
  });
  expState.items = items; expState.M = M;
}

// ---------------------------------------------------------------- duel de villes
var duelState = { a: null, b: null };
function openDuel(a, b) {
  var big = cities.slice().sort(function (x, y) { return y.population - x.population; });
  duelState.a = a || duelState.a || big[0].code;
  duelState.b = b || duelState.b || big[1].code;
  buildDuel();
  $("#duel").hidden = false;
}
function cityByCode(code) { return cities.filter(function (c) { return c.code === code; })[0]; }
function buildDuel() {
  var list = cities.slice().sort(function (a, b) { return a.nom.localeCompare(b.nom, "fr"); });
  function sel(id, cur) {
    return "<select id='" + id + "'>" + list.map(function (c) {
      return "<option value='" + c.code + "'" + (c.code === cur ? " selected" : "") + ">" + c.nom +
        " (" + W.departements[c.dept].code + ")</option>";
    }).join("") + "</select>";
  }
  var ctl = $("#duel-ctl");
  ctl.innerHTML = sel("duel-a", duelState.a) + "<span class='muted'>contre</span>" + sel("duel-b", duelState.b) +
    "<button class='btn' id='duel-rand'>🎲 au hasard</button>";
  ctl.querySelector("#duel-a").onchange = function (e) { duelState.a = e.target.value; buildDuel(); };
  ctl.querySelector("#duel-b").onchange = function (e) { duelState.b = e.target.value; buildDuel(); };
  ctl.querySelector("#duel-rand").onclick = function () {
    var big = cities.filter(function (c) { return c.population > 30000; });
    duelState.a = big[Math.floor(Math.random() * big.length)].code;
    duelState.b = big[Math.floor(Math.random() * big.length)].code;
    buildDuel();
  };
  var A = cityByCode(duelState.a), B = cityByCode(duelState.b);
  if (!A || !B) { $("#duel-body").innerHTML = ""; return; }
  var ms = METRICS("ville");
  var rows = ms.map(function (M) {
    var va = M.g(A), vb = M.g(B);
    if ((va === null || va === undefined) && (vb === null || vb === undefined)) return "";
    var wa = "", wb = "";
    if (M.f !== "txt" && va != null && vb != null) { if (va > vb) wa = " win"; else if (vb > va) wb = " win"; }
    var fa = M.f === "txt" ? M.lab(A) : fmtVal(M.f, va);
    var fb = M.f === "txt" ? M.lab(B) : fmtVal(M.f, vb);
    return "<tr><td class='a" + wa + "'>" + fa + "</td><td class='lab'>" + M.n + "</td><td class='b" + wb + "'>" + fb + "</td></tr>";
  }).join("");
  $("#duel-body").innerHTML = "<table class='duel'><thead><tr><th>" + A.nom + "</th><th></th><th>" + B.nom +
    "</th></tr></thead><tbody>" + rows + "</tbody></table>" +
    "<p class='muted' style='margin-top:12px;font-size:11.5px'>En doré, la valeur la plus haute des deux — ce qui n'est pas toujours " +
    "la meilleure. Toutes les valeurs sont celles de la commune, pas de l'agglomération, sauf « population dans 15 km ».</p>";
}

// ---------------------------------------------------------------- missions
var MISSIONS = [
  { e: "💼", t: "O\u00f9 travaille la France", d: "Les emplois pour 100 habitants : p\u00f4les d'emploi contre d\u00e9partements-dortoirs.", lens: "emploi_dens" },
  { e: "🧭", t: "Chacun son m\u00e9tier", d: "Le secteur o\u00f9 chaque d\u00e9partement p\u00e8se le plus lourd.", lens: "eco_spec" },
  { e: "🏭", t: "Ce qui reste d'industrie", d: "La part de l'emploi manufacturier, d\u00e9partement par d\u00e9partement.", lens: "eco_manuf" },
  { e: "🌳", t: "La France foresti\u00e8re", d: "Un tiers du pays est bois\u00e9. O\u00f9, exactement.", lens: "foret" },
  { e: "🌾", t: "Le grenier du pays", d: "Les terres cultiv\u00e9es : labours, vignes, vergers.", lens: "cultures" },
  { e: "🏗", t: "Le b\u00e9ton et le bitume", d: "La part des sols artificialis\u00e9s dans chaque casier.", lens: "urbain" },
  { e: "💶", t: "Où vit-on le plus à l'aise ?", d: "Le niveau de vie médian, commune par commune.", lens: "niveau_vie" },
  { e: "🪫", t: "La France qui a le moins", d: "Le taux de pauvreté par département.", lens: "pauvrete" },
  { e: "🗳", t: "Le second tour de 2022", d: "Macron contre Le Pen, case par case.", lens: "t2_2022" },
  { e: "🏁", t: "Qui est arrivé en tête ?", d: "Le vainqueur du premier tour 2022 dans chaque casier.", lens: "t1_2022" },
  { e: "👶", t: "Naître et mourir", d: "Le solde naturel : où la France se renouvelle, où elle s’éteint.", lens: "solde_naturel" },
  { e: "📈", t: "La diagonale du vide", d: "Ce que la France a gagné et perdu depuis 1968.", lens: "evolution" },
  { e: "🏖", t: "La France des volets fermés", d: "Les résidences secondaires : littoral, montagne, villages.", lens: "secondaires" },
  { e: "🎓", t: "La France des diplômes", d: "Part des diplômés du supérieur.", lens: "diplome" },
  { e: "👵", t: "Vieillir quelque part", d: "La part des 65 ans et plus.", lens: "age65" },
  { e: "🚗", t: "Le pays de la voiture", d: "Qui prend sa voiture pour aller travailler, et qui ne peut pas faire autrement.", lens: "voiture" },
  { e: "⚡", t: "Où l'électricité est fabriquée", d: "Centrales, barrages, éoliennes et parcs solaires.", res: true, lens: null },
  { e: "⛰", t: "Les hautes terres", d: "Le relief nu : Alpes, Pyrénées, Massif central.", lens: null, go: [690, 560, 1.5] },
  { e: "🌴", t: "La France des trois océans", d: "Les cinq départements d'outre-mer, en encart à gauche de la carte.", lens: null, act: "drom" },
  { e: "☀", t: "La France du soleil", d: "Les heures d'ensoleillement, de la Manche à la Méditerranée.", lens: "soleil" },
  { e: "🌧", t: "Où il pleut vraiment", d: "Le cumul de pluie : le relief se dessine tout seul.", lens: "pluie" },
  { e: "❄", t: "Le pays du gel", d: "Les jours de gelée par an, et la ligne qui sépare la France douce de l'autre.", lens: "gel" },
  { e: "🍇", t: "La France du vin", d: "Les appellations viticoles AOC et IGP, aire par aire : Bordelais, Bourgogne, Rhône, Champagne.", lens: "vignoble" },
  { e: "🧀", t: "Fromages et terroirs", d: "Tout ce qui n'est pas du vin : fromages, viandes, huiles, miels, cidres.", lens: "terroirs" },
  { e: "🏛", t: "Les merveilles", d: "Cathédrales, châteaux, abbayes, mégalithes : 11 168 monuments classés.", lens: null, mon: true },
  { e: "🏙", t: "Le poids de Paris", d: "La densité, et ce qu'elle fait au reste du pays.", lens: "densite" }
];
function buildMissions() {
  var el = $("#missions-body");
  el.innerHTML = "<div class='mgrid'>" + MISSIONS.map(function (m, i) {
    return "<button class='mcard' data-m='" + i + "'><span class='em'>" + m.e + "</span>" +
      "<div class='t'>" + m.t + "</div><div class='d'>" + m.d + "</div></button>";
  }).join("") + "</div>" +
  "<div class='lgroup'>Au hasard</div><div class='mgrid'>" +
  "<button class='mcard' data-act='surprise'><span class='em'>🎲</span><div class='t'>Surprends-moi</div>" +
  "<div class='d'>Un record de France tiré au sort, et la carte s'y rend.</div></button>" +
  "<button class='mcard' data-act='duel'><span class='em'>⚔️</span><div class='t'>Duel de villes</div>" +
  "<div class='d'>Deux villes face à face sur une trentaine d'indicateurs.</div></button>" +
  "<button class='mcard' data-act='explorer'><span class='em'>📊</span><div class='t'>Explorateur</div>" +
  "<div class='d'>Classer les villes ou les départements sur n'importe quelle donnée.</div></button></div>";
  Array.prototype.forEach.call(el.querySelectorAll("[data-m]"), function (b) {
    b.onclick = function () {
      var m = MISSIONS[+b.dataset.m];
      closeModals();
      setLens(m.lens || null);
      if (m.res !== undefined) { state.showRes = m.res; buildLensDock(); }
      if (m.mon) { state.showMon = true; state.showRes = false; buildLensDock(); }
      if (m.act === "drom" && drom && drom.islands.length) {
        var xs = drom.islands;
        var bx0 = Math.min.apply(null, xs.map(function (I) { return I.ox - 30; }));
        var by0 = Math.min.apply(null, xs.map(function (I) { return I.oy - 30; }));
        var bx1 = Math.max.apply(null, xs.map(function (I) { return I.ox + I.w + 30; }));
        var by1 = Math.max.apply(null, xs.map(function (I) { return I.oy + I.h + 30; }));
        cam.x = (bx0 + bx1) / 2; cam.y = (by0 + by1) / 2;
        cam.s = Math.min((VW - 80) / (bx1 - bx0), (VH - 140) / (by1 - by0));
        clampCam();
      }
      else if (m.go) { cam.x = m.go[0]; cam.y = m.go[1]; cam.s = m.go[2]; clampCam(); }
      else fitAll();
      requestDraw(); pushHash();
      toast(m.e + " " + m.t);
    };
  });
  Array.prototype.forEach.call(el.querySelectorAll("[data-act]"), function (b) {
    b.onclick = function () {
      var a = b.dataset.act;
      closeModals();
      if (a === "surprise") surprise();
      else if (a === "duel") openDuel();
      else openExplorer();
    };
  });
}

// ---------------------------------------------------------------- surprends-moi
function surprise() {
  var kind = Math.random() < 0.55 ? "ville" : "dept";
  var ms = METRICS(kind).filter(function (m) { return m.f !== "txt"; });
  var M = ms[Math.floor(Math.random() * ms.length)];
  var items = kind === "ville"
    ? cities.filter(function (c) { return c.population >= 20000; }).map(function (c) {
        return { o: c, nom: c.nom, go: function () { flyTo(c.x, c.y, 3.2); openCity(c); } }; })
    : W.departements.map(function (d, i) { return { o: d, nom: d.nom, go: function () { zoomDept(i); } }; });
  items = items.filter(function (it) { var v = M.g(it.o); return v !== null && v !== undefined && !isNaN(v); });
  if (!items.length) return;
  items.forEach(function (it) { it.v = M.g(it.o); });
  var top = Math.random() < 0.5;
  items.sort(function (a, b) { return top ? b.v - a.v : a.v - b.v; });
  var w = items[0];
  expState.kind = kind; expState.metric = M.k; expState.desc = top; expState.min = kind === "ville" ? 20000 : 0;
  w.go();
  toast((top ? "🏆 " : "🔻 ") + w.nom + " — " + (top ? "record" : "dernier") + " de France : " +
    M.n.replace(/^[^ ]+ /, "") + " " + fmtVal(M.f, w.v));
}

// ---------------------------------------------------------------- modales

// ---------------------------------------------------------------- accueil
var WELCOME = [
  { e: "🗺", t: "Un plateau de jeu",
    d: "La France métropolitaine découpée en 17 399 casiers hexagonaux de 6 km — 93,5 km² chacun — avec son relief, ses rivières et ses frontières. Les cinq départements d’outre-mer sont en encart à gauche.",
    go: "Voir le relief", act: function () { setLens(null); fitAll(); requestDraw(); } },
  { e: "🏙", t: "988 villes, 34 746 communes",
    d: "Chaque bandeau est une ville de plus de 10 000 habitants : cliquez pour ouvrir sa fiche, avec ses rendements, son portrait social et son vote. Toutes les autres communes sont dans la recherche.",
    go: "Ouvrir une fiche", act: function () { var c = cityByCode("69123") || cities[0]; if (c) { flyTo(c.x, c.y, 3.0); openCity(c); } } },
  { e: "🔭", t: "34 lentilles",
    d: "Une lentille recolorie toute la carte selon une donnée : densité, niveau de vie, diplômes, résidences secondaires, solde naturel, température, pluie… Le bouton « Toutes les lentilles » les ouvre.",
    go: "Essayer le niveau de vie", act: function () { setLens("niveau_vie"); fitAll(); requestDraw(); } },
  { e: "🏛", t: "11 168 merveilles",
    d: "Cathédrales, châteaux, abbayes, mégalithes, forteresses : tous les monuments classés de la base Mérimée, posés à leur vraie place. Plus on zoome, plus il s’en affiche.",
    go: "Allumer les merveilles", act: function () { state.showMon = true; state.showRes = false; buildLensDock(); cam.x = 560; cam.y = 420; cam.s = 3.0; clampCam(); requestDraw(); } },
  { e: "🗳", t: "Les élections",
    d: "La présidentielle 2022, commune par commune : le second tour, le vainqueur du premier tour et l’abstention. Les 35 245 communes du ministère de l’Intérieur, rien de lissé.",
    go: "Voir le second tour", act: function () { setLens("t2_2022"); fitAll(); requestDraw(); } },
  { e: "🌳", t: "Ce qui pousse vraiment",
    d: "Chaque casier porte son occupation du sol r\u00e9elle, relev\u00e9e par Corine Land Cover : for\u00eat de feuillus ou de r\u00e9sineux, terres labour\u00e9es, prairies, vignes, garrigue, rocher, marais. Les pictogrammes dessin\u00e9s sur la carte en viennent.",
    go: "Voir la for\u00eat", act: function () { setLens("foret"); fitAll(); requestDraw(); } },
  { e: "🍇", t: "Le vin et les terroirs",
    d: "Les 1 514 appellations viticoles AOC et IGP et les 339 autres — fromages, viandes, huiles, miels — avec leurs aires réelles délimitées par l’INAO. Un casier de Bourgogne en compte jusqu’à 140.",
    go: "Voir les vignobles", act: function () { setLens("vignoble"); fitAll(); requestDraw(); } },
  { e: "⚡", t: "Les ressources",
    d: "Centrales nucléaires, barrages, éoliennes, parcs solaires : 1 716 installations électriques à leur place exacte, avec leur puissance. Comme les ressources d’une carte de jeu.",
    go: "Allumer les ressources", act: function () { state.showRes = true; state.showMon = false; setLens(null); buildLensDock(); fitAll(); requestDraw(); } },
  { e: "🌴", t: "L’outre-mer",
    d: "La Guadeloupe, la Martinique, la Guyane, La Réunion et Mayotte, chacune avec sa propre grille et sa propre échelle, en encart à gauche de la métropole.",
    go: "Aller voir", act: function () { setLens(null); var xs = (drom ? drom.islands : []); if (!xs.length) { fitAll(); return; }
      var bx0 = Math.min.apply(null, xs.map(function (I) { return I.ox - 30; }));
      var by0 = Math.min.apply(null, xs.map(function (I) { return I.oy - 30; }));
      var bx1 = Math.max.apply(null, xs.map(function (I) { return I.ox + I.w + 30; }));
      var by1 = Math.max.apply(null, xs.map(function (I) { return I.oy + I.h + 30; }));
      cam.x = (bx0 + bx1) / 2; cam.y = (by0 + by1) / 2;
      cam.s = Math.min((VW - 80) / (bx1 - bx0), (VH - 140) / (by1 - by0)); clampCam(); } },
  { e: "🎲", t: "Surprends-moi",
    d: "Un record de France tiré au sort — la commune la plus froide, la plus diplômée, la plus vieille — et la carte s’y rend toute seule.",
    go: "Tenter ma chance", act: function () { surprise(); } }
];
function buildWelcome() {
  var el = $("#welcome-grid");
  el.innerHTML = WELCOME.map(function (w, i) {
    return "<button class='wcard' data-w='" + i + "'><span class='em'>" + w.e + "</span>" +
      "<span class='t'>" + w.t + "</span><span class='d'>" + w.d + "</span>" +
      "<span class='go'>" + w.go + " →</span></button>";
  }).join("");
  Array.prototype.forEach.call(el.querySelectorAll("[data-w]"), function (b) {
    b.onclick = function () {
      var w = WELCOME[+b.dataset.w];
      closeModals(); seenWelcome();
      w.act(); pushHash();
      toast(w.e + " " + w.t);
    };
  });
  Array.prototype.forEach.call(document.querySelectorAll("#welcome [data-wc]"), function (b) {
    b.onclick = function () {
      var a = b.dataset.wc;
      closeModals(); seenWelcome();
      if (a === "missions") openMissions();
      else if (a === "tour") startTour();
    };
  });
}
function seenWelcome() { try { localStorage.setItem("franceciv.vu", "1"); } catch (e) {} }
function openWelcome() { closeModals(); buildWelcome(); $("#welcome").hidden = false; }

// ---------------------------------------------------------------- visite guidée
var TOUR = [
  { t: "Le plateau", d: "17 399 casiers de 6 km de rayon. La couleur, c’est l’altitude réelle : le Massif central, les Alpes et les Pyrénées sortent tout seuls.",
    run: function () { state.showMon = false; state.showRes = true; setLens(null); fitAll(); } },
  { t: "Les villes", d: "Chaque bandeau est une commune de plus de 10 000 habitants. Cliquez sur l’une d’elles à tout moment : sa fiche s’ouvre à droite.",
    run: function () { setLens(null); cam.x = 640; cam.y = 330; cam.s = 2.4; clampCam(); } },
  { t: "La densité", d: "La première lentille. Paris, le sillon rhôdanien, le littoral — et la diagonale vide qui les sépare.",
    run: function () { setLens("densite"); fitAll(); } },
  { t: "Le niveau de vie", d: "La médiane communale pondérée par la population du casier. L’ouest de Paris, la frontière suisse, la Savoie en haut ; le nord et la Seine-Saint-Denis en bas.",
    run: function () { setLens("niveau_vie"); fitAll(); } },
  { t: "Le vote", d: "Second tour 2022, Macron contre Le Pen, dans chacune des 35 245 communes. Bleu : Macron en tête. Rouge : Le Pen.",
    run: function () { setLens("t2_2022"); fitAll(); } },
  { t: "Le climat", d: "Normales Météo-France 1991-2020, interpolées depuis 1 684 postes de mesure. Essayez aussi la pluie, le gel et l’ensoleillement.",
    run: function () { setLens("temperature"); fitAll(); } },
  { t: "Les merveilles", d: "Les monuments classés, à leur vraie place. Ici la Loire et ses châteaux. Zoomez : il en apparaît davantage.",
    run: function () { setLens(null); state.showMon = true; state.showRes = false; buildLensDock(); cam.x = 530; cam.y = 420; cam.s = 3.4; clampCam(); } }
];
var tourAt = -1;
function startTour() { tourAt = -1; nextTour(); }
function stopTour() { tourAt = -1; $("#tour").hidden = true; }
function gotoTour(i) {
  if (i < 0 || i >= TOUR.length) { stopTour(); return; }
  tourAt = i;
  var T = TOUR[i];
  T.run(); requestDraw(); pushHash();
  var el = $("#tour");
  el.querySelector(".tb-step").textContent = (i + 1) + " / " + TOUR.length;
  el.querySelector(".tb-t").textContent = T.t;
  el.querySelector(".tb-d").textContent = T.d;
  el.querySelector("[data-tour=next]").textContent = (i === TOUR.length - 1) ? "Terminer" : "Suivant →";
  el.querySelector("[data-tour=prev]").disabled = (i === 0);
  el.hidden = false;
}
function nextTour() { gotoTour(tourAt + 1); }

function closeModals() {
  Array.prototype.forEach.call(document.querySelectorAll(".modal"), function (m) { m.hidden = true; });
}

// ---------------------------------------------------------------- clavier
document.addEventListener("keydown", function (e) {
  if (e.target.tagName === "INPUT") return;
  var k = e.key;
  if (k === "/") { e.preventDefault(); si.focus(); return; }
  if (k === "?") { $("#help").hidden = false; return; }
  if (k === "g" || k === "G") { openWelcome(); return; }
  if (k === "Escape") { closeModals(); closePanel(); stopTour(); $("#layers").hidden = true; sr.hidden = true; return; }
  if (k === "m" || k === "M") { openMissions(); return; }
  if (k === "e" || k === "E") { openExplorer(); return; }
  if (k === "d" || k === "D") { openDuel(); return; }
  if (k === "x" || k === "X") { surprise(); return; }
  if (k === "r" || k === "R") { state.showRes = !state.showRes; buildLensDock(); buildLegend(); requestDraw(); return; }
  if (k === "w" || k === "W") { state.showMon = !state.showMon; buildLensDock(); requestDraw(); return; }
  if (k === "v" || k === "V") { setLens(state.lens === "vignoble" ? null : "vignoble"); requestDraw(); return; }
  if (k === "c" || k === "C") { toggleLayers(); buildLensDock(); return; }
  if (k === "l" || k === "L") { buildLensMenu(); $("#lensmenu").hidden = false; return; }
  var step = 70 / cam.s;
  if (k === "ArrowLeft") cam.x -= step; else if (k === "ArrowRight") cam.x += step;
  else if (k === "ArrowUp") cam.y -= step; else if (k === "ArrowDown") cam.y += step;
  else if (k === "+" || k === "=") cam.s *= 1.25;
  else if (k === "-" || k === "_") cam.s /= 1.25;
  else return;
  e.preventDefault(); clampCam(); requestDraw(); pushHashSoon();
});
$("#btn-help").onclick = function () { $("#help").hidden = false; };
$("#btn-welcome").onclick = function () { openWelcome(); };
Array.prototype.forEach.call(document.querySelectorAll("#tour [data-tour]"), function (b) {
  b.onclick = function () {
    var a = b.dataset.tour;
    if (a === "next") nextTour();
    else if (a === "prev") gotoTour(tourAt - 1);
    else stopTour();
  };
});
function openMissions() { closeModals(); buildMissions(); $("#missions").hidden = false; }
$("#btn-missions").onclick = openMissions;
$("#btn-explorer").onclick = openExplorer;
$("#btn-lensmenu").onclick = function () { buildLensMenu(); $("#lensmenu").hidden = false; };
$("#btn-layers").onclick = toggleLayers;
document.addEventListener("click", function (ev) {
  var el = $("#layers");
  if (el.hidden) return;
  if (el.contains(ev.target) || $("#btn-layers").contains(ev.target)) return;
  el.hidden = true;
}, true);
$("#btn-pedia").onclick = function () { buildPedia(); openPedia(); };
$("#btn-res").onclick = function () { state.showRes = !state.showRes; buildLensDock(); buildLegend(); requestDraw(); };
$("#btn-mon").onclick = function () { state.showMon = !state.showMon; buildLensDock(); requestDraw(); };
Array.prototype.forEach.call(document.querySelectorAll(".modal"), function (m) {
  m.addEventListener("click", function (e) {
    if (e.target === m || e.target.hasAttribute("data-close")) m.hidden = true;
  });
});
window.addEventListener("resize", resize);

// ---------------------------------------------------------------- démarrage
function load(name, optional) {
  return fetch("data/" + name + ".json").then(function (r) {
    if (!r.ok) throw new Error(name + ": " + r.status);
    return r.json();
  }).catch(function (e) { if (optional) return null; throw e; });
}
Promise.all([load("world"), load("cities"), load("nation"),
             load("lenses", true), load("resources", true), load("drom", true),
             load("wonders", true), load("terroirs", true), load("terrain", true)])
.then(function (res) {
  W = res[0]; cities = res[1] || []; nation = res[2];
  lensFile = res[3] || { lenses: [] };
  resFile = res[4];
  drom = res[5];
  wonders = res[6];
  terroirs = res[7];
  terr = res[8];
  if (terr) terrFam = terr.fams;
  if (wonders) (wonders.cats || []).forEach(function (c) { WEMO[c.k] = c.e; });
  R = W.grid.radius; COLS = W.grid.cols; ROWS = W.grid.rows;
  HSP = SQ3 * R; VSP = 1.5 * R; WIDTH = W.width; HEIGHT = W.height;
  NCELL = COLS * ROWS; HEXA = W.hex_area_km2;
  cities.forEach(function (c, k) { cityByCell[c.cell] = c; });
  if (resFile) resFile.items.forEach(function (it) {
    (resByCell[it.cell] = resByCell[it.cell] || []).push(it);
  });
  buildCitySpec();
  buildBaseColors();
  buildAreaLabels();
  computeBox();
  buildSearch();
  buildMinimap();
  buildLensDock();
  renderTopbar();
  resize();
  if (!readHash()) fitAll();
  clampCam();
  requestDraw();
  var l = $("#loading"); l.classList.add("hide"); setTimeout(function () { l.hidden = true; }, 500);
  // première visite : on explique ce qu'il y a à voir
  var vu = false;
  try { vu = !!localStorage.getItem("franceciv.vu"); } catch (e) { vu = true; }
  if (!vu && !location.hash) setTimeout(openWelcome, 420);
})
.catch(function (e) {
  $("#loading").textContent = "Erreur de chargement : " + e.message;
  console.error(e);
});
})();
