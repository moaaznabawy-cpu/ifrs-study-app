const PREFIX='ifrs-',CACHE=PREFIX+'v42';
const FILES=['./','index.html','manifest.json','icon.png','icon-192.png','icon-512.png','icon-maskable-512.png','apple-touch-icon.png',
 'cards/card39.png','cards/card40.png','cards/card41.png','cards/card42.png','cards/card43.png'];
self.addEventListener('install',function(e){
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(function(c){
    return Promise.all(FILES.map(function(f){return c.add(f).catch(function(){return null})}));
  }));
});
self.addEventListener('activate',function(e){
  e.waitUntil(caches.keys().then(function(ks){
    return Promise.all(ks.filter(function(k){return k.indexOf(PREFIX)===0&&k!==CACHE}).map(function(k){return caches.delete(k)}));
  }).then(function(){return self.clients.claim()}));
});
self.addEventListener('message',function(e){if(e.data&&e.data.type==='SKIP_WAITING')self.skipWaiting()});
self.addEventListener('fetch',function(e){
  var r=e.request;
  if(r.method!=='GET')return;
  var same=new URL(r.url).origin===location.origin;
  if(r.mode==='navigate'){
    e.respondWith(fetch(r).then(function(res){
      var cp=res.clone();caches.open(CACHE).then(function(c){c.put('index.html',cp)});return res;
    }).catch(function(){return caches.match('index.html')}));
    return;
  }
  if(!same)return;
  e.respondWith(caches.match(r).then(function(hit){
    if(hit)return hit;
    return fetch(r).then(function(res){
      var cp=res.clone();caches.open(CACHE).then(function(c){c.put(r,cp)});return res;
    }).catch(function(){return caches.match('index.html')});
  }));
});
