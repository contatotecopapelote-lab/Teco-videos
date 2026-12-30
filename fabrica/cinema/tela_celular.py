"""Tela de celular em portugues (substitui o texto ilegivel que a IA poe na tela).

Le tudo do JSON do episodio (chave "tela_celular"): contato, status, hora, baloes,
campo de texto, clipe e segundo do quadro de fundo.

Uso direto:  python3 fabrica/cinema/tela_celular.py roteiros/ep35.json [--saida ARQ.png]
Uso pelo montar.py:  from tela_celular import gerar
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
F = "/usr/share/fonts/opentype/inter/"


def caminho(p, base):
    """Caminho relativo vira relativo a `base`; absoluto fica como esta."""
    return p if os.path.isabs(p) else os.path.join(base, p)


def gerar(ep, saida_png, clipes_dir=None, tmpdir=None):
    """Desenha a tela do celular de `ep` (dict do JSON) e salva em `saida_png`."""
    tc = ep["tela_celular"]
    W, H = tc.get("tamanho", [720, 1280])
    if clipes_dir is None:
        clipes_dir = caminho(ep["clipes_dir"], RAIZ)
    cena = next(c for c in ep["cenas"] if c["n"] == tc["clipe"])
    clipe = caminho(cena["arquivo"], clipes_dir)

    f_nome = ImageFont.truetype(F + "Inter-SemiBold.otf", 26)
    f_sub = ImageFont.truetype(F + "Inter-Regular.otf", 18)
    f_msg = ImageFont.truetype(F + "Inter-Regular.otf", 25)
    f_msg_b = ImageFont.truetype(F + "Inter-Bold.otf", 25)
    f_hora = ImageFont.truetype(F + "Inter-Regular.otf", 16)

    with tempfile.TemporaryDirectory(dir=tmpdir) as td:
        quadro = os.path.join(td, "fundo.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(tc.get("fundo_quadro_s", 0.3)),
                        "-i", clipe, "-frames:v", "1", quadro], check=True)
        fundo = Image.open(quadro).convert("RGB").resize((W, H))
    fundo = fundo.filter(ImageFilter.GaussianBlur(28))
    fundo = Image.blend(fundo, Image.new("RGB", (W, H), (40, 25, 10)), 0.25)

    # aparelho
    px, py, pw, ph = 110, 150, 500, 1000
    sombra = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sombra).rounded_rectangle((px + 10, py + 20, px + pw + 10, py + ph + 20), 70, fill=150)
    fundo.paste((0, 0, 0), (0, 0), sombra.filter(ImageFilter.GaussianBlur(25)))
    d = ImageDraw.Draw(fundo)
    d.rounded_rectangle((px, py, px + pw, py + ph), 70, fill=(18, 18, 20))
    sx, sy, sw, sh = px + 16, py + 16, pw - 32, ph - 32
    tela = Image.new("RGB", (sw, sh), (236, 229, 221))
    t = ImageDraw.Draw(tela)
    # barra do app
    t.rectangle((0, 0, sw, 150), fill=(0, 94, 84))
    t.text((sw // 2, 34), tc.get("hora_status", "9:41"), font=f_hora, fill="white", anchor="mm")
    t.ellipse((24, 70, 84, 130), fill=(200, 205, 210))
    t.ellipse((40, 78, 68, 106), fill=(120, 130, 140))
    t.pieslice((30, 100, 78, 150), 180, 360, fill=(120, 130, 140))
    t.text((100, 82), tc["contato"], font=f_nome, fill="white")
    t.text((100, 114), tc.get("status", "online"), font=f_sub, fill=(200, 235, 230))

    def balao(y, linhas, hora):
        linhas = [(l["texto"], f_msg_b if l.get("negrito") else f_msg) for l in linhas]
        larg = max(t.textlength(txt, font=fn) for txt, fn in linhas) + 44
        alt = 40 * len(linhas) + 44
        t.rounded_rectangle((22, y, 22 + larg, y + alt), 18, fill="white")
        for i, (txt, fn) in enumerate(linhas):
            t.text((44, y + 20 + 40 * i), txt, font=fn, fill=(20, 20, 20))
        t.text((22 + larg - 14, y + alt - 10), hora, font=f_hora, fill=(140, 140, 140), anchor="rb")
        return y + alt + 18

    y = 190
    for b in tc["baloes"]:
        y = balao(y, b["linhas"], b["hora"])
    # campo de digitar
    t.rounded_rectangle((16, sh - 86, sw - 90, sh - 26), 30, fill="white")
    t.text((44, sh - 56), tc.get("campo_texto", "Mensagem"), font=f_msg, fill=(160, 160, 160), anchor="lm")
    t.ellipse((sw - 76, sh - 86, sw - 16, sh - 26), fill=(0, 150, 136))

    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, sw, sh), 56, fill=255)
    fundo.paste(tela, (sx, sy), mask)
    d.rounded_rectangle((px + pw // 2 - 70, py + 26, px + pw // 2 + 70, py + 56), 15, fill=(18, 18, 20))
    fundo.save(saida_png)
    return saida_png


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("json")
    ap.add_argument("--saida", help="PNG de saida (padrao: o 'png' do JSON, na pasta deste script)")
    a = ap.parse_args()
    with open(a.json, encoding="utf-8") as f:
        ep = json.load(f)
    saida = a.saida or caminho(ep["tela_celular"].get("png", "tela_celular.png"), AQUI)
    gerar(ep, saida)
    print("ok", saida)


if __name__ == "__main__":
    sys.exit(main())
