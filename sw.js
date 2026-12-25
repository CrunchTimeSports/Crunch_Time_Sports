// Lets Crunch Time open without a connection. Online, it always gets the newest version first.
const CACHE = 'crunch-time-app';
const APP = ['./', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/apple-touch-icon.png', 'icons/favicon-32.png'];

self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => Promise.allSettled(APP.map(u => c.add(new Request(u, { cache: 'no-cache' }))))));
});

self.addEventListener('activate', e => {
  e.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  // scores, news and anything from another site go straight through
  if (r.method !== 'GET' || u.origin !== location.origin || !u.href.startsWith(self.registration.scope)) return;
  const page = r.mode === 'navigate';
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    try {
      const res = await fetch(page ? new Request(r.url, { cache: 'no-cache' }) : r);
      if (res.ok) e.waitUntil(cache.put(page ? './' : r, res.clone()).catch(() => {}));
      return res;
    } catch (err) {
      const hit = await cache.match(page ? './' : r);
      if (hit) return hit;
      throw err;
    }
  })());
});
