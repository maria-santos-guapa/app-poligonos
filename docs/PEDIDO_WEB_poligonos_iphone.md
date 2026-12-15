# Pedido: publicar Polígonos Guapa para iPhone (HTTPS + Flask)

> De: app `app-poligonos` v1.16.x (2026-12-14, Michael Gómez, BI). Para: el chat/repo **AplicativoCosechasemilla**
> (ahí vive la API `api_movil` en el puerto **8008**, NO en app_comercial_web ni en el 5000).
> La app (la misma del APK) se publica como **app web instalable (PWA)**: se abre en Safari, se agrega a la
> pantalla de inicio y desde ahí funciona sin señal. **No cambia la API, la BD ni el APK de Android.**
> Patrón de referencia: 45 `pwa-detras-de-gateway` del CLAUDE.md de app_comercial_web (app de labores).

## Por qué hace falta HTTPS (no es opcional)

La API está en `http://internoguapa.ddns.net:8008/poligonos/api`. En una página **http**, el iPhone:
- **no deja usar el GPS** (el punto azul de "dónde estoy" frente al polígono es la razón de la app);
- **no deja registrar el service worker**, así que la app **no abre sin señal**;
- no deja pedir guardado permanente (los polígonos guardados se podrían borrar solos).

Y desde una página https el navegador **bloquea** cualquier llamada a una API http. No se toca el servidor ni
los puertos 80/443: se usa el API Gateway HTTP que ya existe y pone el HTTPS delante del 8008.

- API Gateway: **premaduracion-api**, ID **`8faw013h91`**, región **us-east-2**, etapa `$default` con
  implementación automática.
- Dirección: `https://8faw013h91.execute-api.us-east-2.amazonaws.com`
- Costo: el de API Gateway HTTP (~USD 1 por millón de peticiones; centavos al mes).

## 1. API Gateway: rutas nuevas (en CloudShell, NO en "Editar ruta" de la consola)

La API de esta app vive en **otro puerto (8008, contenedor Docker de AplicativoCosechasemilla)** que las de
labores/premaduración (5000): por eso las integraciones apuntan a `:8008` y la ruta de la API cambia de forma
(en el servidor es `/poligonos/api/...`, en el gateway queda `/api/poligonos/...`).

| Ruta en el gateway | Integración HTTP_PROXY (ANY) |
|---|---|
| `ANY /api/poligonos/{proxy+}` | `http://internoguapa.ddns.net:8008/poligonos/api/{proxy}` |
| `GET /app/poligonos` | `http://internoguapa.ddns.net:8008/app/poligonos` |
| `GET /app/poligonos/{proxy+}` | `http://internoguapa.ddns.net:8008/app/poligonos/{proxy}` |

La app entra por **`/app/poligonos/index.html`** (en API Gateway `/app/poligonos/` con barra no coincide con
`{proxy+}`; `/app/poligonos` sin barra lo redirige Flask a `index.html`).

Consola de AWS → región **us-east-2** → ícono de CloudShell (`>_`) → pegar:
```bash
REG=us-east-2
API=8faw013h91
aws apigatewayv2 get-apis --region $REG --query "Items[?ApiId=='$API'].{id:ApiId,nombre:Name,url:ApiEndpoint}"   # debe salir premaduracion-api

# Antes de crear: que no existan ya (si salen, NO duplicar)
aws apigatewayv2 get-routes --region $REG --api-id $API --query "Items[?contains(RouteKey,'poligonos')].RouteKey"

I1=$(aws apigatewayv2 create-integration --region $REG --api-id $API --integration-type HTTP_PROXY --integration-method ANY \
     --payload-format-version 1.0 --integration-uri "http://internoguapa.ddns.net:8008/poligonos/api/{proxy}" \
     --timeout-in-millis 30000 --query IntegrationId --output text)
aws apigatewayv2 create-route --region $REG --api-id $API --route-key "ANY /api/poligonos/{proxy+}" --target integrations/$I1

I2=$(aws apigatewayv2 create-integration --region $REG --api-id $API --integration-type HTTP_PROXY --integration-method ANY \
     --payload-format-version 1.0 --integration-uri "http://internoguapa.ddns.net:8008/app/poligonos" \
     --query IntegrationId --output text)
aws apigatewayv2 create-route --region $REG --api-id $API --route-key "GET /app/poligonos" --target integrations/$I2

I3=$(aws apigatewayv2 create-integration --region $REG --api-id $API --integration-type HTTP_PROXY --integration-method ANY \
     --payload-format-version 1.0 --integration-uri "http://internoguapa.ddns.net:8008/app/poligonos/{proxy}" \
     --query IntegrationId --output text)
aws apigatewayv2 create-route --region $REG --api-id $API --route-key "GET /app/poligonos/{proxy+}" --target integrations/$I3

aws apigatewayv2 get-stages --region $REG --api-id $API --query "Items[].{etapa:StageName,auto:AutoDeploy}"   # $default con auto=true: no hay que desplegar
```

Probar (desde CloudShell o cualquier PC):
```bash
GW=https://8faw013h91.execute-api.us-east-2.amazonaws.com
curl -i $GW/api/poligonos/salud                                   # 401 "Clave de acceso inválida" = llega a Flask (bien)
read -s -p "Clave web: " K; echo
curl -s -o /dev/null -w "%{http_code} %{size_download} B %{time_total} s\n" -H "X-API-Key: $K" -H "Accept-Encoding: gzip" $GW/api/poligonos/poligonos
```
- **Puerto 8008 abierto hacia internet**: el gateway llama a `internoguapa.ddns.net:8008` desde AWS. El APK ya
  lo usa desde la calle, así que debería estar abierto; si el `curl` da 503/504, revisar el reenvío del router.
- **Límites** (cumplen, con poco margen): cuerpo máx. **10 MB** y **30 s** por petición. `/poligonos` completo
  pesa ~7,2 MB sin comprimir y ~525 KB con gzip (Flask ya comprime). Si el `time_total` pasa de ~20 s, avisar:
  la descarga completa podría cortarse a los 30 s.
- Sin CORS en el gateway: página y API quedan en el MISMO origen (`https://8faw013h91...`).
- Pasa tal cual el header `X-API-Key`.

## 2. Clave web aparte (Versión A: la web NO lleva la clave)

- Generar una clave nueva solo para la web: `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`.
- Agregarla a `MOVIL_API_KEYS` en el `.env` junto al `docker-compose.yml` (separada por coma de la del APK) y
  recrear el contenedor: `docker compose up -d` (con `restart` no relee el `.env`).
- Cada usuario de iPhone la escribe **una vez** en Datos → Servidor. Si se filtra, se quita solo esa sin
  tocar el APK.

## 3. Flask (AplicativoCosechasemilla): servir la app en `/app/poligonos/`

Blueprint nuevo `app/blueprints/app_poligonos_web/` (prefijo `/app/poligonos`), registrado en `create_app()`
junto a `api_movil`. **Público**: sin Flask-Login (la app se autentica con `X-API-Key` contra la API).

- **Carpeta DENTRO del repo y en `.gitignore`** (trampa Docker): el contenedor solo monta `Web Page/` en `/app`
  (`.:/app`). La carpeta es `Web Page/app_poligonos_web/` (adentro: `/app/app_poligonos_web/actual`).
  Agregar `Web Page/app_poligonos_web/` al `.gitignore`. Configurable con la variable `POLIGONOS_WEB_DIR`.
  Si no existe → **404** con texto "La app web de polígonos no está publicada".
- El enlace `actual` debe ser **RELATIVO** (`actual -> v20261214-1530`): uno absoluto apuntaría a
  `/home/ubuntu/...`, que no existe dentro del contenedor.
- `GET /app/poligonos` y `GET /app/poligonos/` → 302 a `/app/poligonos/index.html` con **`Location` relativo**
  (`resp.autocorrect_location_header = False`). Werkzeug 2.2.3 ya no lo vuelve absoluto por defecto, pero se deja
  explícito: si algún día se baja de versión, el iPhone saldría a `http://...:8008` sin https.
- `GET /app/poligonos/<archivo>` → `send_from_directory`. Solo nombres de un nivel (no hay subcarpetas), nada de
  `..`, ocultos ni listar carpetas; 404 si no existe.
- Headers:
  - `index.html`, `sw.js`, `manifest.webmanifest`: `Cache-Control: no-cache` (la versión nueva se ve al abrir con señal).
  - Íconos `.png`: `Cache-Control: public, max-age=86400`.
  - Tipos: `.webmanifest` → `application/manifest+json`; `.js` → `text/javascript; charset=utf-8`.
  - `X-Content-Type-Options: nosniff`.
- El `after_request` `_registrar_acceso` de `app/__init__.py` registra TODO en `logs_actualizacion`: saltar los
  endpoints de este blueprint (`endpoint.startswith('app_poligonos_web.')`), son archivos estáticos.
- Detrás del gateway `request.remote_addr` es la IP de AWS, no la del celular: no usarla para bloqueos (el
  `Limiter` por IP de `create_app()` no tiene límites hoy; si se ponen, todos los iPhone compartirían el mismo).

Esqueleto sugerido:
```python
import os
from flask import Blueprint, abort, redirect, send_from_directory, current_app

app_poligonos_web = Blueprint('app_poligonos_web', __name__, url_prefix='/app/poligonos')
SIN_CACHE = {'index.html', 'sw.js', 'manifest.webmanifest'}
TIPOS = {'.webmanifest': 'application/manifest+json', '.js': 'text/javascript; charset=utf-8'}

def _carpeta():
    base = os.environ.get('POLIGONOS_WEB_DIR') or os.path.join(current_app.root_path, '..', 'app_poligonos_web')
    return os.path.realpath(os.path.join(base, 'actual'))

@app_poligonos_web.route('', strict_slashes=False)
def entrada():
    resp = redirect('/app/poligonos/index.html', code=302)
    resp.autocorrect_location_header = False
    return resp

@app_poligonos_web.route('/<archivo>')
def archivo(archivo):
    carpeta = _carpeta()
    if not os.path.isdir(carpeta):
        return 'La app web de polígonos no está publicada', 404
    if archivo.startswith('.') or '/' in archivo or '\\' in archivo:
        abort(404)
    ext = os.path.splitext(archivo)[1]
    resp = send_from_directory(carpeta, archivo, mimetype=TIPOS.get(ext))   # 404 si no existe
    resp.headers['Cache-Control'] = 'no-cache' if archivo in SIN_CACHE else 'public, max-age=86400'
    resp.headers['X-Content-Type-Options'] = 'nosniff'
    return resp
```

## 4. Publicar una versión (Michael)

Michael genera el zip con **Ctrl+Shift+B → "🍏 Web (iPhone)"** (queda en
`app-poligonos\web\PoligonosGuapa-web-v<versión>.zip`, sin clave). Pedir el script
`Web Page/scripts/publicar_app_poligonos.sh <zip>` que:
1. Descomprima en `Web Page/app_poligonos_web/v<fecha-hora>/`.
2. Verifique que trae `index.html`, `sw.js` y `manifest.webmanifest`, y que `index.html` NO trae una clave
   (debe contener `'__API_KEY_APK__'`). Si algo falla, aborta sin tocar `actual`.
3. Cambie el enlace `actual` **de forma atómica y relativa**: `ln -sfn v<fecha-hora> actual.tmp && mv -T actual.tmp actual`
   (dentro de `app_poligonos_web/`).
4. Deje las 3 últimas versiones (volver atrás = apuntar `actual` a la anterior).
5. Compruebe `docker exec <contenedor_flask> ls /app/app_poligonos_web/actual/index.html`.
No hace falta reiniciar Flask ni el contenedor.

## 5. Seguridad

- La web **no lleva clave**: el usuario escribe la clave web una vez (queda en el almacenamiento de la app en
  su iPhone). Clave distinta a la del APK, se puede rotar sola.
- La API sigue igual: solo GET con `X-API-Key`. Nada nuevo en BD.
- Pendiente recomendado (no bloquea): login por usuario en vez de clave compartida.

## 6. Pruebas sugeridas (Flask, con el cliente de pruebas)

- `GET /app/poligonos` → 302 con `Location: /app/poligonos/index.html` (relativo); `GET /app/poligonos/index.html` → 200 HTML.
- `GET /app/poligonos/sw.js` → `no-cache` y `text/javascript`; `manifest.webmanifest` → `application/manifest+json`.
- `GET /app/poligonos/..%2Fcredentials.json`, `/.env`, `/carpeta/x` → 404. Carpeta sin publicar → 404 con mensaje.
- Las peticiones a `/app/poligonos/*` no escriben en `logs_actualizacion`.
- Por el gateway: `curl -i https://8faw013h91.execute-api.us-east-2.amazonaws.com/app/poligonos` → 302 relativo;
  en un iPhone abre "Instala la app".
