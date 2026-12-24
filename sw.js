// Coffee Connection service worker
// 页面和配置：联网优先（拿到最新版），断网时用缓存
// 图标、同步组件：缓存优先（离线也能用）
// 地图数据（map.json）：由页面自己下载和缓存（cc-map），这里不经手，换版本时也不会中断或清掉
const V = 'cc-v7';
const MAPC = 'cc-map';
const CORE = ['/', '/index.html', '/config.js', '/manifest.webmanifest', '/icon.svg', '/icon-192.png', '/icon-512.png', '/apple-touch-icon.png'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const m = await caches.open(MAPC);
    for (const k of await caches.keys()) {
      if (k === V || k === MAPC) continue;
      // 旧版本把地图存在自己的缓存里：先搬过来再删，省得重新下载
      try {
        const c = await caches.open(k);
        for (const r of await c.keys()) if (new URL(r.url).pathname === '/map.json' && !(await m.match(r))) await m.put(r, await c.match(r));
      } catch (err) {}
      await caches.delete(k);
    }
    await self.clients.claim();
  })());
});
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const nav = e.request.mode === 'navigate' || u.pathname === '/' || u.pathname.endsWith('.html');
  if (u.pathname === '/version.json' || u.pathname === '/map.json') return; // 版本号永远走网络；地图由页面自己管
  if (nav || u.pathname === '/config.js') {
    const key = nav ? '/index.html' : '/config.js';
    e.respondWith(fetch(e.request).then(r => { if (r.ok) { const c = r.clone(); caches.open(V).then(x => x.put(key, c)); } return r; })
      .catch(() => caches.match(key)));
    return;
  }
  e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request).then(r => {
    if (r.ok) { const c = r.clone(); caches.open(V).then(x => x.put(e.request, c)); }
    return r;
  })));
});
