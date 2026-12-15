#!/usr/bin/env python3
"""
Servidor de PRUEBA con el mismo contrato de la API real, con datos inventados.
Sirve para probar cambios de la app sin tocar producción.

  python tools/servidor_prueba.py          -> http://localhost:8765/poligonos/api   (clave: prueba)
  python tools/servidor_prueba.py --parcial -> simula flask_db caído (parcial=true)

En la app (navegador): Datos -> Servidor -> http://localhost:8765/poligonos/api, clave "prueba".
Desde el celular por wifi usa la IP del PC (ej. http://192.168.1.20:8765/poligonos/api);
la app solo permite http hacia internoguapa.ddns.net, así que para el celular usa la versión web
(dist/web/mapa_poligonos.html) en el navegador del PC.
Con carpeta= (lo usa build.py --ver web) también sirve la versión web como el API Gateway:
la app en /app/poligonos/ y la API en /api/poligonos/... (mismo origen, sin CORS).
Solo usa la librería estándar de Python.
"""
import argparse, datetime as dt, gzip, json, random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CLAVE = "prueba"
RANGOS = {f"R{i}": t for i, t in enumerate(["R0 (250 - 350gr)", "R1 (351 - 450gr)", "R2 (451 - 600gr)",
                                             "R3 (601 - 900gr)", "R4 (901 - 1200gr)", "R5 (1201 - 1600gr)"])}


def ciclo(code, des, rnd):
    y = 2000 + int(code[4:6]); sie = dt.date(y, 5, 20) if des == "PC" else dt.date(y + 1, 8, 5)
    pob = 15835
    return {"desarrollo": des, "bloque": des + code, "lote_anio": f"{code[:2]}-{code[4:6]}", "rango_semilla": RANGOS[f"R{rnd.randint(0,5)}"],
            "fecha_siembra": str(sie), "grupo_siembra": f"GS{rnd.randint(1,12):02d}{code[4:6]}", "fecha_forza": str(sie + dt.timedelta(days=290)),
            "finiciosiembra": str(sie), "fcierre": str(sie + dt.timedelta(days=3)), "grupo_forza": f"GF{rnd.randint(1,9):02d}{int(code[4:6])+1}",
            "poblacion": pob, "densidad": rnd.choice([69500, 68500, 72000, 69900]), "area_bruta": 0.2345, "area_neta": 0.21463,
            "origen_semilla": "propia", "lote_origen_semilla": 32.0, "proveedor_semilla": "Guapa",
            "frutas": int(pob * rnd.uniform(0.5, 1.0)), "peso": float(rnd.randint(8000, 25000)), "razon": 1500.0,
            "fecha_primera_cosecha": str(sie + dt.timedelta(days=420)), "fecha_ultima_cosecha": str(sie + dt.timedelta(days=440)),
            "entradas_cosecha": 6, "bloques_recorridos_no_cosechados": 0, "promedio_kg_por_entrada": 3000.0, "activo": rnd.random() > .3}


def props(code, parcial):
    rnd = random.Random(code)
    cs = [ciclo(code, "PC", rnd)] + ([ciclo(code, "SC", rnd)] if code[4:6] in ("22", "23", "24") else [])
    if parcial:
        for c in cs:
            for k in ("frutas", "peso", "razon", "fecha_primera_cosecha", "fecha_ultima_cosecha"): c[k] = None
    p = dict(cs[-1]); p.update({"desarrollos": cs, "desarrollo_actual": cs[-1]["desarrollo"], "n_desarrollos": len(cs),
                                "identificador": code, "placemark_id": 0})
    return p


def payload_poligonos(parcial):
    datos = json.loads((RAIZ / "src/datos_iniciales.json").read_text(encoding="utf-8"))
    items = [{"polygon_id": pid, "blocknumber": code, "props": props(code, parcial), "updated_at": None, "deleted": False,
              "wkt_geom": "POLYGON((" + ",".join(f"{x} {y}" for x, y in pts) + "))"} for pid, code, pts in datos]
    sin_pol = [{"blocknumber": c, "props": props(c, parcial)} for c in ("560126", "700126", "120119")]
    return {"server_time": dt.datetime.now(dt.timezone.utc).isoformat(), "full": True, "parcial": parcial,
            "advertencias": ["Sin datos de cosecha: flask_db no disponible"] if parcial else [], "items": items, "bloques_sin_poligono": sin_pol}


def payload_series():
    datos = json.loads((RAIZ / "src/datos_iniciales.json").read_text(encoding="utf-8"))
    cos, sie, sem, des = [], [], [], []
    for _, code, _ in datos[:800]:
        rnd = random.Random("s" + code); y = 2000 + int(code[4:6]); d0 = dt.date(y, 5, 20)
        for i in range(3): sie.append([code, "PC", str(d0 + dt.timedelta(days=i)), 4000 + i * 500])
        for k in range(4):
            f = d0 + dt.timedelta(days=420 + k * 7)
            if f <= dt.date.today(): cos.append([code, "PC", str(f), 900 + k * 50, 1500 + k * 80])
        for k in range(3):
            f = d0 + dt.timedelta(days=500 + k * 20)
            if f > dt.date.today(): continue
            for r in ("R0", "R1", "R2", "R3"):
                q = rnd.randint(0, 90)
                if q: sem.append([code, str(f), r, q])
            des.append([code, str(f), "DESCARTE", rnd.randint(1, 20)])
    return {"server_time": dt.datetime.now(dt.timezone.utc).isoformat(), "desde": "2021-01-01", "hasta": str(dt.date.today()),
            "cosecha": cos, "siembra": sie, "semilla": sem, "semilla_descartada": des, "rangos": RANGOS,
            "descartes": {"DESCARTE": "Descarte", "DESCARTE_PARADO": "Descarte Parado"},
            "unidades": {"siembra": "plantas", "semilla": "semilla"}, "parcial": False, "advertencias": 0}


class H(BaseHTTPRequestHandler):
    parcial = False
    pagina = None   # HTML de la app que se sirve en "/" (lo pone build.py --ver)
    carpeta = None  # versión web (dist-web) que se sirve en /app/poligonos/ (lo pone build.py --ver web)
    PREFIJO = "/app/poligonos"
    TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".png": "image/png",
             ".webmanifest": "application/manifest+json; charset=utf-8", ".json": "application/json"}

    def log_message(self, fmt, *args):   # solo errores, para no llenar la terminal
        if args and str(args[1])[:1] in "45": super().log_message(fmt, *args)

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "X-API-Key")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS"); self.send_header("Cache-Control", "no-store")

    def _json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode()
        gz = "gzip" in self.headers.get("Accept-Encoding", "")
        if gz: data = gzip.compress(data)
        self.send_response(code); self._cors(); self.send_header("Content-Type", "application/json")
        if gz: self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_OPTIONS(self): self.send_response(204); self._cors(); self.end_headers()

    def _web(self, ruta):
        resto = ruta[len(H.PREFIJO):]
        if resto in ("", "/"):   # igual que Flask: redirección RELATIVA a index.html
            self.send_response(302); self.send_header("Location", H.PREFIJO + "/index.html"); self.send_header("Content-Length", "0"); self.end_headers(); return
        nombre = resto.lstrip("/")
        f = H.carpeta / nombre
        if "/" in nombre or "\\" in nombre or not f.is_file(): return self._json(404, {"error": "No encontrado"})
        data = f.read_bytes()
        self.send_response(200); self.send_header("Content-Type", H.TIPOS.get(f.suffix, "application/octet-stream"))
        self.send_header("Cache-Control", "no-cache"); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        ruta = self.path.split("?")[0]
        if H.carpeta and (ruta == H.PREFIJO or ruta.startswith(H.PREFIJO + "/")): return self._web(ruta)
        if ruta.startswith("/api/poligonos/"): ruta = "/poligonos/api/" + ruta[len("/api/poligonos/"):]   # forma del API Gateway
        ruta = ruta.rstrip("/")
        if ruta == "" and H.pagina:
            data = H.pagina.encode("utf-8")
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data); return
        if ruta == "/favicon.ico": self.send_response(204); self.end_headers(); return
        if not ruta.startswith("/poligonos/api"): return self._json(404, {"error": "No encontrado"})
        if self.headers.get("X-API-Key") != CLAVE: return self._json(401, {"error": "Clave de acceso inválida"})
        if ruta.endswith("/salud"): return self._json(200, {"ok": True, "prueba": True})
        if ruta.endswith("/poligonos"): return self._json(200, payload_poligonos(H.parcial))
        if ruta.endswith("/series"): return self._json(200, payload_series())
        return self._json(404, {"error": "No encontrado"})


def servir(puerto=8765, parcial=False, pagina=None, host="0.0.0.0", carpeta=None):
    H.parcial, H.pagina, H.carpeta = parcial, pagina, (Path(carpeta) if carpeta else None)
    try:
        srv = ThreadingHTTPServer((host, puerto), H)
    except OSError:
        print(f"\nERROR: el puerto {puerto} ya está en uso. ¿Quedó abierta otra terminal con la app? Ciérrala (Ctrl+C) y vuelve a intentar.")
        raise SystemExit(1)
    if not pagina and not carpeta:
        print(f"Servidor de prueba en http://localhost:{puerto}/poligonos/api  (clave: {CLAVE})  Ctrl+C para detener")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nDetenido.")
    finally:
        srv.server_close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--puerto", type=int, default=8765); ap.add_argument("--parcial", action="store_true")
    a = ap.parse_args()
    servir(a.puerto, a.parcial)
