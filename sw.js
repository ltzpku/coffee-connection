// Coffee Connection service worker
// 页面和配置：联网优先（拿到最新版），断网时用缓存
// 地图数据、图标、同步组件：缓存优先（离线也能用）
const V = 'cc-v4';
const CORE = ['/', '/index.html', '/config.js', '/map.json?v=2', '/manifest.webmanifest', '/icon.svg', '/icon-192.png', '/icon-512.png', '/apple-touch-icon.png'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const nav = e.request.mode === 'navigate' || u.pathname === '/' || u.pathname.endsWith('.html');
  if (u.pathname === '/version.json') return; // 版本号永远走网络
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
