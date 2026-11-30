// Réseau d'abord : la tablette prend toujours la dernière version quand elle a internet,
// et utilise la copie enregistrée quand elle est hors ligne.
const CACHE='objectif-stage-v11';
const FILES=['./','./structures.json','./manifest.webmanifest','./icon-192.png','./icon-512.png'];
// Netlify redirige /index.html vers / : une réponse « redirigée » ne doit jamais être resservie telle quelle.
function propre(r){ return (r && r.redirected) ? r.blob().then(b=>new Response(b,{status:200,headers:r.headers})) : r; }
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>Promise.all(FILES.map(f=>fetch(f,{cache:'no-store'}).then(propre).then(r=>c.put(f,r))))));self.skipWaiting();});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==CACHE).map(x=>caches.delete(x)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET') return;
  const url=new URL(e.request.url);
  if(url.origin!==location.origin) return;
  const page=e.request.mode==='navigate'||url.pathname.endsWith('/')||url.pathname.endsWith('/index.html');
  const known=page||FILES.some(f=>f!=='./'&&url.pathname.endsWith(f.slice(1)));
  if(!known) return;
  const key=page?'./':url.origin+url.pathname; // une seule copie par fichier, sans le ?t=
  e.respondWith(
    fetch(url.href,{cache:'no-store'}).then(propre).then(r=>{
      if(r&&r.ok){const copy=r.clone();caches.open(CACHE).then(c=>c.put(key,copy));}
      return r;
    }).catch(()=>caches.match(key))
  );
});
