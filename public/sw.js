self.addEventListener('fetch',e=>{if(e.request.url.includes('/api/'))return;e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))});
self.addEventListener('install',e=>e.waitUntil(caches.open('launcher-v1').then(c=>c.addAll(['./','index.html','manifest.webmanifest','icon.svg']))));
