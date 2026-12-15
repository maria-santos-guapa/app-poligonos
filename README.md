# Polígonos Guapa · Geospatial Piña Analytics

App Android (y versión web) con el mapa de blocknumber de Agrícola Guapa: GPS, filtros, colores por
cosecha, semilla y siembra, ciclos PC/SC, series por fecha y funcionamiento sin internet.
Los datos vienen de la API `api_movil` del repo **AplicativoCosechasemilla** (ver `docs/contrato_api.md`).

## Estructura

| Carpeta / archivo | Qué es |
|---|---|
| `src/app.html` | **La app completa** (HTML + CSS + JavaScript). Aquí se hacen casi todos los cambios. |
| `src/datos_iniciales.json` | Polígonos que trae la app de fábrica (se reemplazan al tocar Actualizar). |
| `vendor/` | Leaflet 1.9.4 y leaflet-rotate 0.2.8 (se incrustan en el HTML al compilar). |
| `android/` | Envoltorio Android: manifiesto, permisos, ícono y código nativo (smali). Casi nunca se toca. |
| `tools/build.py` | Arma el HTML, mete la clave, compila y firma el APK, y lo verifica. |
| `tools/servidor_prueba.py` | API falsa con el mismo contrato, para probar sin tocar producción. |
| `tools/apk.cmd` | Lanzador de Windows que usa Ctrl+Shift+B. |
| `version.json` | Versión actual (`versionName` y `versionCode`). |
| `marca/` | Logo original e ícono 512×512. |
| `apk/` | Aquí quedan los APK compilados (no se suben a git). |
| `dist/web/` | Versión web del HTML, **sin clave** (no se sube a git). |
| `src/pwa.js`, `src/pwa_arranque.js` | Solo versión web (iPhone): reglas puras y arranque de la PWA. No entran al APK. |
| `pwa/` | Íconos, `config.json` (nombre, color, API https) y plantilla del service worker de la versión web. |
| `tests/` | Pruebas (`node --test`): reglas de la PWA, build web y service worker simulado. |
| `dist-web/`, `web/` | Versión web armada y su zip para publicar (no se suben a git). |
| `docs/PEDIDO_WEB_poligonos_iphone.md` | Pedido para publicar la versión web (API Gateway + Flask). |

## Requisitos (una sola vez)

1. **Java 11 o superior** (solo para el APK; para *ver la app* no hace falta): `winget install EclipseAdoptium.Temurin.21.JDK` y reabre VSCode. Si tienes Android Studio, ya sirve.
2. **Python 3.8+** (cualquiera: el script solo usa la librería estándar; no hace falta activar conda).
3. **La clave de la API**: la primera vez la terminal te la pide y la guarda en `clave_api.txt`
   (o crea ese archivo tú con la clave en una línea). Ese archivo nunca se sube a GitHub.

La primera compilación descarga `apktool` y `uber-apk-signer` en `tools/bin/` y verifica su huella SHA-256.

## Ctrl+Shift+B

Abre la carpeta en VSCode, oprime **Ctrl+Shift+B** y elige:

| Opción | Qué hace |
|---|---|
| ▶ Ver la app con datos **REALES** | Arma la app y la abre en tu navegador (`http://localhost:8766`) conectada a la API de la VM. |
| ▶ Ver la app con datos de **PRUEBA** | Igual, pero con la API falsa de `tools/servidor_prueba.py` (`http://localhost:8765`). No toca producción ni necesita clave. |
| 📦 APK nuevo (parche) | Lo normal para repartir una mejora: 1.16.0 → 1.16.1. |
| 📦 APK nuevo (menor) | Para cambios grandes: 1.16.x → 1.17.0. |
| 📲 APK e instalar por USB | Compila (subiendo parche) y lo instala con `adb` en el celular conectado. |
| 🧪 APK misma versión | Pruebas personales (Android no la instala encima de la misma versión). |
| 🍏 Web (iPhone) | Versión instalable (PWA) en `dist-web/` y `web/PoligonosGuapa-web-vX.Y.Z.zip`. Sin clave. |
| 🍏 Ver la versión web (prueba) | La PWA en `http://localhost:8767/app/poligonos/` con la API falsa (clave `prueba`). |
| ✅ Pruebas | `node --test` (necesita Node.js: `winget install OpenJS.NodeJS.LTS`). |
| 🌐 Solo el HTML web | `dist/web/mapa_poligonos.html`, sin clave. |

- Para **ver la app**: se abre sola en el navegador. Usa **F12 → ícono de celular** para verla como en
  Android. Para terminar, **Ctrl+C** en la terminal de VSCode.
- El **APK** queda en `apk/poligonos-guapa-vX.Y.Z.apk` y se abre el Explorador señalándolo.
- La primera vez que algo necesite la clave, la terminal la pide (no se ve al escribir) y la guarda en
  `clave_api.txt`.

En Windows la tarea usa `tools/apk.cmd`, que busca Python solo (no necesita conda ni activar entornos).
`tools/build.py` busca Java solo: `JAVA_HOME`, el PATH, el Java de Android Studio o un JDK instalado.

En terminal: `python tools/build.py --ver real`, `python tools/build.py --subir parche`. Ayuda: `python tools/build.py -h`.

**En Windows con tildes en la ruta** (`C:\Users\MichaelGómez\...`) no hay que hacer nada: el script
compila en `C:\apk-build\` porque las herramientas de Android fallan con tildes.

**Sin Java en el PC:** GitHub → Actions → *APK* → Run workflow (necesita el secret `MOVIL_API_KEY`:
`gh secret set MOVIL_API_KEY` desde tu terminal). El APK queda como artefacto descargable.

## Versión web para iPhone (PWA)

Es **la misma app** (`src/app.html`); `build.py --web` le agrega solo lo de la PWA y el APK no cambia
(las pruebas lo verifican). Se instala desde Safari con *Compartir → Agregar a inicio*, sin cuenta de Apple.

- **Sin señal:** el service worker (`sw.js`) guarda todos los archivos de la app; los datos siguen en
  IndexedDB como en Android. La API (`/api/`) **nunca** se guarda en caché.
- **En el celular solo instalada:** en una pestaña de Safari/Chrome sale *Instala la app*. En el PC sí abre en el navegador.
- **Sin clave incluida:** cada usuario escribe una vez la *clave web* en Datos → Servidor. Esa clave es
  distinta a la del APK y está en `MOVIL_API_KEYS` de la VM: si se filtra, se quita solo esa.
- **https obligatorio:** la API web pasa por el API Gateway
  (`https://8faw013h91.execute-api.us-east-2.amazonaws.com/api/poligonos`). Se cambia en `pwa/config.json`
  o con la variable `API_BASE_WEB`.
- **Brújula en iPhone:** la primera vez que tocas el botón de orientación, iOS pide permiso.
- Datos → muestra dónde se guarda, el espacio usado y un aviso **en rojo** si el guardado no es permanente.
- Publicar: ver `docs/PEDIDO_WEB_poligonos_iphone.md`.

## Probar cambios sin tocar producción

1. Terminal: `python tools/servidor_prueba.py` (o la tarea *Servidor de prueba*).
2. Compila *Solo el HTML web* y abre `dist/web/mapa_poligonos.html` en Chrome.
3. Datos → Servidor → `http://localhost:8765/poligonos/api`, clave `prueba` → Actualizar.
4. Con `--parcial` simula flask_db caído.

Usa el modo celular de Chrome (F12 → ícono de teléfono) para ver el diseño como en Android.

## Dónde cambiar las cosas más comunes (en `src/app.html`)

| Qué | Busca |
|---|---|
| Dirección de la API | `const API_DEFAULT` |
| Fincas por rango de lote | `const FINCAS` |
| Umbrales de color (frutas/planta, semilla/población, densidad) | `const UMBRALES` |
| Opciones de "Colorear por" → "Ver" | `const SUBS` |
| Año desde el que un blocknumber es histórico | `const ANIO_VIGENTE_MIN` |
| Colores de rangos y descartes | `const RANGO_COL`, `const DESC_COL` |
| Campos del resumen del blocknumber | `const SECCIONES` |
| Dominios a los que se permite `http` | `android/res/xml/network_security_config.xml` |

## Firma y actualizaciones (importante)

Todas las versiones se han firmado con la llave de depuración incluida en `uber-apk-signer`; por eso
cada APK nuevo se instala **encima** del anterior. Si algún día se cambia a una llave propia
(variables `APK_KS`, `APK_KS_ALIAS`, `APK_KS_PASS`), **cada celular tendrá que desinstalar una vez**.
Guarda esa llave con cuidado: perderla obliga a desinstalar otra vez.

## Seguridad

- La clave va **dentro del APK**: compártelo solo con el equipo. Quien tenga el archivo puede extraerla.
- Para cambiar la clave sin cortar a nadie: agrega la nueva a `MOVIL_API_KEYS` en la VM (separada por
  coma), compila con la nueva, reparte el APK y luego quita la vieja.
- Pendiente recomendado: HTTPS en la VM y login por usuario (`cs_user`) en lugar de clave compartida.

## Licencias de terceros

- Leaflet: BSD-2-Clause (`vendor/leaflet-1.9.4/LICENSE`).
- leaflet-rotate: **GPL-3.0** (`vendor/leaflet-rotate-0.2.8/LICENSE`). Para uso interno de la empresa no
  hay problema; si la app se distribuyera fuera de Agrícola Guapa habría que publicar su código o
  reemplazar ese componente.
- Mapas base: © OpenStreetMap y Esri (requieren internet; las zonas vistas quedan guardadas en el celular).
