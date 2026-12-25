// Network first, so a new version shows up on the next open; the cache keeps the app usable offline.
const CACHE = 'cellar-v101';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icon-192-v3.png', './icon-512-v3.png', './PretendardVariable.woff2', './Marcellus.woff2', './Marcellus-ext.woff2'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE && k !== 'cellar-share').map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  // Screenshots shared from another app (manifest share_target): keep them briefly, then open the app on the incoming tab.
  if (e.request.method === 'POST' && u.origin === location.origin && u.pathname.endsWith('/share')) {
    e.respondWith((async () => {
      let n = 0;
      try {
        const fd = await e.request.formData();
        const files = fd.getAll('shots').filter(f => f && f.size && String(f.type).startsWith('image/')).slice(0, 10);
        await caches.delete('cellar-share');
        const c = await caches.open('cellar-share');
        for (const f of files) await c.put('./__shared/' + (n++), new Response(f, { headers: { 'content-type': f.type || 'image/jpeg', 'x-name': encodeURIComponent(f.name || 'shared.jpg') } }));
      } catch (_) {}
      return Response.redirect('./index.html?shared=' + n + '#incoming', 303);
    })());
    return;
  }
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  e.respondWith(
    fetch(e.request).then(r => { if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); } return r; })
      .catch(() => caches.match(e.request).then(r => r || caches.match('./index.html')))
  );
});
