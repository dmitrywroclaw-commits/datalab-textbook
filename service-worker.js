'use strict';

const prefix = 'datalab-textbook:' + self.registration.scope + ':';
const cacheName = prefix + '__BUILD_VERSION__';
const files = __BUILD_FILES__.map((file) => new URL(file, self.registration.scope).href);
const siteFiles = new Set(files);

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(cacheName);
    await cache.addAll(files.map((file) => new Request(file, {cache: 'reload'})));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const old = (await caches.keys()).filter((key) => key.startsWith(prefix) && key !== cacheName);
    await Promise.all(old.map((key) => caches.delete(key)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  url.search = '';
  if (!siteFiles.has(url.href)) return;

  event.respondWith((async () => {
    try {
      const live = await fetch(event.request);
      if (live.ok) return live;
      const cache = await caches.open(cacheName);
      return (await cache.match(url.href)) || live;
    } catch (error) {
      const cache = await caches.open(cacheName);
      const saved = await cache.match(url.href);
      if (saved) return saved;
      throw error;
    }
  })());
});
