import math, subprocess, sys
import cairocffi as cairo

W, H, FPS, DUR = 1080, 1920, 30, 10.0
N = int(FPS * DUR)

BG1 = (0.06, 0.08, 0.16)
BG2 = (0.10, 0.13, 0.26)
ACC = (1.00, 0.78, 0.10)      # amarelo destaque
WHITE = (1, 1, 1)
TEAL = (0.10, 0.62, 0.66)
TEAL_D = (0.06, 0.45, 0.49)
SHIRT = (0.98, 0.72, 0.16)
SHIRT_D = (0.86, 0.56, 0.08)
SKIN = (0.99, 0.84, 0.70)
SKIN_D = (0.92, 0.72, 0.58)
RED = (0.93, 0.25, 0.25)
FONT = "Montserrat"


def ease_out_back(t):
    t = max(0.0, min(1.0, t))
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def prog(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def rrect(c, x, y, w, h, r):
    c.new_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def poly(c, pts, col):
    c.new_path()
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()
    c.set_source_rgb(*col)
    c.fill()


def text(c, s, x, y, size, col, anchor="c"):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)
    e = c.text_extents(s)
    if anchor == "c":
        x = x - e[2] / 2 - e[0]
    c.move_to(x, y)
    c.set_source_rgb(*col)
    c.show_text(s)
    return e


def text_w(c, s, size):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)
    return c.text_extents(s)[4]


def background(c):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *BG2)
    g.add_color_stop_rgb(1, *BG1)
    c.set_source(g)
    c.paint()
    c.set_source_rgba(1, 1, 1, 0.05)
    c.set_line_width(2)
    hy = 1380
    for i in range(-12, 13):
        c.move_to(W / 2 + i * 40, hy)
        c.line_to(W / 2 + i * 260, H)
    for k in range(1, 9):
        y = hy + (H - hy) * (k / 9) ** 1.8
        c.move_to(0, y)
        c.line_to(W, y)
    c.stroke()


CONF = [((i * 137) % W, (i * 271) % 1450, (i * 53) % 360, i % 3) for i in range(26)]


def confetti(c, t):
    cols = [ACC, (0.35, 0.85, 0.85), (1, 1, 1)]
    for x, y, a, k in CONF:
        yy = (y + t * 60) % 1450
        c.save()
        c.translate(x, yy)
        c.rotate(math.radians(a + t * 90))
        poly(c, [(-12, -9), (12, 0), (-12, 9)], cols[k])
        c.restore()


SUITS = [
    # (paletó claro, paletó escuro, gravata, lenço)
    ((0.13, 0.20, 0.42), (0.09, 0.14, 0.31), (0.80, 0.16, 0.20), (1, 1, 1)),        # azul-marinho
    ((0.27, 0.28, 0.31), (0.19, 0.20, 0.23), (0.85, 0.65, 0.20), (0.85, 0.65, 0.20)),  # grafite
    ((0.45, 0.10, 0.16), (0.33, 0.06, 0.11), (0.92, 0.85, 0.70), (0.92, 0.85, 0.70)),  # vinho
    ((0.07, 0.36, 0.30), (0.04, 0.26, 0.21), (0.95, 0.80, 0.30), (1, 1, 1)),        # verde-esmeralda
    ((0.72, 0.56, 0.38), (0.60, 0.45, 0.29), (0.20, 0.25, 0.45), (0.20, 0.25, 0.45)),  # caramelo
    ((0.10, 0.10, 0.12), (0.05, 0.05, 0.06), (0.05, 0.05, 0.06), (1, 1, 1)),        # smoking preto
    ((0.16, 0.30, 0.70), (0.11, 0.22, 0.54), (0.95, 0.95, 0.97), (0.95, 0.95, 0.97)),  # azul-royal
]
EP = 20
STYLES = ["blazer", "suspensorio", "colete", "aberto", "smoking"]
SHIRTS = [(0.97, 0.97, 0.98), (0.78, 0.87, 0.98), (0.98, 0.87, 0.88), (0.90, 0.95, 0.88)]
HAIR = (0.06, 0.05, 0.05)


def teco(c, cx, cy, s, t, point=0.0, blink=False, ep=None):
    """Teco no modelo 2.5D original (cabeça hexagonal facetada, corpo quadrado),
    de terno, cabelo degradê preto, barba cheia, sem boné e sem óculos."""
    e = EP if ep is None else ep
    style = STYLES[e % len(STYLES)]
    jl, jd, tie, pocket = SUITS[(e * 3) % len(SUITS)]
    if style == "smoking":
        jl, jd, tie, pocket = SUITS[5]
    shirt = SHIRTS[e % len(SHIRTS)] if style in ("suspensorio", "aberto") else (0.97, 0.97, 0.98)
    shirt_d = tuple(v * 0.88 for v in shirt)
    jacket = style in ("blazer", "aberto", "smoking")
    c.save()
    c.translate(cx, cy)
    c.scale(-s if point > 0.5 else s, s)
    c.translate(0, math.sin(t * 2 * math.pi * 1.2) * 4)
    # sombra
    c.save(); c.scale(1, 0.25); c.arc(0, 0, 120, 0, 2 * math.pi)
    c.set_source_rgba(0, 0, 0, 0.35); c.fill(); c.restore()
    # sapatos
    poly(c, [(-62, 0), (-10, 0), (-14, -16), (-56, -18)], (0.09, 0.06, 0.05))
    poly(c, [(10, 0), (62, 0), (56, -18), (14, -16)], (0.06, 0.04, 0.03))
    # calça
    poly(c, [(-50, -14), (-14, -14), (-14, -150), (-50, -150)], jl)
    poly(c, [(14, -14), (50, -14), (50, -150), (14, -150)], jd)
    if jacket:
        poly(c, [(-95, -140), (0, -140), (0, -360), (-85, -350)], jl)
        poly(c, [(0, -140), (95, -140), (85, -350), (0, -360)], jd)
        if style == "aberto":
            # blazer aberto: camisa colorida à mostra, gola aberta, sem gravata
            poly(c, [(-40, -360), (40, -360), (34, -140), (-34, -140)], shirt)
            poly(c, [(0, -360), (40, -360), (34, -140), (0, -140)], shirt_d)
            poly(c, [(-14, -360), (14, -360), (0, -330)], SKIN_D)
            poly(c, [(-40, -360), (-14, -360), (-24, -338)], (1, 1, 1))
            poly(c, [(40, -360), (14, -360), (24, -338)], (1, 1, 1))
            poly(c, [(-40, -360), (-72, -352), (-46, -230), (-34, -230)], jd)
            poly(c, [(40, -360), (72, -352), (46, -230), (34, -230)], jl)
        else:
            poly(c, [(-42, -360), (42, -360), (0, -262)], (0.97, 0.97, 0.98))
            if style == "smoking":
                poly(c, [(-20, -352), (0, -344), (-20, -336)], (0.03, 0.03, 0.04))
                poly(c, [(20, -352), (0, -344), (20, -336)], (0.03, 0.03, 0.04))
                c.set_source_rgb(0.03, 0.03, 0.04); c.arc(0, -344, 5, 0, 2 * math.pi); c.fill()
                lap_l, lap_r = (0.22, 0.22, 0.25), (0.17, 0.17, 0.20)
            else:
                poly(c, [(-9, -356), (9, -356), (6, -340), (-6, -340)], tie)
                poly(c, [(-6, -340), (6, -340), (13, -280), (0, -262), (-13, -280)], tie)
                lap_l, lap_r = jd, jl
            poly(c, [(-42, -360), (-72, -352), (-32, -262), (0, -262)], lap_l)
            poly(c, [(42, -360), (72, -352), (32, -262), (0, -262)], lap_r)
            c.set_source_rgb(0.05, 0.05, 0.06)
            for by in (-235, -200):
                c.arc(4, by, 6, 0, 2 * math.pi); c.fill()
            poly(c, [(-80, -312), (-48, -312), (-54, -296), (-74, -296)], pocket)
            poly(c, [(-80, -312), (-70, -326), (-60, -312)], pocket)
        poly(c, [(48, -330), (68, -330), (58, -312)], ACC)
        sleeve_l, sleeve_r, rolled = jd, jl, False
    else:
        # camisa social
        poly(c, [(-95, -140), (0, -140), (0, -360), (-85, -350)], shirt)
        poly(c, [(0, -140), (95, -140), (85, -350), (0, -360)], shirt_d)
        poly(c, [(-34, -360), (0, -360), (-12, -336)], (1, 1, 1))
        poly(c, [(34, -360), (0, -360), (12, -336)], (1, 1, 1))
        if style == "suspensorio":
            # suspensórios + gravata borboleta
            for x0, x1 in ((-58, -46), (46, 58)):
                poly(c, [(x0, -352), (x1, -354), (x1 + (8 if x0 < 0 else -8), -150), (x0 + (8 if x0 < 0 else -8), -150)], jl)
            c.set_source_rgb(0.75, 0.75, 0.78)
            for bx in (-44, 44):
                rrect(c, bx - 8, -168, 16, 14, 3); c.fill()
            poly(c, [(-26, -356), (0, -346), (-26, -334)], tie)
            poly(c, [(26, -356), (0, -346), (26, -334)], tie)
            c.set_source_rgb(*tie); c.arc(0, -346, 6, 0, 2 * math.pi); c.fill()
            # cinto
            poly(c, [(-95, -140), (95, -140), (95, -152), (-95, -152)], (0.12, 0.09, 0.07))
        else:
            # colete com gravata
            poly(c, [(-9, -356), (9, -356), (6, -340), (-6, -340)], tie)
            poly(c, [(-6, -340), (6, -340), (12, -300), (0, -286), (-12, -300)], tie)
            poly(c, [(-80, -340), (-30, -340), (0, -270), (0, -150), (-90, -150)], jl)
            poly(c, [(80, -340), (30, -340), (0, -270), (0, -150), (90, -150)], jd)
            c.set_source_rgb(0.85, 0.75, 0.40)
            for by in (-250, -215, -180):
                c.arc(-8, by, 5, 0, 2 * math.pi); c.fill()
            poly(c, [(48, -320), (66, -320), (57, -304)], ACC)
        sleeve_l, sleeve_r, rolled = shirt_d, shirt, style == "suspensorio"
    # braço esquerdo
    if rolled:
        poly(c, [(-95, -330), (-125, -320), (-128, -255), (-98, -258)], sleeve_l)
        poly(c, [(-128, -255), (-98, -258), (-98, -246), (-128, -244)], tuple(v * 0.8 for v in sleeve_l))
        poly(c, [(-128, -244), (-98, -246), (-102, -165), (-128, -165)], SKIN)
    else:
        poly(c, [(-95, -330), (-125, -320), (-130, -200), (-100, -205)], sleeve_l)
        poly(c, [(-130, -200), (-100, -205), (-100, -192), (-130, -188)], (1, 1, 1))
        poly(c, [(-130, -188), (-100, -192), (-102, -165), (-128, -165)], SKIN)
    # braço direito (aponta)
    c.save()
    c.translate(92, -330)
    c.rotate(-point * 1.9)
    if rolled:
        poly(c, [(0, 0), (32, 8), (34, 66), (4, 64)], sleeve_r)
        poly(c, [(4, 64), (34, 66), (34, 78), (4, 76)], tuple(v * 0.8 for v in sleeve_r))
        poly(c, [(4, 76), (34, 78), (34, 168), (8, 166)], SKIN)
    else:
        poly(c, [(0, 0), (32, 8), (36, 120), (6, 118)], sleeve_r)
        poly(c, [(6, 118), (36, 120), (36, 132), (6, 130)], (1, 1, 1))
        poly(c, [(6, 130), (36, 132), (34, 168), (8, 166)], SKIN)
    c.restore()
    # pescoço
    poly(c, [(-22, -360), (22, -360), (20, -385), (-20, -385)], SKIN_D)
    # cabeça (hexágono facetado do modelo original)
    hx = [(-100, -400), (0, -380), (100, -400), (110, -520), (0, -560), (-110, -520)]
    poly(c, [hx[0], hx[1], hx[4], hx[5]], SKIN)
    poly(c, [hx[1], hx[2], hx[3], hx[4]], SKIN_D)
    # cabelo curto acompanhando o topo da cabeça
    poly(c, [(-111, -522), (-104, -552), (-62, -586), (0, -594), (62, -586), (104, -552), (111, -522),
             (108, -521), (0, -559), (-108, -521)], HAIR)
    poly(c, [(0, -559), (108, -521), (104, -552), (62, -586), (0, -594)], (0.11, 0.10, 0.10))
    # degradê lateral contínuo até a barba (costeleta)
    for x0, x1 in ((-111, -94), (111, 94)):
        g = cairo.LinearGradient(0, -528, 0, -452)
        g.add_color_stop_rgba(0, *HAIR, 0.90)
        g.add_color_stop_rgba(1, *HAIR, 0.62)
        c.new_path()
        c.move_to(x0, -524); c.line_to(x1, -530); c.line_to(x1, -452); c.line_to(x0 * 0.96, -452)
        c.close_path(); c.set_source(g); c.fill()
    # barba curta e aparada, dentro do rosto
    c.save()
    c.push_group()
    poly(c, [(-106, -455), (-90, -455), (-72, -422), (0, -408), (72, -422), (90, -455), (106, -455),
             (100, -400), (0, -381), (-100, -400)], HAIR)
    poly(c, [(-28, -438), (28, -438), (24, -430), (0, -433), (-24, -430)], HAIR)
    c.pop_group_to_source()
    c.paint_with_alpha(0.62)
    c.restore()
    # sobrancelhas grossas
    poly(c, [(-76, -504), (-26, -510), (-26, -500), (-76, -494)], HAIR)
    poly(c, [(26, -510), (76, -504), (76, -494), (26, -500)], HAIR)
    # olhos (sem óculos)
    if blink:
        c.set_source_rgb(0.05, 0.05, 0.07); c.set_line_width(7)
        c.move_to(-64, -474); c.line_to(-36, -474)
        c.move_to(36, -474); c.line_to(64, -474); c.stroke()
    else:
        for ex in (-50, 50):
            c.save(); c.translate(ex, -474); c.scale(1.25, 1)
            c.arc(0, 0, 15, 0, 2 * math.pi); c.restore()
            c.set_source_rgb(1, 1, 1); c.fill()
            c.set_source_rgb(0.05, 0.05, 0.07)
            c.arc(ex + 4, -474, 9, 0, 2 * math.pi); c.fill()
            c.set_source_rgb(1, 1, 1)
            c.arc(ex + 7, -477, 3, 0, 2 * math.pi); c.fill()
    # boca dentro da barba
    c.set_source_rgb(0.42, 0.10, 0.10)
    c.save(); c.translate(0, -416); c.scale(1.4, 0.75)
    c.arc(0, 0, 12, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()


def labels(c):
    rrect(c, 60, 60, 420, 72, 36); c.set_source_rgb(0.08, 0.09, 0.15); c.fill()
    text(c, "TECO PAPELOTE", 270, 110, 36, WHITE)
    rrect(c, W - 260, 60, 200, 72, 36); c.set_source_rgb(*RED); c.fill()
    text(c, f"EP. {EP}", W - 160, 110, 38, WHITE)


def fit(c, s, size, maxw, minimo=14):
    while size > minimo and text_w(c, s, size) > maxw:
        size -= 2
    return size


PHONE = ("PIX", "RECEBIDO!", "toque p/ sacar")


def phone(c, x, y, s, t, alpha):
    if alpha <= 0:
        return
    shake = math.sin(t * 40) * 6 if (t % 1.2) < 0.35 else 0
    c.save()
    c.translate(x + shake, y)
    c.scale(s, s)
    c.push_group()
    rrect(c, -120, -220, 240, 440, 34)
    c.set_source_rgb(0.12, 0.12, 0.15)
    c.fill()
    rrect(c, -105, -200, 210, 400, 22)
    c.set_source_rgb(0.95, 0.96, 0.98)
    c.fill()
    rrect(c, -92, -150, 184, 150, 18)
    c.set_source_rgb(*RED)
    c.fill()
    l1, l2, l3 = PHONE
    text(c, l1, 0, -95, fit(c, l1, 46, 168), WHITE)
    text(c, l2, 0, -52, fit(c, l2, 26, 168), WHITE)
    rrect(c, -92, 20, 184, 60, 14)
    c.set_source_rgb(0.20, 0.45, 0.95)
    c.fill()
    text(c, l3, 0, 60, fit(c, l3, 24, 168), WHITE)
    c.pop_group_to_source()
    c.paint_with_alpha(alpha)
    c.restore()


CAPTION = [("Recebeu", False), ("SMS", True), ("de", False), ("Pix", True), ("pra", False), ("sacar?", True)]


def caption(c, t):
    # palavra por palavra, terço de cima
    start, step = 0.25, 0.32
    shown = [w for i, w in enumerate(CAPTION) if t >= start + i * step]
    if not shown or t > 4.0:
        return
    size = 92
    lines = [shown[:3], shown[3:]]
    y = 520
    for line in lines:
        if not line:
            continue
        widths = [text_w(c, w, size) for w, _ in line]
        gap = 26
        total = sum(widths) + gap * (len(line) - 1)
        x = W / 2 - total / 2
        for (w, key), ww in zip(line, widths):
            idx = CAPTION.index((w, key))
            p = ease_out_back(prog(t, start + idx * step, start + idx * step + 0.22))
            c.save()
            c.translate(x + ww / 2, y - 30)
            c.scale(p, p)
            if key:
                rrect(c, -ww / 2 - 16, -62, ww + 32, 104, 16)
                c.set_source_rgb(*ACC)
                c.fill()
                text(c, w, 0, 30, size, BG1)
            else:
                text(c, w, 0, 30, size, WHITE)
            c.restore()
            x += ww + gap
        y += 130


ITEMS = ["Link encurtado", "Pressa: \"só hoje\"", "Pede senha ou CPF", "Remetente estranho", "Valor inesperado"]


def title_and_list(c, t):
    if t < 3.6:
        return
    # título fixo no topo
    p = ease_out_back(prog(t, 3.6, 4.0))
    c.save()
    c.translate(W / 2, 250)
    c.scale(p, p)
    rrect(c, -430, -85, 860, 130, 22)
    c.set_source_rgb(*ACC)
    c.fill()
    text(c, "5 SINAIS DE GOLPE", 0, 5, 72, BG1)
    c.restore()
    # contador
    n = sum(1 for i in range(5) if t >= 4.2 + i * 1.05)
    if n:
        text(c, f"{n}/5", W - 110, 410, 54, ACC)
    # lista acumulando
    for i, item in enumerate(ITEMS):
        a = 4.2 + i * 1.05
        if t < a:
            continue
        p = ease_out(prog(t, a, a + 0.35))
        y = 470 + i * 150
        x = -700 * (1 - p) + 70
        c.save()
        c.translate(x, y)
        rrect(c, 0, 0, 640, 120, 22)
        c.set_source_rgba(1, 1, 1, 0.10)
        c.fill()
        c.arc(64, 60, 40, 0, 2 * math.pi)
        c.set_source_rgb(*ACC)
        c.fill()
        text(c, str(i + 1), 64, 82, 58, BG1)
        size = 46 if len(item) < 22 else 38
        text(c, item, 128, 76, size, WHITE, anchor="l")
        c.restore()


def footer(c, t):
    p = prog(t, 9.2, 9.6)
    if p <= 0:
        return
    c.save()
    c.translate(W / 2, 1810)
    c.scale(ease_out_back(p), ease_out_back(p))
    rrect(c, -450, -70, 900, 110, 55)
    c.set_source_rgb(*RED)
    c.fill()
    text(c, "Salva pra quando precisar", 0, 8, 50, WHITE)
    c.restore()


def frame(c, i):
    t = i / FPS
    background(c)
    # Teco entra de baixo, depois vai para a direita quando a lista aparece
    enter = ease_out_back(prog(t, 0.0, 0.6))
    side = ease_out(prog(t, 3.6, 4.3))
    tx = W / 2 + side * 340
    ty = 1560 + (1 - enter) * 700
    sc = 1.15 - side * 0.45
    blink = (t % 3.1) < 0.12
    phone_a = 1 - side
    phone(c, W / 2 - 300 + side * -400, 1080, 0.95, t, phone_a if t > 0.4 else 0)
    teco(c, tx, ty, sc, t, point=side, blink=blink)
    caption(c, t)
    title_and_list(c, t)
    footer(c, t)
    text(c, "TECO PAPELOTE", W / 2, 120, 34, (0.75, 0.78, 0.9))


def main(out):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    ff = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", out
    ], stdin=subprocess.PIPE)
    for i in range(N):
        frame(c, i)
        surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    if len(sys.argv) > 2:
        EP = int(sys.argv[2])
    main(sys.argv[1])
