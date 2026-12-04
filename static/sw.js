// Service worker de Zultek SmartPass. Solo guarda archivos estaticos y la
// pagina sin conexion; NUNCA guarda pases, pedidos ni la API (siempre en vivo).
var VERSION = 'zultek-smartpass-v1';
var PRECARGA = [
  '/sin-conexion',
  '/static/estilos.css', '/static/smartpass.css',
  '/static/bootstrap/css/bootstrap.min.css',
  '/static/bootstrap/js/bootstrap.bundle.min.js',
  '/static/tienda.js', '/static/pwa.js',
  '/static/img/logo.png', '/static/img/icon-192.png', '/static/img/favicon-32.png'
];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(VERSION).then(function (c) {
    return Promise.all(PRECARGA.map(function (u) { return c.add(u).catch(function () {}); }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (claves) {
    return Promise.all(claves.filter(function (k) { return k !== VERSION; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== location.origin) return;

  // Paginas: siempre de la red; sin internet, la pagina "Sin conexion".
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).catch(function () { return caches.match('/sin-conexion'); }));
    return;
  }
  // Archivos estaticos: rapido desde cache y se actualizan por detras.
  if (url.pathname.indexOf('/static/') === 0) {
    e.respondWith(caches.match(req).then(function (guardado) {
      var red = fetch(req).then(function (r) {
        if (r && r.ok) { var copia = r.clone(); caches.open(VERSION).then(function (c) { c.put(req, copia); }); }
        return r;
      }).catch(function () { return guardado; });
      return guardado || red;
    }));
  }
});
