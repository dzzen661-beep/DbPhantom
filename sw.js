// Service worker : installation de l'application + cache des images de la checklist.
// Les images (checklist/*.webp|png|jpg) sont gardées sur le téléphone après la première lecture.
// Tout le reste passe directement par le réseau, donc les données restent toujours à jour.
const IMG_CACHE = 'dbz-checklist-img-v1';
const IMG_RE = /\/checklist\/.*\.(webp|png|jpe?g)(\?.*)?$/i;

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (event) => event.waitUntil(
  caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('dbz-checklist-img-') && k !== IMG_CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim())
));

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET' || !IMG_RE.test(req.url)) {
    event.respondWith(fetch(req));
    return;
  }
  event.respondWith((async () => {
    const cache = await caches.open(IMG_CACHE);
    const hit = await cache.match(req.url);
    if (hit) return hit;
    const res = await fetch(req);
    // On ne garde que les vraies images (pas les 404), pour réessayer si un fichier est ajouté plus tard.
    if (res.ok && res.status === 200) cache.put(req.url, res.clone()).catch(() => {});
    return res;
  })());
});
