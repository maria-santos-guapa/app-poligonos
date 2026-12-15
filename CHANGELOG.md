# Historial de versiones

- **Web (iPhone)** Versión web instalable (PWA) de la misma app: `build.py --web` → `dist-web/` y `web/*.zip`. Funciona sin señal (service worker + IndexedDB), pide instalarla en el celular, pide la clave la primera vez (no va incluida), exige https y pide el permiso de brújula del iPhone. El APK no cambia.
- **1.16.0** Mapa con rotación: modos Norte, Libre (dos dedos) y Rumbo (brújula/GPS). Vecinos y flechas relativos a la pantalla.
- **1.15.0** Colorear y filtrar por grupo siembra y grupo forza (con patrones LIKE).
- **1.14.0** Colorear por: Cosecha / Semilla cosechada / Siembra con selector "Ver" y umbrales (semilla/población, densidad). Sin kg/ha. "Resumen del blocknumber". Vecinos plegables.
- **1.13.0** Vecinos arriba/abajo/derecha/izquierda, edad del ciclo, terminología blocknumber/bloque, Desarrollo por defecto Último PC + Último SC.
- **1.12.0** Clave de la API incluida en el APK y descarga automática en la primera apertura.
- **1.11.0** Solo API (sin CSV ni archivo base). Desarrollo: último estado e histórico.
- **1.10.0** Ícono y logo Guapa Geospatial. Cosecha por defecto en frutas/planta con umbrales 0,90 / 0,65.
- **1.9.0** Ocultar blocknumber sin datos, rango de semilla sembrada, kg/planta.
- **1.8.x** Series por fecha: período, rango de semilla cosechada, actividad, gráficas por mes. Arreglo de pantalla en Android.
- **1.7.0** Estado activo/inactivo, filtro lote-año, orden por año reciente.
- **1.6.x** Panel de filtros plegable, filtro desarrollo, blocknumber sin polígono.
- **1.5.x** Filtros con selección múltiple y patrones LIKE, finca, color por cosecha.
- **1.4.x** Ciclos PC/SC en el resumen, respuesta parcial, puerto 8008.
- **1.0–1.3** Primera APK, sin internet, sincronización con la API.
