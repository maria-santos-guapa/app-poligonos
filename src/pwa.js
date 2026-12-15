/* Reglas puras de la versión web (PWA). Sin DOM: se prueban con node --test (tests/pwa.test.js).
   Copiado y adaptado de app_labores/mobile/src/pwa.js. Solo entra en la versión web, nunca en el APK. */
(function (raiz, fabrica) {
  if (typeof module === 'object' && module.exports) module.exports = fabrica();
  else raiz.PWA = fabrica();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /** 'ios' | 'android' | 'pc'. El iPad con iPadOS dice "Macintosh", se reconoce por la pantalla táctil. */
  function plataforma(ua, toques) {
    ua = String(ua || '');
    if (/iPhone|iPad|iPod/i.test(ua)) return 'ios';
    if (/Macintosh/i.test(ua) && Number(toques || 0) > 1) return 'ios';
    if (/Android/i.test(ua)) return 'android';
    return 'pc';
  }

  /** true si se abrió desde el ícono (app instalada) y no desde una pestaña del navegador. */
  function estaInstalada(nav, matchMedia) {
    if (nav && nav.standalone === true) return true;   // iPhone
    try {
      if (typeof matchMedia !== 'function') return false;
      return ['standalone', 'fullscreen', 'minimal-ui'].some(function (m) {
        var r = matchMedia('(display-mode: ' + m + ')'); return !!(r && r.matches);
      });
    } catch (e) { return false; }
  }

  /** En celular la app solo se usa instalada (así el sistema no borra los datos guardados). En PC se permite la pestaña. */
  function debeInstalar(o) {
    o = o || {};
    return !!o.esPwa && !o.instalada && (o.plat === 'ios' || o.plat === 'android');
  }

  /** '' si la dirección sirve para la versión web; si no, el mensaje de error para el usuario.
      El iPhone y Chrome bloquean http desde una página https: la API web debe ser https.
      http://localhost y 127.0.0.1 se aceptan solo para pruebas en el PC. */
  function errorApi(url) {
    var u;
    try { u = new URL(String(url || '').trim()); } catch (e) { return 'Escribe una dirección completa, ej. https://…/api/poligonos'; }
    if (u.protocol === 'https:') return '';
    if (u.protocol === 'http:' && (u.hostname === 'localhost' || u.hostname === '127.0.0.1')) return '';
    if (u.protocol === 'http:') return 'La versión web solo funciona con https (el iPhone bloquea http). Usa la dirección https del API Gateway.';
    return 'La dirección debe empezar por https://';
  }

  /** Qué decir en Datos según el resultado de navigator.storage.persist(): true, false o null (el navegador no lo dice). */
  function avisoGuardado(persistente) {
    if (persistente === true) return { nivel: 'ok', texto: 'Guardado permanente: sí. El sistema no borra estos datos por su cuenta.' };
    if (persistente === false) return { nivel: 'error', texto: 'Guardado NO permanente: el sistema puede borrar los datos guardados si el teléfono se queda sin espacio o si no abres la app en varias semanas. Abre la app desde el ícono instalado; si sigue en rojo, actualiza el sistema o el navegador.' };
    return { nivel: 'error', texto: 'Este navegador no confirma que el guardado sea permanente: el sistema podría borrar los datos guardados. Abre la app desde el ícono instalado y vuelve a revisar aquí.' };
  }

  /** El iPhone (iOS 13+) exige pedir permiso para la brújula desde un toque del usuario. Android y PC no. */
  function necesitaPermisoBrujula(DOE) {
    return !!(DOE && typeof DOE.requestPermission === 'function');
  }

  function formatoMB(bytes) {
    var n = Number(bytes);
    if (!isFinite(n) || n < 0) return '?';
    var mb = n / 1048576;
    return (mb >= 100 ? Math.round(mb) : Math.round(mb * 10) / 10).toString().replace('.', ',') + ' MB';
  }

  var PASOS = {
    ios: [
      'Abre esta página en Safari (en otros navegadores del iPhone el paso cambia).',
      'Toca el botón Compartir (el cuadro con la flecha hacia arriba).',
      'Baja y toca «Agregar a inicio» y luego «Agregar».',
      'Cierra Safari y abre Polígonos Guapa desde el ícono de la piña.'
    ],
    android: [
      'Abre esta página en Chrome.',
      'Toca el menú ⋮ (arriba a la derecha).',
      'Toca «Instalar app» o «Agregar a la pantalla principal».',
      'Abre Polígonos Guapa desde el ícono de la piña.'
    ]
  };

  return { plataforma: plataforma, estaInstalada: estaInstalada, debeInstalar: debeInstalar, errorApi: errorApi,
           avisoGuardado: avisoGuardado, necesitaPermisoBrujula: necesitaPermisoBrujula, formatoMB: formatoMB, PASOS: PASOS };
});
