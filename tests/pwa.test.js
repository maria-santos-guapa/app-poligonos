// Pruebas de la versión web (PWA). Correr:  node --test tests/   (o Ctrl+Shift+B → Pruebas)
// No dependen de la hora ni de la zona horaria ni de internet.
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vm = require('node:vm');
const { spawnSync } = require('node:child_process');
const P = require('../src/pwa.js');

const RAIZ = path.resolve(__dirname, '..');
const PY = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const UA = {
  iphone: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1',
  ipadMac: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15',
  android: 'Mozilla/5.0 (Linux; Android 14; SM-A146M) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36',
  windows: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
};

/* ---------- Reglas puras ---------- */

test('plataforma: iPhone, iPad (dice Macintosh), Android y PC', () => {
  assert.equal(P.plataforma(UA.iphone, 5), 'ios');
  assert.equal(P.plataforma(UA.ipadMac, 5), 'ios');
  assert.equal(P.plataforma(UA.ipadMac, 0), 'pc');      // un Mac de verdad no tiene pantalla táctil
  assert.equal(P.plataforma(UA.android, 5), 'android');
  assert.equal(P.plataforma(UA.windows, 0), 'pc');
  assert.equal(P.plataforma('', undefined), 'pc');
});

test('estaInstalada: navigator.standalone del iPhone o display-mode standalone', () => {
  const mm = (modo) => (q) => ({ matches: q === `(display-mode: ${modo})` });
  assert.equal(P.estaInstalada({ standalone: true }, null), true);
  assert.equal(P.estaInstalada({}, mm('standalone')), true);
  assert.equal(P.estaInstalada({}, mm('browser')), false);
  assert.equal(P.estaInstalada({ standalone: false }, null), false);
  assert.equal(P.estaInstalada({}, () => { throw new Error('x'); }), false);
});

test('debeInstalar: bloquea la pestaña del celular, nunca el PC ni la app instalada', () => {
  for (const plat of ['ios', 'android']) {
    assert.equal(P.debeInstalar({ esPwa: true, instalada: false, plat }), true, plat);
    assert.equal(P.debeInstalar({ esPwa: true, instalada: true, plat }), false, plat);
    assert.equal(P.debeInstalar({ esPwa: false, instalada: false, plat }), false, plat);
  }
  assert.equal(P.debeInstalar({ esPwa: true, instalada: false, plat: 'pc' }), false);
  assert.equal(P.debeInstalar(undefined), false);
});

test('errorApi: https sí; http solo localhost; lo demás con mensaje claro', () => {
  assert.equal(P.errorApi('https://8faw013h91.execute-api.us-east-2.amazonaws.com/api/poligonos'), '');
  assert.equal(P.errorApi('http://localhost:8767/api/poligonos'), '');
  assert.equal(P.errorApi('http://127.0.0.1:8767/api/poligonos'), '');
  assert.match(P.errorApi('http://internoguapa.ddns.net:8008/poligonos/api'), /https/);
  assert.match(P.errorApi('ftp://x/y'), /https/);
  assert.match(P.errorApi('internoguapa'), /dirección completa/);
  assert.match(P.errorApi(''), /dirección completa/);
});

test('avisoGuardado: verde solo si el guardado es permanente; rojo si no o si no se sabe', () => {
  assert.equal(P.avisoGuardado(true).nivel, 'ok');
  assert.equal(P.avisoGuardado(false).nivel, 'error');
  assert.equal(P.avisoGuardado(null).nivel, 'error');
  assert.equal(P.avisoGuardado(undefined).nivel, 'error');
  for (const v of [true, false, null]) assert.doesNotMatch(P.avisoGuardado(v).texto, /Android/);
});

test('necesitaPermisoBrujula: solo cuando existe requestPermission (iPhone)', () => {
  assert.equal(P.necesitaPermisoBrujula({ requestPermission: () => Promise.resolve('granted') }), true);
  assert.equal(P.necesitaPermisoBrujula(function () {}), false);
  assert.equal(P.necesitaPermisoBrujula(undefined), false);
});

test('formatoMB y textos de instalación', () => {
  assert.equal(P.formatoMB(0), '0 MB');
  assert.equal(P.formatoMB(5 * 1048576 + 300000), '5,3 MB');
  assert.equal(P.formatoMB(250 * 1048576), '250 MB');
  assert.equal(P.formatoMB(NaN), '?');
  assert.ok(P.PASOS.ios.some((t) => /Agregar a inicio/.test(t)));
  assert.ok(P.PASOS.ios.every((t) => !/Android/.test(t)));
  assert.ok(P.PASOS.android.some((t) => /Instalar app/.test(t)));
});

/* ---------- Build web real (tools/build.py) ---------- */

function armarWeb(api) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'poli-web-'));
  const codigo = 'import sys; sys.path.insert(0, sys.argv[1]); import build; r = build.armar_web(sys.argv[2], api_base=sys.argv[3] or None); print(r["cache"])';
  const r = spawnSync(PY, ['-c', codigo, path.join(RAIZ, 'tools'), dir, api || ''], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } });
  return { dir, ...r };
}
const API = 'https://8faw013h91.execute-api.us-east-2.amazonaws.com/api/poligonos';
const web = armarWeb(API);
test('build web: termina bien', () => assert.equal(web.status, 0, web.stderr));

test('build web: index sin clave, API https, etiquetas de iPhone y scripts PWA', () => {
  const html = fs.readFileSync(path.join(web.dir, 'index.html'), 'utf8');
  assert.ok(html.includes("const API_KEY_INCLUIDA='__API_KEY_APK__'"), 'la web NO debe llevar la clave');
  assert.ok(html.includes(`const API_DEFAULT='${API}';`));
  assert.ok(!html.includes('internoguapa.ddns.net:8008/poligonos/api\''), 'no debe quedar la API http');
  for (const t of ['rel="manifest"', 'rel="apple-touch-icon"', 'apple-mobile-web-app-capable', 'apple-mobile-web-app-title', 'theme-color', 'window.POLI_WEB=', 'navigator.serviceWorker.register', 'raiz.PWA = fabrica()'])
    assert.ok(html.includes(t), t);
  assert.equal((html.match(/<\/body>/g) || []).length, 1);
});

test('build web: manifiesto standalone con íconos que existen', () => {
  const m = JSON.parse(fs.readFileSync(path.join(web.dir, 'manifest.webmanifest'), 'utf8'));
  assert.equal(m.display, 'standalone');
  assert.equal(m.start_url, './index.html');
  assert.equal(m.scope, './');
  assert.equal(m.name, 'Polígonos Guapa');
  assert.ok(m.icons.some((i) => i.purpose === 'maskable'));
  for (const i of m.icons) assert.ok(fs.existsSync(path.join(web.dir, i.src)), i.src);
});

test('build web: rechaza una API http (con mensaje claro)', () => {
  const r = armarWeb('http://internoguapa.ddns.net:8008/poligonos/api');
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /https/);
});

test('APK: el HTML del APK no lleva nada de la PWA', () => {
  const codigo = 'import sys; sys.path.insert(0, sys.argv[1]); import build; h = build.armar_html(); print(int("POLI_WEB" in h), int("serviceWorker" in h), int("manifest.webmanifest" in h), int(build.MARCADOR_CLAVE in h))';
  const r = spawnSync(PY, ['-c', codigo, path.join(RAIZ, 'tools')], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } });
  assert.equal(r.status, 0, r.stderr);
  assert.equal(r.stdout.trim(), '0 0 0 1');
});

/* ---------- Service worker simulado (el sw.js generado de verdad) ---------- */

const BASE = 'https://8faw013h91.execute-api.us-east-2.amazonaws.com/app/poligonos/';

function cargarSW(red) {
  const oyentes = {};
  const almacen = new Map();   // nombre de caché -> Map(url -> {cuerpo})
  const url = (r) => new URL(typeof r === 'string' ? r : r.url, BASE + 'sw.js').href;
  const sinQuery = (u) => u.split('?')[0];
  const buscar = (m, r, opt) => {
    const u = url(r);
    for (const [k, v] of m) if (k === u || (opt && opt.ignoreSearch && sinQuery(k) === sinQuery(u))) return v;
    return undefined;
  };
  const fetchSim = async (r) => {
    const u = new URL(url(r));
    red.pedidas.push(u.href);
    if (!red.enLinea) throw new TypeError('Failed to fetch (sin señal)');
    if (!u.href.startsWith(BASE)) return { ok: true, status: 200, cuerpo: 'red:' + u.href };
    const nombre = u.pathname.slice(new URL(BASE).pathname.length) || 'index.html';
    const f = path.join(web.dir, nombre);
    if (!fs.existsSync(f)) return { ok: false, status: 404, cuerpo: '' };
    return { ok: true, status: 200, cuerpo: fs.readFileSync(f, 'utf8') };
  };
  const caches = {
    async open(n) {
      if (!almacen.has(n)) almacen.set(n, new Map());
      const m = almacen.get(n);
      return {
        async addAll(reqs) {
          for (const r of reqs) { const res = await fetchSim(r); if (!res.ok) throw new TypeError('addAll: ' + url(r)); m.set(url(r), res); }
        },
      };
    },
    async keys() { return [...almacen.keys()]; },
    async delete(n) { return almacen.delete(n); },
    async match(r, opt) { for (const m of almacen.values()) { const v = buscar(m, r, opt); if (v) return v; } return undefined; },
  };
  class RequestSim { constructor(u, o) { this.url = url(u); this.cache = o && o.cache; this.method = 'GET'; } }
  const self = {
    location: new URL(BASE + 'sw.js'),
    registration: { scope: BASE },
    addEventListener: (t, f) => { oyentes[t] = f; },
    skipWaiting: async () => {},
    clients: { claim: async () => {} },
  };
  const ctx = vm.createContext({ self, caches, fetch: fetchSim, Request: RequestSim, URL, Promise, console });
  vm.runInContext(fs.readFileSync(path.join(web.dir, 'sw.js'), 'utf8'), ctx, { filename: 'sw.js' });
  const ciclo = async (tipo) => { const espera = []; oyentes[tipo]({ waitUntil: (p) => espera.push(p) }); await Promise.all(espera); };
  const pedir = async (u, extra) => {
    const ev = { request: { url: new URL(u, BASE).href, method: 'GET', mode: 'no-cors', ...extra }, respuesta: null, respondWith(p) { this.respuesta = p; } };
    oyentes.fetch(ev);
    return ev.respuesta ? await ev.respuesta : null;   // null = el SW no la toca (va directo a la red)
  };
  return { almacen, ciclo, pedir, nombreCache: () => vm.runInContext('CACHE', ctx), archivos: () => vm.runInContext('ARCHIVOS', ctx) };
}

test('SW: el nombre del caché lleva versión y huella', () => {
  const sw = cargarSW({ enLinea: true, pedidas: [] });
  const v = JSON.parse(fs.readFileSync(path.join(RAIZ, 'version.json'), 'utf8')).versionName;
  assert.match(sw.nombreCache(), new RegExp(`^poligonos-${v.replace(/\./g, '\\.')}-[0-9a-f]{10}$`));
  assert.equal(sw.nombreCache(), web.stdout.trim());
});

test('SW: al instalar guarda TODOS los archivos de la app', async () => {
  const sw = cargarSW({ enLinea: true, pedidas: [] });
  await sw.ciclo('install');
  const guardados = [...sw.almacen.get(sw.nombreCache()).keys()];
  const enDisco = fs.readdirSync(web.dir).filter((f) => f !== 'sw.js');
  for (const f of enDisco) assert.ok(guardados.includes(BASE + f), 'falta en caché: ' + f);
  assert.ok(!guardados.includes(BASE), 'no debe pedir ./ (en el API Gateway la barra final no tiene ruta)');
  assert.ok(guardados.every((u) => !u.includes('/api/')));
});

test('SW: sin señal abre la app (index.html) y los íconos sin ir a la red', async () => {
  const red = { enLinea: true, pedidas: [] };
  const sw = cargarSW(red);
  await sw.ciclo('install'); await sw.ciclo('activate');
  red.enLinea = false; red.pedidas.length = 0;
  const index = fs.readFileSync(path.join(web.dir, 'index.html'), 'utf8');
  for (const u of [BASE, BASE + 'index.html', BASE + 'index.html?origen=icono', BASE + 'cualquier/ruta'])
    assert.equal((await sw.pedir(u, { mode: 'navigate' })).cuerpo, index, u);
  assert.ok((await sw.pedir(BASE + 'icono-192.png')).ok);
  assert.ok((await sw.pedir(BASE + 'manifest.webmanifest')).ok);
  assert.deepEqual(red.pedidas, []);
});

test('SW: NUNCA intercepta la API, otros sitios ni rutas fuera de la app', async () => {
  const sw = cargarSW({ enLinea: true, pedidas: [] });
  await sw.ciclo('install'); await sw.ciclo('activate');
  const gw = 'https://8faw013h91.execute-api.us-east-2.amazonaws.com';
  assert.equal(await sw.pedir(gw + '/api/poligonos/poligonos'), null);
  assert.equal(await sw.pedir(gw + '/api/poligonos/series?desde=2021-01-01'), null);
  assert.equal(await sw.pedir(gw + '/api/poligonos/salud', { method: 'POST' }), null);
  assert.equal(await sw.pedir(BASE + 'api/loquesea'), null);                       // /api/ en cualquier parte
  assert.equal(await sw.pedir('https://tile.openstreetmap.org/15/1/2.png'), null);  // mapas base: otro origen
  assert.equal(await sw.pedir(gw + '/app/otra-app/index.html'), null);              // fuera del alcance
  assert.equal(await sw.pedir(BASE + 'index.html', { method: 'POST' }), null);
  for (const m of sw.almacen.values()) for (const u of m.keys()) assert.ok(!u.includes('/api/'));
});

test('SW: al activar borra cachés viejos de la app y deja los demás', async () => {
  const sw = cargarSW({ enLinea: true, pedidas: [] });
  sw.almacen.set('poligonos-1.0.0-aaaaaaaaaa', new Map());
  sw.almacen.set('otra-app-1', new Map());
  await sw.ciclo('install'); await sw.ciclo('activate');
  assert.deepEqual([...sw.almacen.keys()].sort(), ['otra-app-1', sw.nombreCache()].sort());
});
