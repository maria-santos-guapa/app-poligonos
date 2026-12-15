/* Arranque de la versión web (PWA). Se agrega al final de la página SOLO en la build web (build.py --web).
   Se apoya en funciones globales de src/app.html (openDatos, openServer, setApi, getApi, sync, hint, $, S, isOnline)
   sin modificar ese archivo: así el APK queda idéntico. */
(function () {
  'use strict';
  var P = window.PWA, C = window.POLI_WEB || {};
  var plat = P.plataforma(navigator.userAgent, navigator.maxTouchPoints);
  var instalada = P.estaInstalada(navigator, window.matchMedia ? window.matchMedia.bind(window) : null);

  /* 1. Service worker: deja la app lista para abrir sin señal. */
  var habiaControl = !!(navigator.serviceWorker && navigator.serviceWorker.controller);
  if ('serviceWorker' in navigator && window.isSecureContext) {
    navigator.serviceWorker.register('./sw.js', { scope: './' }).catch(function (e) { console.warn('[poli-web] service worker:', e); });
    navigator.serviceWorker.addEventListener('controllerchange', function () {
      if (habiaControl) hint('Se descargó una versión nueva de la app. Ciérrala y ábrela otra vez para usarla.', 9000);
      habiaControl = true;
    });
  }

  /* 2. En celular solo se usa instalada. */
  var aviso = null;
  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); aviso = e; var b = document.getElementById('instBtn'); if (b) b.hidden = false; });
  if (P.debeInstalar({ esPwa: true, instalada: instalada, plat: plat })) { pantallaInstalar(); return; }

  /* 3. Guardado permanente (IndexedDB + navigator.storage.persist). */
  var persistente = null;
  function pedirPersistente() {
    if (!(navigator.storage && navigator.storage.persist)) return Promise.resolve(persistente = null);
    return navigator.storage.persisted()
      .then(function (p) { return p || navigator.storage.persist(); })
      .then(function (p) { persistente = !!p; return persistente; })
      .catch(function () { persistente = null; return null; });
  }
  pedirPersistente();

  /* 4. Datos: dónde se guarda y aviso en rojo si no es permanente. */
  var datosOriginal = openDatos;
  openDatos = function () {
    datosOriginal.apply(this, arguments);
    var srv = document.getElementById('dSrv'); if (!srv) return;
    var rep = srv.parentElement.parentElement.querySelector('.rep'); if (!rep) return;
    var caja = document.createElement('div');
    caja.id = 'webGuardado';
    caja.innerHTML = '<p>Dónde se guarda: <b>en este dispositivo</b>, dentro del almacenamiento de la app (IndexedDB «poli-data» para polígonos y series, «poli-tiles» para el mapa). No necesita internet para abrir.</p><p id="webUso"></p><p id="webPers"></p>';
    rep.appendChild(caja);
    pintarPersistente();
    pedirPersistente().then(pintarPersistente);
    if (navigator.storage && navigator.storage.estimate) navigator.storage.estimate().then(function (e) {
      var u = document.getElementById('webUso'); if (u) u.textContent = 'Espacio usado: ' + P.formatoMB(e.usage) + (e.quota ? ' de ' + P.formatoMB(e.quota) + ' disponibles.' : '.');
    }).catch(function () {});
  };
  function pintarPersistente() {
    var el = document.getElementById('webPers'); if (!el) return;
    var a = P.avisoGuardado(persistente);
    el.className = a.nivel === 'ok' ? 'ok' : 'err';
    el.textContent = (a.nivel === 'ok' ? '' : '⚠ ') + a.texto;
  }
  $('bDatos').onclick = openDatos;   // el botón quedó apuntando a la función original

  /* 5. Servidor: https obligatorio y la clave se pide la primera vez. */
  var servidorOriginal = openServer;
  openServer = function () {
    servidorOriginal.apply(this, arguments);
    var ok = document.getElementById('sOk'); if (!ok) return;
    var fila = ok.parentElement, nota = fila.previousElementSibling;
    if (nota && nota.classList.contains('warn')) nota.textContent = 'La versión web solo funciona con https (el iPhone bloquea http). Dirección por defecto: ' + (C.api || '');
    if (!getApi().key) {
      var p = document.createElement('p'); p.className = 'ok';
      p.textContent = 'Primera vez: escribe la clave de la versión web que te da BI. Se pide una sola vez y queda guardada en este teléfono.';
      fila.parentElement.insertBefore(p, fila.parentElement.firstChild);
    }
    fila.addEventListener('click', function (e) {   // fase de captura: corre antes que los botones de la app
      if (!e.target.closest('#sOk,#sTest')) return;
      var msg = P.errorApi(document.getElementById('sUrl').value);
      if (msg) { e.stopPropagation(); e.preventDefault(); document.getElementById('sErr').textContent = msg; }
    }, true);
  };
  var setApiOriginal = setApi;
  setApi = function (v) {   // al guardar la clave por primera vez, descarga sola (como el APK en su primera apertura)
    setApiOriginal.apply(this, arguments);
    if (S.data && S.data.isDefault && isOnline() && getApi().key) setTimeout(sync, 60);
  };

  /* 6. Brújula en iPhone: el permiso solo se puede pedir desde un toque. */
  var brujulaPedida = false;
  var bOri = document.getElementById('bOri');
  if (bOri && P.necesitaPermisoBrujula(window.DeviceOrientationEvent)) bOri.addEventListener('click', function () {
    if (brujulaPedida) return; brujulaPedida = true;
    window.DeviceOrientationEvent.requestPermission().then(function (r) {
      if (r !== 'granted') hint('Sin permiso de brújula: el mapa girará con el rumbo del GPS cuando te muevas. Para activarla, borra la app y vuelve a instalarla.', 7000);
    }).catch(function () { brujulaPedida = false; });
  }, true);

  /* 7. Primera apertura sin clave: abre Servidor para escribirla. */
  if (!getApi().key) setTimeout(function () { if (!getApi().key) openServer(); }, 400);

  /* Pantalla "Instala la app" (bloquea el uso en la pestaña del navegador del celular). */
  function pantallaInstalar() {
    var pasos = P.PASOS[plat] || P.PASOS.android;
    var d = document.createElement('div');
    d.id = 'instalar';
    d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); d.setAttribute('aria-labelledby', 'instTit');
    d.style.cssText = 'position:fixed;inset:0;z-index:100000;overflow:auto;background:var(--bg);color:var(--ink);padding:max(1.5rem,env(safe-area-inset-top)) 1.25rem 2rem;display:flex;flex-direction:column;align-items:center;text-align:left';
    d.innerHTML = '<div style="max-width:26rem;width:100%">'
      + '<img src="./icono-192.png" alt="" width="88" height="88" style="display:block;margin:0 auto 1rem;border-radius:20px">'
      + '<h1 id="instTit" style="text-align:center;margin-bottom:.6rem">Instala la app</h1>'
      + '<p>Para que el mapa funcione sin señal y no se borren los datos guardados, ' + (C.nombre || 'la app') + ' se usa instalada en el teléfono, no en una pestaña del navegador.</p>'
      + '<ol style="padding-left:1.3rem;line-height:1.55">' + pasos.map(function (t) { return '<li>' + t + '</li>'; }).join('') + '</ol>'
      + '<button class="btn primary" id="instBtn" hidden style="width:100%;justify-content:center;margin:.6rem 0">Instalar ahora</button>'
      + (plat === 'android' ? '<p style="color:var(--muted);font-size:.9rem">Si ya tienes el APK de Polígonos Guapa, sigue usándolo: es la misma app.</p>' : '')
      + '<p style="color:var(--muted);font-size:.9rem">En el computador se puede usar en el navegador sin instalar.</p></div>';
    document.body.appendChild(d);
    if (aviso) document.getElementById('instBtn').hidden = false;
    document.getElementById('instBtn').onclick = function () {
      if (!aviso) return;
      aviso.prompt();
      aviso.userChoice.then(function () { aviso = null; document.getElementById('instBtn').hidden = true; });
    };
    window.addEventListener('appinstalled', function () {
      var t = document.getElementById('instTit'); if (t) t.textContent = 'Listo: ábrela desde el ícono de la piña';
    });
  }
})();
