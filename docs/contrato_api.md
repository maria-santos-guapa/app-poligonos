# Contrato de la API que consume la app

**Código de la API:** repo `AplicativoCosechasemilla`, carpeta
`Web Page/app/blueprints/api_movil/` (`routes.py`, `auth.py`, `poligonos.py`, `bloques.py`, `sql/`).
Pruebas: `Web Page/tests/test_api_movil.py`. Validación contra la base: `Web Page/scripts/validar_api_movil.py`.

**Base:** `http://internoguapa.ddns.net:8008/poligonos/api` (contenedor de cosecha semilla en la VM).
**Autenticación:** encabezado `X-API-Key`. Claves válidas en la variable `MOVIL_API_KEYS` del `.env` de la VM
(varias separadas por coma).

## GET /salud
Conteos de control: `poligonos`, `bloques_con_info`, `bloques_sin_info`, `bloques_sin_poligono`, `activos`,
`inactivos`, `areas_en_conflicto`, `areas_resueltas_por_regla`, `codigos_desarrollo`, `flask_db`, `series{...}`.

## GET /poligonos
```json
{ "server_time": "ISO", "full": true, "parcial": false, "advertencias": [],
  "items": [ { "polygon_id": 6314, "blocknumber": "560123", "wkt_geom": "POLYGON((lon lat, ...))",
               "props": { ...campos del ciclo vigente..., "desarrollos": [ {ciclo PC}, {ciclo SC} ],
                          "desarrollo_actual": "SC", "n_desarrollos": 2, "activo": true },
               "updated_at": "ISO", "deleted": false } ],
  "bloques_sin_poligono": [ { "blocknumber": "560126", "props": { ... } } ] }
```
Campos de cada ciclo: desarrollo, bloque, lote_anio, rango_semilla, fecha_siembra, grupo_siembra, fecha_forza,
finiciosiembra, fcierre, grupo_forza, poblacion, densidad, area_bruta, area_neta, origen_semilla,
lote_origen_semilla, proveedor_semilla, frutas, peso, razon, fecha_primera_cosecha, fecha_ultima_cosecha,
entradas_cosecha, bloques_recorridos_no_cosechados, promedio_kg_por_entrada, activo.

Si `parcial` es `true` (flask_db caído) la app conserva la cosecha que ya tenía guardada.

## GET /series
```json
{ "cosecha":  [[blocknumber, desarrollo, "YYYY-MM-DD", frutas, peso_kg]],
  "siembra":  [[blocknumber, desarrollo, "YYYY-MM-DD", plantas]],
  "semilla":  [[blocknumber, "YYYY-MM-DD", rango, cantidad]],
  "semilla_descartada": [[blocknumber, "YYYY-MM-DD", tipo, cantidad]],
  "rangos": {"R0": "R0 (250 - 350gr)", ...}, "descartes": {"DESCARTE": "Descarte", ...},
  "parcial": false, "advertencias": 0 }
```

## Reglas de negocio que aplica la API (decididas con el negocio)
- 1 polígono → N ciclos (PC, SC) de `blocks_desarrollo`; el vigente es SC si existe, si no PC.
- Área: `blocks` (área − drenajes)/10.000; si `descripcion` está repetida con áreas distintas se usa la fila
  con decimales; si no se puede decidir, área en null (la app muestra "área en revisión").
- Fechas de texto se convierten en Python (a_fecha); desarrollo SC: inicio y cierre de siembra = fecha de siembra.
- Promedio kg por entrada igual que la web (peso con fillna(0)).
