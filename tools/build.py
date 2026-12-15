#!/usr/bin/env python3
"""
Compila la app Polígonos Guapa.

  python tools/build.py                  APK con la versión actual
  python tools/build.py --subir parche   sube 1.16.0 -> 1.16.1 (y el versionCode) y compila
  python tools/build.py --subir menor    sube 1.16.0 -> 1.17.0
  python tools/build.py --solo-web       solo arma dist/web/mapa_poligonos.html (sin clave)
  python tools/build.py --instalar       compila e instala en el celular conectado por USB (adb)
  python tools/build.py --sin-clave      APK sin clave incluida (el usuario la escribe en Datos -> Servidor)
  python tools/build.py --ver prueba     abre la app en el navegador del PC con datos de prueba (sin clave)
  python tools/build.py --ver real       abre la app en el navegador del PC con la API real de la VM
  python tools/build.py --web            versión web instalable para iPhone (PWA) en dist-web/ y web/*.zip (sin clave)
  python tools/build.py --ver web        la versión web en el PC con datos de prueba (clave: prueba)
  python tools/build.py --pruebas        corre las pruebas (node --test tests/)

La clave de la API sale de la variable de entorno MOVIL_API_KEY o del archivo clave_api.txt
(en la raíz, NUNCA se sube a git); si falta, el script la pide una vez y la guarda.
Solo necesita Python 3.8+ (sin paquetes) y, para el APK, Java 11+ (lo busca solo, también el de Android Studio).
La versión web NO lleva clave: cada usuario la escribe una vez en Datos -> Servidor (clave web aparte en MOVIL_API_KEYS).
"""
import argparse, getpass, hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, urllib.request, webbrowser, zipfile
from html import escape as escapar_html
from pathlib import Path

try:   # tildes y flechas sin errores en la terminal de Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True); sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ES_WINDOWS = os.name == "nt"
RAIZ = Path(__file__).resolve().parent.parent
HERRAMIENTAS = {
    "apktool.jar": ("https://github.com/iBotPeaches/Apktool/releases/download/v2.10.0/apktool_2.10.0.jar",
                    "c0350abbab5314248dfe2ee0c907def4edd14f6faef1f5d372d3d4abd28f0431"),
    "uber-apk-signer.jar": ("https://github.com/patrickfav/uber-apk-signer/releases/download/v1.3.0/uber-apk-signer-1.3.0.jar",
                            "e1299fd6fcf4da527dd53735b56127e8ea922a321128123b9c32d619bba1d835"),
}
MARCADOR_CLAVE = "'__API_KEY_APK__'"
ICONOS_WEB = ("icono-192.png", "icono-512.png", "icono-maskable-512.png", "apple-touch-icon.png")


def paso(msg): print(f"\n==> {msg}", flush=True)
def correr(cmd): return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
def fallar(msg): print(f"\nERROR: {msg}", file=sys.stderr); sys.exit(1)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def leer_version():
    v = json.loads((RAIZ / "version.json").read_text(encoding="utf-8"))
    if not re.fullmatch(r"\d+\.\d+\.\d+", v["versionName"]): fallar("versionName debe ser X.Y.Z en version.json")
    return v


def subir_version(v, parte):
    ma, mi, pa = map(int, v["versionName"].split("."))
    if parte == "mayor": ma, mi, pa = ma + 1, 0, 0
    elif parte == "menor": mi, pa = mi + 1, 0
    else: pa += 1
    v = {"versionName": f"{ma}.{mi}.{pa}", "versionCode": int(v["versionCode"]) + 1}
    (RAIZ / "version.json").write_text(json.dumps(v, indent=2) + "\n", encoding="utf-8")
    return v


def armar_html(transformar=None):
    """Une la plantilla con Leaflet, leaflet-rotate y los datos iniciales (igual que las versiones publicadas).
    transformar: solo la usa la versión web, para agregar lo de la PWA a la plantilla. El APK no la usa."""
    tpl = (RAIZ / "src/app.html").read_text(encoding="utf-8")
    css = re.sub(r"url\(images/[^)]*\)", "none", (RAIZ / "vendor/leaflet-1.9.4/leaflet.css").read_text(encoding="utf-8"))
    js = (RAIZ / "vendor/leaflet-1.9.4/leaflet.js").read_text(encoding="utf-8").replace("</script>", "<\\/script>")
    rot = (RAIZ / "vendor/leaflet-rotate-0.2.8/leaflet-rotate.js").read_text(encoding="utf-8").replace("</script>", "<\\/script>")
    rot = re.sub(r"//# sourceMappingURL=.*", "", rot)
    datos = (RAIZ / "src/datos_iniciales.json").read_text(encoding="utf-8").strip()
    json.loads(datos)  # valida que el JSON esté bien
    for marca in ("/*LEAFLET_CSS*/", "/*LEAFLET_JS*/", "/*LROT_JS*/", "__DATA__", MARCADOR_CLAVE):
        if tpl.count(marca) != 1: fallar(f"src/app.html debe tener exactamente una vez {marca}")
    if transformar: tpl = transformar(tpl)
    return (tpl.replace("/*LEAFLET_CSS*/", css).replace("/*LEAFLET_JS*/", js)
               .replace("/*LROT_JS*/", rot).replace("__DATA__", datos))


def es_api_web_valida(api):
    """La versión web exige https (el iPhone bloquea http desde una página https). localhost solo para pruebas en el PC."""
    return bool(re.fullmatch(r"https://[^\s'\"<>]+", api) or re.fullmatch(r"http://(localhost|127\.0\.0\.1)(:\d+)?/[^\s'\"<>]*", api))


def armar_web(destino, api_base=None, v=None):
    """Versión web instalable (PWA) para iPhone: index.html + sw.js + manifiesto + íconos. NO lleva la clave.
    Es la misma src/app.html; solo se le agregan las etiquetas de la PWA, src/pwa.js y src/pwa_arranque.js."""
    v = v or leer_version()
    cfg = json.loads((RAIZ / "pwa/config.json").read_text(encoding="utf-8"))
    api = (api_base or os.environ.get("API_BASE_WEB") or cfg["api_base_web"]).strip().rstrip("/")
    if not es_api_web_valida(api):
        fallar(f"La API de la versión web debe empezar por https:// (el iPhone bloquea http). Llegó: {api!r}\n"
               "   Cámbiala en pwa/config.json (api_base_web) o en la variable API_BASE_WEB.")
    pwa_js = (RAIZ / "src/pwa.js").read_text(encoding="utf-8")
    arranque = (RAIZ / "src/pwa_arranque.js").read_text(encoding="utf-8")
    for nombre, js in (("src/pwa.js", pwa_js), ("src/pwa_arranque.js", arranque)):
        if "</script" in js.lower(): fallar(f"{nombre} no puede contener </script")
    conf = json.dumps({"api": api, "nombre": cfg["nombre"], "version": v["versionName"]}, ensure_ascii=False).replace("<", "\\u003c")
    cabeza = (f'<link rel="manifest" href="./manifest.webmanifest">\n'
              f'<meta name="theme-color" content="{escapar_html(cfg["color"])}">\n'
              f'<link rel="icon" type="image/png" href="./icono-192.png">\n'
              f'<link rel="apple-touch-icon" href="./apple-touch-icon.png">\n'
              f'<meta name="apple-mobile-web-app-capable" content="yes">\n'
              f'<meta name="mobile-web-app-capable" content="yes">\n'
              f'<meta name="apple-mobile-web-app-title" content="{escapar_html(cfg["nombre_corto"])}">\n'
              f'<meta name="apple-mobile-web-app-status-bar-style" content="default">\n'
              f'<script>window.POLI_WEB={conf};</script>\n</head>')
    cola = f"<script>\n{pwa_js}\n</script>\n<script>\n{arranque}\n</script>\n</body>"

    def transformar(tpl):
        for marca in ("</head>", "</body>"):
            if tpl.count(marca) != 1: fallar(f"src/app.html debe tener exactamente una vez {marca}")
        tpl, n = re.subn(r"const API_DEFAULT='[^']*';", lambda m: f"const API_DEFAULT='{api}';", tpl)
        if n != 1: fallar("No encontré const API_DEFAULT en src/app.html")
        return tpl.replace("</head>", cabeza, 1).replace("</body>", cola, 1)

    pagina = armar_html(transformar)
    if MARCADOR_CLAVE not in pagina: fallar("La versión web quedó con clave: no debe llevarla")

    destino = Path(destino)
    if destino.exists(): shutil.rmtree(destino)
    destino.mkdir(parents=True)
    (destino / "index.html").write_text(pagina, encoding="utf-8")
    for n in ICONOS_WEB: shutil.copy(RAIZ / "pwa" / n, destino / n)
    manifiesto = {
        "id": "./", "name": cfg["nombre"], "short_name": cfg["nombre_corto"], "description": cfg.get("descripcion", ""),
        "lang": "es-CO", "start_url": "./index.html", "scope": "./", "display": "standalone", "orientation": "any",
        "background_color": cfg["fondo"], "theme_color": cfg["color"],
        "icons": [{"src": "./icono-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                  {"src": "./icono-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                  {"src": "./icono-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
    }
    (destino / "manifest.webmanifest").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Huella de TODOS los archivos: si cambia uno solo, cambia el nombre del caché y el celular baja la versión nueva.
    huella = hashlib.sha256()
    for p in sorted(destino.iterdir()):
        huella.update(p.name.encode()); huella.update(p.read_bytes())
    cache = f"poligonos-{v['versionName']}-{huella.hexdigest()[:10]}"
    # Sin "./": en el API Gateway /app/poligonos/ (con barra) no coincide con ninguna ruta y haría fallar la instalación.
    archivos = ["./index.html", "./manifest.webmanifest"] + [f"./{n}" for n in ICONOS_WEB]
    sw = (RAIZ / "pwa/sw.plantilla.js").read_text(encoding="utf-8")
    for marca in ("'__CACHE__'", "__ARCHIVOS__"):
        if sw.count(marca) != 1: fallar(f"pwa/sw.plantilla.js debe tener exactamente una vez {marca}")
    sw = sw.replace("'__CACHE__'", json.dumps(cache)).replace("__ARCHIVOS__", json.dumps(archivos))
    (destino / "sw.js").write_text(sw, encoding="utf-8")
    return {"api": api, "cache": cache, "archivos": archivos, "kb": len(pagina.encode("utf-8")) // 1024, "destino": destino}


def build_web(v):
    paso("Armando la versión web (PWA para iPhone)")
    r = armar_web(RAIZ / "dist-web", v=v)
    print(f"   dist-web/  index.html {r['kb']} KB, sw.js, manifest.webmanifest, {len(ICONOS_WEB)} íconos  (sin clave)")
    print(f"   API: {r['api']}\n   Caché: {r['cache']}")
    z = RAIZ / "web" / f"PoligonosGuapa-web-v{v['versionName']}.zip"
    z.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for p in sorted(r["destino"].iterdir()): f.write(p, p.name)
    print(f"\nLISTO: {z.relative_to(RAIZ)}  ({z.stat().st_size//1024} KB)\nSHA-256: {sha256(z)}")
    print("   Publicar: copia el zip a la VM y corre publicar_app_poligonos.sh (ver docs/PEDIDO_WEB_poligonos_iphone.md).")
    if ES_WINDOWS and not os.environ.get("CI"):
        subprocess.run(f'explorer /select,"{z}"')


def correr_pruebas():
    node = shutil.which("node")
    if not node: fallar("Las pruebas necesitan Node.js 18+: winget install OpenJS.NodeJS.LTS y reabre VSCode.")
    paso("Corriendo las pruebas (node --test tests/)")
    pruebas = sorted(str(p) for p in (RAIZ / "tests").glob("*.test.js"))
    r = subprocess.run([node, "--test", *pruebas], cwd=RAIZ)
    if r.returncode != 0: fallar("Hay pruebas que fallaron (mira arriba).")
    print("\nTodas las pruebas pasaron.")


def obtener_clave(sin_clave):
    if sin_clave: return None
    clave = os.environ.get("MOVIL_API_KEY", "").strip()
    archivo = RAIZ / "clave_api.txt"
    if not clave and archivo.exists():
        clave = archivo.read_text(encoding="utf-8").strip()
    if not clave and sys.stdin and sys.stdin.isatty():
        print("\nNo encontré la clave de la API (archivo clave_api.txt). Se pide una sola vez.")
        clave = getpass.getpass("Pégala aquí y presiona Enter (no se verá al escribir): ").strip()
        if re.fullmatch(r"[A-Za-z0-9_\-]{16,}", clave):
            archivo.write_text(clave + "\n", encoding="utf-8")
            print("   Guardada en clave_api.txt (está en .gitignore: nunca se sube a GitHub).")
    if not clave:
        fallar("No encontré la clave de la API.\n  Crea el archivo clave_api.txt en la raíz con la clave (una línea),\n"
               "  o define la variable MOVIL_API_KEY, o compila con --sin-clave.")
    if not re.fullmatch(r"[A-Za-z0-9_\-]{16,}", clave): fallar("La clave tiene caracteres raros o es muy corta. Revisa clave_api.txt.")
    return clave


def buscar_java():
    """Devuelve la ruta de un Java 11+: JAVA_HOME, PATH, Android Studio (jbr) o JDK instalados en Windows."""
    exe = "java.exe" if ES_WINDOWS else "java"
    cands = []
    if os.environ.get("JAVA_HOME"): cands.append(Path(os.environ["JAVA_HOME"]) / "bin" / exe)
    if shutil.which("java"): cands.append(Path(shutil.which("java")))
    if ES_WINDOWS:
        bases = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        patrones = ["Android/Android Studio/jbr/bin/java.exe", "Programs/Android Studio/jbr/bin/java.exe",
                    "Eclipse Adoptium/*/bin/java.exe", "Microsoft/jdk-*/bin/java.exe", "Java/*/bin/java.exe",
                    "Zulu/*/bin/java.exe", "Amazon Corretto/*/bin/java.exe"]
        for base in filter(None, bases):
            for pat in patrones: cands += sorted(Path(base).glob(pat), reverse=True)
    vistos = set()
    for c in cands:
        if str(c) in vistos or not Path(c).exists(): continue
        vistos.add(str(c))
        try: r = correr([str(c), "-version"])
        except OSError: continue
        m = re.search(r'version "(\d+)(?:\.(\d+))?', r.stderr + r.stdout)
        if not m: continue
        v = int(m.group(1)); v = int(m.group(2) or 0) if v == 1 else v   # "1.8" = Java 8
        if v >= 11:
            print(f"   Java {v}: {c}"); return str(c)
        print(f"   (descarto Java {v} en {c}: se necesita 11 o superior)")
    fallar("No encontré Java 11 o superior.\n  Instálalo con:  winget install EclipseAdoptium.Temurin.21.JDK\n"
           "  y cierra y vuelve a abrir VSCode. (Si tienes Android Studio también sirve: lo busco solo.)")


def buscar_adb():
    if shutil.which("adb"): return shutil.which("adb")
    for base in (os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk")):
        if base:
            p = Path(base) / "platform-tools" / ("adb.exe" if ES_WINDOWS else "adb")
            if p.exists(): return str(p)
    return None


def ver_en_navegador(html, modo):
    """Abre la app en el navegador del PC. prueba: API falsa local, sin clave. real: API de la VM con tu clave."""
    sys.path.insert(0, str(RAIZ / "tools"))
    import servidor_prueba as sp
    if modo == "web":
        puerto = 8767   # misma forma que en el API Gateway: la app en /app/poligonos/ y la API en /api/poligonos
        carpeta = Path(tempfile.mkdtemp(prefix="poligonos-web-"))
        armar_web(carpeta, api_base=f"http://localhost:{puerto}/api/poligonos")
        url = f"http://localhost:{puerto}/app/poligonos/index.html"
        paso(f"Abriendo la versión web en el navegador: {url}")
        print(f"   Con datos INVENTADOS. La primera vez pide la clave: escribe  {sp.CLAVE}")
        print("   F12 → Application → Service workers / Manifest para revisar la PWA. En modo celular sale 'Instala la app'.")
        print("   Para terminar: Ctrl+C en esta terminal.")
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
        try:
            sp.servir(puerto, parcial=False, carpeta=carpeta, host="127.0.0.1")
        finally:
            shutil.rmtree(carpeta, ignore_errors=True)
        return
    if modo == "prueba":
        puerto = 8765
        pagina, n = re.subn(r"const API_DEFAULT='[^']*';", f"const API_DEFAULT='http://localhost:{puerto}/poligonos/api';", html)
        if n != 1: fallar("No encontré const API_DEFAULT en src/app.html")
        pagina = pagina.replace(MARCADOR_CLAVE, f"'{sp.CLAVE}'")
        explica = "datos INVENTADOS por tools/servidor_prueba.py (no toca producción)"
    else:
        puerto = 8766   # otro puerto = otro almacenamiento en el navegador: no se mezclan datos de prueba y reales
        pagina = html.replace(MARCADOR_CLAVE, f"'{obtener_clave(False)}'")
        explica = "datos REALES de la API de la VM (internoguapa.ddns.net:8008)"
    url = f"http://localhost:{puerto}/"
    paso(f"Abriendo la app en el navegador: {url}")
    print(f"   Con {explica}.")
    print("   Usa F12 → ícono de celular para verla como en Android.  Para terminar: Ctrl+C en esta terminal.")
    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    sp.servir(puerto, parcial=False, pagina=pagina, host="127.0.0.1")


def herramientas(carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    rutas = {}
    for nombre, (url, firma) in HERRAMIENTAS.items():
        p = carpeta / nombre
        if not p.exists() or sha256(p) != firma:
            print(f"   descargando {nombre}…")
            tmp = p.with_suffix(".tmp")
            urllib.request.urlretrieve(url, tmp)
            if sha256(tmp) != firma: tmp.unlink(); fallar(f"{nombre} descargado no coincide con su huella SHA-256")
            tmp.replace(p)
        rutas[nombre] = p
    return rutas


def carpeta_trabajo():
    """En Windows, rutas con tildes (C:\\Users\\MichaelGómez) rompen aapt2: se trabaja en C:\\apk-build."""
    if os.name == "nt":
        base = Path(os.environ.get("SystemDrive", "C:") + "\\") / "apk-build" / "app-poligonos"
        if base.exists(): shutil.rmtree(base, ignore_errors=True)
        base.mkdir(parents=True, exist_ok=True)
        return base
    return Path(tempfile.mkdtemp(prefix="app-poligonos-"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--subir", choices=["parche", "menor", "mayor"])
    ap.add_argument("--solo-web", action="store_true")
    ap.add_argument("--sin-clave", action="store_true")
    ap.add_argument("--instalar", action="store_true")
    ap.add_argument("--sin-cambio-de-version", action="store_true", help="compila con la versión actual (por defecto)")
    ap.add_argument("--ver", choices=["prueba", "real", "web"], help="abre la app en el navegador del PC (no compila APK)")
    ap.add_argument("--web", action="store_true", help="versión web instalable para iPhone (PWA), sin clave")
    ap.add_argument("--pruebas", action="store_true", help="corre las pruebas con Node")
    a = ap.parse_args()

    v = leer_version()
    if a.pruebas:
        return correr_pruebas()
    if a.ver:
        return ver_en_navegador(None if a.ver == "web" else armar_html(), a.ver)
    if a.web:
        return build_web(v)
    if a.subir:
        v = subir_version(v, a.subir); print(f"Versión nueva: {v['versionName']} (código {v['versionCode']})")
    else:
        print(f"Versión: {v['versionName']} (código {v['versionCode']})")

    paso("Armando el HTML de la app")
    html = armar_html()
    web = RAIZ / "dist/web/mapa_poligonos.html"; web.parent.mkdir(parents=True, exist_ok=True)
    web.write_text(html, encoding="utf-8")   # copia web: SIN clave
    print(f"   {web.relative_to(RAIZ)}  ({len(html)//1024} KB, sin clave)")
    if a.solo_web: return

    clave = obtener_clave(a.sin_clave)
    paso("Revisando Java y herramientas")
    java = buscar_java()
    trabajo = carpeta_trabajo()
    tools = herramientas(RAIZ / "tools/bin")
    jt = shutil.copy(tools["apktool.jar"], trabajo / "apktool.jar")
    js = shutil.copy(tools["uber-apk-signer.jar"], trabajo / "uber-apk-signer.jar")

    paso("Preparando el proyecto Android")
    and_dir = trabajo / "android"
    shutil.copytree(RAIZ / "android", and_dir)
    (and_dir / "assets").mkdir(exist_ok=True)
    html_apk = html.replace(MARCADOR_CLAVE, f"'{clave}'") if clave else html
    (and_dir / "assets/index.html").write_text(html_apk, encoding="utf-8")
    yml = (and_dir / "apktool.yml").read_text(encoding="utf-8")
    yml = re.sub(r"versionCode: .*", f"versionCode: {v['versionCode']}", yml)
    yml = re.sub(r"versionName: .*", f"versionName: {v['versionName']}", yml)
    (and_dir / "apktool.yml").write_text(yml, encoding="utf-8")

    paso("Compilando con apktool")
    sin_firma = trabajo / "sin-firma.apk"
    tmp_java = trabajo / "tmp"; tmp_java.mkdir(exist_ok=True)
    r = correr([java, f"-Djava.io.tmpdir={tmp_java}", "-jar", str(jt), "b", str(and_dir), "-o", str(sin_firma),
                "-f", "-p", str(trabajo / "framework")])
    print("   " + "\n   ".join((r.stdout + r.stderr).strip().splitlines()[-4:]))
    if r.returncode != 0 or not sin_firma.exists(): fallar("apktool falló (mira el mensaje de arriba)")

    paso("Firmando")
    firmados = trabajo / "firmado"
    cmd = [java, f"-Djava.io.tmpdir={tmp_java}", "-jar", str(js), "-a", str(sin_firma), "-o", str(firmados), "--allowResign"]
    ks = os.environ.get("APK_KS")
    if ks:   # firma propia (release). OJO: cambiar de firma obliga a desinstalar la versión anterior en cada celular.
        cmd += ["--ks", ks, "--ksAlias", os.environ.get("APK_KS_ALIAS", ""), "--ksPass", os.environ.get("APK_KS_PASS", ""),
                "--ksKeyPass", os.environ.get("APK_KEY_PASS", os.environ.get("APK_KS_PASS", ""))]
        print("   con la llave de APK_KS")
    else:
        print("   con la llave de depuración de uber-apk-signer (la misma de todas las versiones anteriores)")
    r = correr(cmd)
    salida = (r.stdout + r.stderr)
    if r.returncode != 0 or "signature verified" not in salida: print(salida[-1500:]); fallar("La firma falló")
    apk = next(firmados.glob("*.apk"))

    paso("Verificando el APK")
    with zipfile.ZipFile(apk) as z:
        info = {i.filename: i for i in z.infolist()}
        if info["resources.arsc"].compress_type != zipfile.ZIP_STORED: fallar("resources.arsc quedó comprimido: Android no lo instalará")
        idx = z.read("assets/index.html").decode("utf-8")
        if clave and idx.count(clave) != 1: fallar("La clave no quedó dentro del APK")
        if not clave and MARCADOR_CLAVE not in idx: fallar("El APK sin clave no tiene el marcador esperado")
    print("   resources.arsc sin comprimir: OK | firma v2/v3: OK | clave incluida: " + ("sí" if clave else "no"))

    destino = RAIZ / "apk" / f"poligonos-guapa-v{v['versionName']}.apk"
    destino.parent.mkdir(exist_ok=True)
    shutil.copy(apk, destino)
    print(f"\nLISTO: {destino.relative_to(RAIZ)}  ({destino.stat().st_size//1024} KB)\nSHA-256: {sha256(destino)}")
    shutil.rmtree(trabajo, ignore_errors=True)
    if ES_WINDOWS and not a.instalar and not os.environ.get("CI"):
        subprocess.run(f'explorer /select,"{destino}"')   # muestra el APK en el Explorador

    if a.instalar:
        paso("Instalando en el celular (USB)")
        adb = buscar_adb()
        if not adb: fallar("No encontré adb. Instala Android Platform Tools (winget install Google.PlatformTools) o copia el APK al celular a mano.")
        dispositivos = [l for l in correr([adb, "devices"]).stdout.splitlines()[1:] if l.strip().endswith("device")]
        if not dispositivos: fallar("No hay celular conectado. Conéctalo por USB, activa la depuración USB y acepta el aviso en el celular.")
        r = correr([adb, "install", "-r", str(destino)])
        print("   " + (r.stdout + r.stderr).strip())
        if r.returncode != 0: fallar("No se pudo instalar. ¿El celular tiene la depuración USB activa?")


if __name__ == "__main__":
    main()
