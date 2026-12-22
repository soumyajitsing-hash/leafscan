// Service worker: makes LeafScan work offline.
// On install it caches every file listed in precache.json (app, model,
// ONNX runtime, treatment text). API calls (/predict) always go to the network.
const CACHE = 'leafscan'

self.addEventListener('install', (e) => {
  e.waitUntil((async () => {
    const res = await fetch('/precache.json', { cache: 'no-store' })
    const { version, files } = await res.json()
    const cache = await caches.open(`${CACHE}-${version}`)
    await cache.addAll(['/', ...files])
  })())
  self.skipWaiting()
})

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    const keys = await caches.keys()
    const ours = keys.filter((k) => k.startsWith(CACHE)).sort()
    // keep only the newest app version
    await Promise.all(ours.slice(0, -1).map((k) => caches.delete(k)))
    await self.clients.claim()
  })())
})

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url)
  if (e.request.method !== 'GET' || url.origin !== location.origin) return
  if (['/predict', '/chat', '/health', '/treatments', '/docs', '/openapi.json'].some((p) => url.pathname.startsWith(p))) return
  // cache first (fast, works offline); fall back to network
  e.respondWith((async () => {
    const hit = await caches.match(e.request, { ignoreSearch: true, ignoreVary: true })
    if (hit) return hit
    try {
      return await fetch(e.request)
    } catch {
      return (await caches.match('/')) || Response.error()
    }
  })())
})
