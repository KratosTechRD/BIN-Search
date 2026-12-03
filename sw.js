// sw.js — Service Worker de "Consulta de BIN".
// Guarda los archivos propios de la página (no tus datos de BINs, que ya se guardan
// aparte en IndexedDB) para que puedas abrir la página aunque no tengas internet,
// una vez que la hayas visitado al menos una vez.

const CACHE = "bin-shell-v1";
const ARCHIVOS_BASE = ["./", "./index.html", "./manifest.json"];

// Al instalarse, descarga y guarda en caché los archivos de la página.
self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(ARCHIVOS_BASE))
      .then(() => self.skipWaiting())
  );
});

// Al activarse, borra cachés de versiones anteriores (si alguna vez subes un sw.js nuevo
// con otro nombre de CACHE, esto limpia la versión vieja automáticamente).
self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((claves) => Promise.all(claves.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Estrategia: intenta primero la red (para tener siempre la versión más reciente) y,
// si no hay conexión, responde con lo que haya en caché. Lo que se descarga con éxito
// se va guardando en caché para la próxima vez que falte internet.
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  e.respondWith(
    fetch(e.request)
      .then((respuesta) => {
        if (respuesta && respuesta.ok && e.request.url.startsWith(self.location.origin)) {
          const copia = respuesta.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copia)).catch(() => {});
        }
        return respuesta;
      })
      .catch(() => caches.match(e.request))
  );
});
