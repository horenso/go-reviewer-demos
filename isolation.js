// Static hosts such as GitHub Pages cannot configure COOP/COEP. Only wrap
// navigations and worker scripts within this project; never cache responses.
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", event => {
  const request = event.request;
  if (!request.url.startsWith(self.registration.scope) ||
      !(request.mode === "navigate" || request.destination === "worker")) return;
  event.respondWith((async () => {
    const response = await fetch(request);
    if (!response.ok) return response;
    const headers = new Headers(response.headers);
    headers.set("Cross-Origin-Opener-Policy","same-origin");
    // OGS uploads lack CORP headers. Load cross-origin images without cookies.
    const supportsCredentialless = /Chrome\//.test(navigator.userAgent);
    headers.set("Cross-Origin-Embedder-Policy", supportsCredentialless ? "credentialless" : "require-corp");
    return new Response(response.body,{status:response.status,headers});
  })());
});
