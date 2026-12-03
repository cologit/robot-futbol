#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qr_utn.py - Generador de QR con el logo de la UTN en el centro, como HUELLA (footprint) de KiCad.

Uso interactivo (doble clic en Generar_QR_UTN.bat):
    pide el link, genera el .kicad_mod y pregunta si lo copia a tu libreria de KiCad.

Uso por linea de comandos:
    python qr_utn.py https://github.com/usuario/repo
    python qr_utn.py https://... --nombre QR_Robot --capa F.SilkS --modulo 0.6 --instalar "D:\\ruta\\Images.pretty"

Solo necesita Python 3 (la libreria de QR 'segno' viene incluida en segno_vendor.zip).

Como funciona:
  * QR con correccion de errores H (30 %): tolera que se tape parte del codigo.
  * Se borra un rectangulo central (logo + 1 modulo de margen) y ahi se dibuja el logo UTN
    (poligonos vectoriales tomados de UTN-logo-11x11.kicad_mod). Se limita al ~15 % del area
    del QR para que se siga leyendo con cualquier celular.
  * Cada modulo oscuro se dibuja como rectangulo relleno en la capa elegida
    (F.SilkS por defecto; B.Cu = cobre espejado + apertura de mascara en B.Mask).
"""
import argparse
import json
import os
import re
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, "segno_vendor.zip"))  # libreria de QR incluida (solo si no esta instalada)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    import segno
except ImportError:
    print("ERROR: no encuentro la libreria 'segno' (segno_vendor.zip) junto a este script. Copia la carpeta completa.")
    sys.exit(1)

from logo_utn_data import POLYS, ASPECT

CONFIG = os.path.join(HERE, "qr_utn_config.json")
DESTINOS_POR_DEFECTO = [
    r"D:\Programas\librerias KiCad\Images.pretty",
    os.path.join(os.path.expanduser("~"), "Documents", "KiCad", "9.0", "footprints", "Images.pretty"),
]
MAX_AREA_LOGO = 0.15      # fraccion maxima del area del QR que se borra para el logo
LOGO_ALTO_REL = 0.36      # alto del logo respecto del lado del QR (se reduce si pasa MAX_AREA_LOGO)


def uid():
    return str(uuid.uuid4())


def hacer_qr(url):
    """Devuelve (matriz de bool, n) con correccion H y la menor version posible."""
    qr = segno.make(url, error="h", micro=False, boost_error=False)
    m = [[bool(v) for v in fila] for fila in qr.matrix]
    return m, len(m), qr.version


def tamano_logo(n):
    """Devuelve (alto_logo_modulos, ancho_logo_modulos, ancho_zona, alto_zona) en modulos (enteros)."""
    h = max(5, int(round(n * LOGO_ALTO_REL)))
    while True:
        w = max(3, int(round(h * ASPECT)))
        zw, zh = w + 2, h + 2
        # paridad: la zona debe ser simetrica respecto del centro del QR (n impar -> zona impar)
        if (n - zw) % 2:
            zw += 1
        if (n - zh) % 2:
            zh += 1
        if zw * zh <= MAX_AREA_LOGO * n * n or h <= 5:
            return h, w, zw, zh
        h -= 1


def construir(url, modulo, capa):
    m, n, version = hacer_qr(url)
    h, w, zw, zh = tamano_logo(n)
    x0 = (n - zw) // 2
    y0 = (n - zh) // 2
    # Borrar zona central
    for y in range(y0, y0 + zh):
        for x in range(x0, x0 + zw):
            m[y][x] = False
    return m, n, version, (x0, y0, zw, zh), h


def runs(m, n):
    """Agrupa modulos oscuros contiguos de cada fila en (fila, x_ini, x_fin_exclusivo)."""
    out = []
    for y in range(n):
        x = 0
        while x < n:
            if m[y][x]:
                x2 = x
                while x2 < n and m[y][x2]:
                    x2 += 1
                out.append((y, x, x2))
                x = x2
            else:
                x += 1
    return out


def f(v):
    s = "%.3f" % v
    if s in ("-0.000",):
        s = "0.000"
    return s


def generar_mod(url, nombre, modulo, capa):
    m, n, version, zona, logo_h_mod = construir(url, modulo, capa)
    lado = n * modulo
    half = lado / 2.0
    espejo = capa == "B.Cu"
    capas = ["B.Cu", "B.Mask"] if espejo else ["F.SilkS"]

    def X(x):  # coordenada x en mm (con espejo si va en B.Cu)
        v = -half + x * modulo
        return -v if espejo else v

    L = []
    L.append('(footprint "%s"' % nombre)
    L.append("\t(version 20241229)")
    L.append('\t(generator "qr_utn")')
    L.append('\t(generator_version "1.0")')
    L.append('\t(layer "F.Cu")')
    desc = ("QR %s - version %d (%dx%d modulos de %.2f mm = %.1f mm), correccion H, logo UTN central."
            % (url, version, n, n, modulo, lado))
    if espejo:
        desc += " Capas B.Cu y B.Mask espejadas: se lee bien mirando la placa por abajo."
    else:
        desc += " Capa F.SilkS: se lee normal mirando la placa por arriba."
    L.append('\t(descr "%s")' % desc.replace('"', "'"))
    L.append('\t(tags "QR UTN logo codigo")')
    L.append('\t(property "Reference" "REF**" (at 0 %s 0) (layer "F.SilkS") hide (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))' % (f(-half - 1.4), uid()))
    L.append('\t(property "Value" "%s" (at 0 %s 0) (layer "F.Fab") hide (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))' % (nombre, f(half + 1.4), uid()))
    L.append('\t(property "Footprint" "" (at 0 0 0) (layer "F.Fab") hide (uuid "%s") (effects (font (size 1.27 1.27))))' % uid())
    L.append('\t(property "Datasheet" "" (at 0 0 0) (layer "F.Fab") hide (uuid "%s") (effects (font (size 1.27 1.27))))' % uid())
    L.append('\t(property "Description" "" (at 0 0 0) (layer "F.Fab") hide (uuid "%s") (effects (font (size 1.27 1.27))))' % uid())
    L.append("\t(attr board_only exclude_from_pos_files exclude_from_bom)")

    for cap in capas:
        for (y, xa, xb) in runs(m, n):
            ya = -half + y * modulo
            yb = ya + modulo
            xa_mm, xb_mm = X(xa), X(xb)
            x1, x2 = (xa_mm, xb_mm) if xa_mm <= xb_mm else (xb_mm, xa_mm)
            L.append('\t(fp_rect (start %s %s) (end %s %s) (stroke (width 0) (type solid)) (fill yes) (layer "%s") (uuid "%s"))'
                     % (f(x1), f(ya), f(x2), f(yb), cap, uid()))

    # Logo: poligonos normalizados (alto=1). Se escalan al alto en modulos.
    alto_mm = logo_h_mod * modulo
    for cap in capas:
        for poly in POLYS:
            pts = " ".join("(xy %s %s)" % (f((-px if espejo else px) * alto_mm), f(py * alto_mm)) for px, py in poly)
            L.append('\t(fp_poly (pts %s) (stroke (width 0) (type solid)) (fill yes) (layer "%s") (uuid "%s"))' % (pts, cap, uid()))

    cy = half + 1.5
    L.append('\t(fp_rect (start %s %s) (end %s %s) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd") (uuid "%s"))'
             % (f(-cy), f(-cy), f(cy), f(cy), uid()))
    L.append("\t(embedded_fonts no)")
    L.append(")")
    return "\n".join(L) + "\n", (m, n, version, zona, logo_h_mod, lado)


def generar_svg(m, n, zona, logo_h_mod, modulo, espejo=False):
    """Vista previa SVG (siempre 'como se lee', sin espejo)."""
    q = 4
    tam = n + 2 * q
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="600" height="600" shape-rendering="crispEdges">' % (tam, tam),
         '<rect width="100%" height="100%" fill="#fff"/>']
    for (y, xa, xb) in runs(m, n):
        s.append('<rect x="%d" y="%d" width="%d" height="1" fill="#000"/>' % (xa + q, y + q, xb - xa))
    c = tam / 2.0
    for poly in POLYS:
        pts = " ".join("%.3f,%.3f" % (c + px * logo_h_mod, c + py * logo_h_mod) for px, py in poly)
        s.append('<polygon points="%s" fill="#000"/>' % pts)
    s.append("</svg>")
    return "\n".join(s)


def nombre_valido(txt):
    return re.sub(r"[^A-Za-z0-9_.\-]", "_", txt)


def nombre_sugerido(url, capa):
    base = re.sub(r"^https?://", "", url.strip())
    base = base.rstrip("/").split("/")[-1] or "link"
    return nombre_valido("QR_UTN_%s_%s" % (base, capa.replace(".", "")))


def leer_config():
    try:
        with open(CONFIG, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def guardar_config(d):
    try:
        with open(CONFIG, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=2)
    except Exception:
        pass


def destino_sugerido():
    cfg = leer_config()
    cand = [cfg.get("pretty")] if cfg.get("pretty") else []
    cand += DESTINOS_POR_DEFECTO
    for c in cand:
        if c and os.path.isdir(c):
            return c
    return None


def preguntar(txt, defecto=""):
    try:
        r = input(txt).strip()
    except EOFError:
        r = ""
    return r or defecto


def main():
    ap = argparse.ArgumentParser(description="QR con logo UTN -> huella de KiCad")
    ap.add_argument("url", nargs="?", help="link que va dentro del QR")
    ap.add_argument("--nombre", help="nombre de la huella (por defecto se deduce del link)")
    ap.add_argument("--capa", choices=["F.SilkS", "B.Cu"], help="capa de dibujo (por defecto F.SilkS)")
    ap.add_argument("--modulo", type=float, help="lado de cada modulo en mm (por defecto 0.6)")
    ap.add_argument("--salida", help="carpeta de salida (por defecto, la carpeta de este script)")
    ap.add_argument("--instalar", metavar="CARPETA.pretty", help="copiar tambien a esa libreria de KiCad (sin preguntar)")
    ap.add_argument("--no-instalar", action="store_true", help="no preguntar por la libreria de KiCad")
    a = ap.parse_args()
    interactivo = a.url is None

    print("=== Generador de QR con logo UTN para KiCad ===\n")
    url = a.url or preguntar("Pega el link que va en el QR (ej: https://github.com/usuario/repo): ")
    if not url:
        print("No ingresaste ningun link.")
        return 1
    capa = a.capa or ("F.SilkS" if not interactivo else {"1": "F.SilkS", "2": "B.Cu"}.get(
        preguntar("Capa: [1] F.SilkS (serigrafia, por defecto)  [2] B.Cu (cobre espejado): ", "1"), "F.SilkS"))
    modulo = a.modulo or 0.6
    if interactivo:
        t = preguntar("Lado de cada modulo en mm [0.6]: ", "")
        if t:
            try:
                modulo = float(t.replace(",", "."))
            except ValueError:
                print("Valor invalido, uso 0.6")
    nombre = nombre_valido(a.nombre or (preguntar("Nombre de la huella [%s]: " % nombre_sugerido(url, capa),
                                                   nombre_sugerido(url, capa)) if interactivo else nombre_sugerido(url, capa)))

    contenido, (m, n, version, zona, logo_h_mod, lado) = generar_mod(url, nombre, modulo, capa)
    salida = a.salida or HERE
    os.makedirs(salida, exist_ok=True)
    ruta_mod = os.path.join(salida, nombre + ".kicad_mod")
    with open(ruta_mod, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(contenido)
    ruta_svg = os.path.join(salida, nombre + "_vista_previa.svg")
    with open(ruta_svg, "w", encoding="utf-8") as fh:
        fh.write(generar_svg(m, n, zona, logo_h_mod, modulo))

    zw, zh = zona[2], zona[3]
    print("\nListo.")
    print("  Link ........ %s" % url)
    print("  QR .......... version %d, %dx%d modulos, %.1f x %.1f mm, correccion H" % (version, n, n, lado, lado))
    print("  Logo ........ borra %.1f %% del area del QR (maximo seguro %.0f %%)" % (100.0 * zw * zh / (n * n), 100 * MAX_AREA_LOGO))
    print("  Capa ........ %s" % capa)
    print("  Huella ...... %s" % ruta_mod)
    print("  Vista previa  %s  (abrila en el navegador y probala con el celular)" % ruta_svg)
    if len(url) > 60:
        print("  AVISO: link largo; el QR queda grande. Un link mas corto (o un acortador) da un QR mas chico.")

    destino = None
    if a.instalar:
        destino = a.instalar
    elif not a.no_instalar and interactivo:
        sug = destino_sugerido()
        if sug:
            r = preguntar("\nCopiar la huella a tu libreria de KiCad?\n  %s\n[S = si / N = no / o pega otra carpeta .pretty]: " % sug, "S")
        else:
            r = preguntar("\nPega la ruta de tu carpeta .pretty de KiCad para copiarla ahi (Enter = no copiar): ", "N")
        if r.lower() in ("s", "si", "sí", "y", "yes"):
            destino = sug
        elif r.lower() not in ("n", "no", ""):
            destino = r.strip('"')
    if destino:
        if not os.path.isdir(destino):
            print("La carpeta no existe: %s  (no se copio)" % destino)
        else:
            dst = os.path.join(destino, nombre + ".kicad_mod")
            if os.path.exists(dst) and interactivo and preguntar("Ya existe %s. Sobrescribir? [s/N]: " % dst, "N").lower() not in ("s", "si", "y"):
                print("No se sobrescribio.")
            else:
                with open(dst, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(contenido)
                cfg = leer_config()
                cfg["pretty"] = destino
                guardar_config(cfg)
                print("Copiada a: %s" % dst)
                print("En KiCad: si el editor de PCB esta abierto, cerralo y abrilo de nuevo (o actualiza la libreria) para ver la huella.")
    if interactivo:
        preguntar("\nEnter para salir...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
