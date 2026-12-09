"""Genera el video "Antes y Ahora" a partir de fotos.json.

Uso:  python3 hacer_video.py
Para agregar fotos: copiarlas a fotos/ y sumar un par en fotos.json
(o completar un "ahora": null). Luego volver a correr el script.
"""
import json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

BASE = os.path.dirname(os.path.abspath(__file__))
FOTOS = os.path.join(BASE, "fotos")
W, H = 1920, 1080
CELESTE = (41, 160, 222)
CELESTE_OSC = (18, 92, 140)
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_S = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FADE = 0.8


def font(path, size):
    return ImageFont.truetype(path, size)


def cargar(spec):
    if spec is None:
        return None
    if isinstance(spec, str):
        spec = {"archivo": spec}
    im = ImageOps.exif_transpose(Image.open(os.path.join(FOTOS, spec["archivo"]))).convert("RGB")
    if spec.get("recorte"):
        im = im.crop(tuple(spec["recorte"]))
    return im


def fondo():
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(255 * (1 - 0.45 * t) + c * 0.45 * t) for c in CELESTE))
    # montañas como en el escudo
    m = Image.new("RGBA", (W, H))
    md = ImageDraw.Draw(m)
    md.polygon([(0, 930), (380, 800), (700, 880), (1000, 760), (1250, 850), (1500, 790), (1920, 900), (1920, 1080), (0, 1080)],
               fill=CELESTE + (90,))
    md.polygon([(0, 1000), (500, 900), (900, 990), (1350, 880), (1920, 980), (1920, 1080), (0, 1080)],
               fill=CELESTE_OSC + (60,))
    bg.paste(m, (0, 0), m)
    return bg


LOGO = None


def logo(alto):
    global LOGO
    if LOGO is None:
        LOGO = Image.open(os.path.join(FOTOS, "logo.jpg")).convert("RGBA")
        # fondo blanco del logo -> transparente fuera del óvalo
        mask = Image.new("L", LOGO.size, 0)
        ImageDraw.Draw(mask).ellipse([4, 4, LOGO.width - 4, LOGO.height - 4], fill=255)
        LOGO.putalpha(mask)
    return LOGO.resize((int(LOGO.width * alto / LOGO.height), alto), Image.LANCZOS)


def tarjeta(im, caja_w, caja_h):
    """Foto con marco blanco y sombra; im=None -> espacio de foto pendiente."""
    borde = 18
    if im is None:
        w, h = int(caja_h * 0.75), caja_h
        card = Image.new("RGBA", (w, h), (255, 255, 255, 150))
        d = ImageDraw.Draw(card)
        d.rounded_rectangle([6, 6, w - 7, h - 7], 20, outline=CELESTE + (255,), width=5)
        f = font(FONT_S, 46)
        for i, txt in enumerate(["Foto", "pendiente"]):
            tw = d.textlength(txt, font=f)
            d.text(((w - tw) / 2, h / 2 - 60 + i * 64), txt, font=f, fill=CELESTE_OSC + (255,))
        return card
    esc = min((caja_w - 2 * borde) / im.width, (caja_h - 2 * borde) / im.height)
    foto = im.resize((int(im.width * esc), int(im.height * esc)), Image.LANCZOS)
    card = Image.new("RGBA", (foto.width + 2 * borde, foto.height + 2 * borde), (255, 255, 255, 255))
    card.paste(foto, (borde, borde))
    sombra = Image.new("RGBA", (card.width + 60, card.height + 60), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rectangle([30, 40, card.width + 30, card.height + 40], fill=(0, 40, 70, 110))
    sombra = sombra.filter(ImageFilter.GaussianBlur(16))
    sombra.paste(card, (30, 30), card)
    return sombra


def etiqueta(img, cx, y, txt):
    d = ImageDraw.Draw(img)
    f = font(FONT_S, 40)
    tw = d.textlength(txt, font=f)
    d.rounded_rectangle([cx - tw / 2 - 30, y, cx + tw / 2 + 30, y + 64], 32, fill=CELESTE_OSC)
    d.text((cx - tw / 2, y + 9), txt, font=f, fill="white")


def slide_par(antes, ahora, mostrar_ahora, num=None):
    img = fondo().convert("RGBA")
    img.paste(l := logo(110), (40, 30), l)
    caja_w, caja_h = 820, 820
    for cx, foto, txt, visible in [(W // 4 + 20, antes, "ANTES", True), (3 * W // 4 - 20, ahora, "AHORA", mostrar_ahora)]:
        if not visible:
            continue
        c = tarjeta(foto, caja_w, caja_h)
        x, y = cx - c.width // 2, 140 + (caja_h + 60 - c.height) // 2
        img.paste(c, (x, y), c)
        etiqueta(img, cx, 120, txt)
    if num and os.environ.get("NUMEROS"):
        ImageDraw.Draw(img).text((W - 140, 30), f"#{num}", font=font(FONT_S, 48), fill=CELESTE_OSC)
    return img.convert("RGB")


def slide_titulo(lineas):
    img = fondo().convert("RGBA")
    l = logo(480)
    img.paste(l, ((W - l.width) // 2, 110), l)
    d = ImageDraw.Draw(img)
    y = 650
    for txt, size, color in lineas:
        f = font(FONT_B, size)
        tw = d.textlength(txt, font=f)
        d.text(((W - tw) / 2, y), txt, font=f, fill=color)
        y += size + 30
    return img.convert("RGB")


LIB = "/usr/share/fonts/truetype/liberation/LiberationSerif-"
ESTILOS = {"normal": LIB + "Regular.ttf", "negrita": LIB + "Bold.ttf",
           "cursiva": LIB + "BoldItalic.ttf", "titulo": LIB + "Bold.ttf"}


def partir(d, txt, f, ancho):
    lineas, actual = [], ""
    for palabra in txt.split():
        prueba = (actual + " " + palabra).strip()
        if d.textlength(prueba, font=f) <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    return lineas + ([actual] if actual else [])


def slide_texto(bloques, logo_grande=False):
    """bloques: lista de [texto, tamaño, estilo]. Texto centrado sobre el fondo."""
    img = fondo().convert("RGBA")
    d = ImageDraw.Draw(img)
    renglones = []  # (texto, fuente, color, alto)
    for i, (txt, size, estilo) in enumerate(bloques):
        f = font(ESTILOS[estilo], size)
        color = CELESTE_OSC if estilo in ("titulo", "cursiva") else (25, 35, 45)
        for r in partir(d, txt, f, 1500):
            renglones.append((r, f, color, int(size * 1.3)))
        if i < len(bloques) - 1:
            renglones.append(("", None, None, int(size * 0.6)))
    alto_texto = sum(r[3] for r in renglones)
    if logo_grande:
        l = logo(360)
        top = (H - 140 - l.height - 50 - alto_texto) // 2
        img.paste(l, ((W - l.width) // 2, top), l)
        y = top + l.height + 50
    else:
        l = logo(110)
        img.paste(l, (40, 30), l)
        y = (H - 60 - alto_texto) // 2
    for txt, f, color, alto in renglones:
        if f:
            tw = d.textlength(txt, font=f)
            d.text(((W - tw) / 2, y), txt, font=f, fill=color)
        y += alto
    return img.convert("RGB")


def dur_texto(bloques):
    letras = sum(len(b[0]) for b in bloques)
    return max(3.5, min(10.0, 1.5 + letras / 20))


def main():
    cfg = json.load(open(os.path.join(BASE, "fotos.json"), encoding="utf-8"))
    seg = cfg.get("segundos_por_par", 6)
    tmp = tempfile.mkdtemp()
    clips = []  # (png, duración)

    def add(im, dur):
        p = os.path.join(tmp, f"{len(clips):03d}.png")
        im.save(p)
        clips.append((p, dur))

    tx = cfg.get("textos", {})
    pares = cfg["pares"]
    inter = tx.get("intermedios", [])
    textos = tx.get("inicio", []) + inter + tx.get("final", [])
    t_textos = sum(dur_texto(b["bloques"]) for b in textos)
    if cfg.get("ajustar_a_musica") and cfg.get("musica"):
        dur_m = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                      "-of", "csv=p=0", os.path.join(FOTOS, cfg["musica"])],
                                     capture_output=True, text=True).stdout)
        seg = max(4.0, (dur_m - 1.5 - t_textos) / len(pares))
        print(f"Música {dur_m:.0f}s -> {seg:.2f}s por alumno")

    def add_texto(b):
        add(slide_texto(b["bloques"], b.get("logo_grande", False)), dur_texto(b["bloques"]))

    for b in tx.get("inicio", []):
        add_texto(b)
    # textos intermedios repartidos entre los alumnos
    cortes = {round(len(pares) * (k + 1) / (len(inter) + 1)): b for k, b in enumerate(inter)}
    for n, par in enumerate(pares, 1):
        a, b = cargar(par.get("antes")), cargar(par.get("ahora"))
        add(slide_par(a, b, False, n), seg * 0.4)
        add(slide_par(a, b, True, n), seg * 0.6)
        if os.environ.get("NUMEROS"):
            slide_par(a, b, True, n).resize((640, 360)).save(os.path.join(tmp, f"hoja_{n:02d}.jpg"))
        if n in cortes:
            add_texto(cortes[n])
    if os.environ.get("NUMEROS"):
        hojas = sorted(f for f in os.listdir(tmp) if f.startswith("hoja_"))
        filas = (len(hojas) + 2) // 3
        hoja = Image.new("RGB", (1920, 360 * filas), "white")
        for i, f in enumerate(hojas):
            hoja.paste(Image.open(os.path.join(tmp, f)), ((i % 3) * 640, (i // 3) * 360))
        hoja.save(os.path.join(BASE, "revisar_pares.jpg"), quality=85)
    for b in tx.get("final", []):
        add_texto(b)

    # Cuadros generados acá (fundidos incluidos) y enviados a ffmpeg por tubería
    FPS = 30
    total = sum(d for _, d in clips) + FADE
    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    filt = [f"[0:v]fade=t=in:st=0:d=1,fade=t=out:st={total - 1:.2f}:d=1,format=yuv420p[out]"]
    mapas = ["-map", "[out]"]
    if cfg.get("musica"):
        args += ["-stream_loop", "-1", "-i", os.path.join(FOTOS, cfg["musica"])]
        filt.append(f"[1:a]atrim=0:{total:.2f},afade=t=in:st=0:d=1,"
                    f"afade=t=out:st={total - 4:.2f}:d=4[aout]")
        mapas += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
    salida = os.path.join(BASE, "antes_y_ahora.mp4")
    args += ["-filter_complex", ";".join(filt), *mapas, "-c:v", "libx264", "-crf", "20",
             "-preset", "fast", "-tune", "stillimage", "-movflags", "+faststart", salida]
    proc = subprocess.Popen(args, stdin=subprocess.PIPE)
    nf = int(FADE * FPS)
    previa = None
    for k, (p, d) in enumerate(clips):
        img = Image.open(p).convert("RGB")
        if previa is not None:
            for f in range(1, nf + 1):
                proc.stdin.write(Image.blend(previa, img, f / (nf + 1)).tobytes())
        quieto = int(round((d - (FADE if k else 0)) * FPS)) + (nf if k == len(clips) - 1 else 0)
        datos = img.tobytes()
        for _ in range(max(quieto, 1)):
            proc.stdin.write(datos)
        previa = img
    proc.stdin.close()
    if proc.wait():
        raise SystemExit("ffmpeg falló")
    print("Listo:", salida)


if __name__ == "__main__":
    main()
