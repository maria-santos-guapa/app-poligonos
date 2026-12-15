/* Service worker de Polígonos Guapa (versión web). build.py --web lo genera desde esta plantilla:
   pone el nombre del caché (poligonos-<versión>-<huella de los archivos>) y la lista de TODOS los archivos de la app.
   Regla de oro: NUNCA guarda la API (/api/) en caché; los datos sin señal los guarda la app en IndexedDB. */
const CACHE = '__CACHE__';
const ARCHIVOS = __ARCHIVOS__;

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(ARCHIVOS.map((u) => new Request(u, { cache: 'reload' }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k.startsWith('poligonos-') && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.origin !== self.location.origin) return;           // mapas base y otros sitios: los maneja la app
  if (u.pathname.includes('/api/')) return;                 // la API va siempre a la red
  const alcance = new URL(self.registration.scope).pathname;
  if (!u.pathname.startsWith(alcance)) return;              // fuera de /app/poligonos/
  if (r.mode === 'navigate') {
    e.respondWith(caches.match('./index.html', { ignoreSearch: true }).then((c) => c || fetch(r)));
    return;
  }
  e.respondWith(caches.match(r, { ignoreSearch: true }).then((c) => c || fetch(r)));
});
