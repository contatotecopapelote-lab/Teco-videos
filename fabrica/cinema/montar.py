"""Monta o video final de um episodio "cinema" a partir do JSON do roteiro.

Uso:  python3 fabrica/cinema/montar.py roteiros/ep35.json --saida /tmp/ep35.mp4

Tudo que e do episodio vem do JSON: cenas, clipes_dir, legendas, selo, tela_celular,
correcoes_clipes, cartao_final/aviso_final e parametros de video. Temporarios ficam
num diretorio temporario do sistema, nunca dentro do repo.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
import tela_celular  # noqa: E402


def caminho(p, base):
    return p if os.path.isabs(p) else os.path.join(base, p)


def roda(cmd):
    subprocess.run(cmd, check=True)


class Montador:
    def __init__(self, ep, tmp):
        self.ep = ep
        self.tmp = tmp
        v = ep["video"]
        self.W, self.H, self.FPS = v["largura"], v["altura"], v["fps"]
        self.v = v
        self.cores = {k: tuple(c) for k, c in ep["cores"].items()}
        self.FONTE = ep["fonte"]
        self.clipes_dir = caminho(ep["clipes_dir"], RAIZ)
        self.cenas = sorted(ep["cenas"], key=lambda c: c["n"])
        # inicio de cada cena no video final
        self.inicio = {}
        t = 0.0
        for c in self.cenas:
            self.inicio[c["n"]] = t
            t += c.get("duracao", v["duracao_clipe"])

    # ---------- utilidades ----------
    def cor(self, c):
        return self.cores[c] if isinstance(c, str) else tuple(c)

    def fonte(self, tam, peso=900):
        f = ImageFont.truetype(self.FONTE, tam)
        try:
            f.set_variation_by_axes([peso])
        except Exception:
            pass
        return f

    def t(self, nome):
        return os.path.join(self.tmp, nome)

    def cod_clipe(self):
        v = self.v
        return ["-c:v", "libx264", "-crf", str(v["crf_clipes"]), "-preset", v["preset"],
                "-c:a", "pcm_s16le", "-ar", str(v["audio_hz"]), "-ac", "2"]

    # ---------- PNGs ----------
    def png_legenda(self, linhas, caminho_png):
        e = self.ep["legenda_estilo"]
        im = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        y = e["y"]
        for ln in linhas:
            txt = ln["texto"]
            tam = e["tamanho"]
            while d.textlength(txt, font=self.fonte(tam, e["peso"])) > e["largura_max"]:
                tam -= e["passo_reducao"]
            ff = self.fonte(tam, e["peso"])
            d.text((self.W // 2, y), txt, font=ff, fill=self.cor(ln["cor"]), anchor="mm",
                   stroke_width=e["contorno"], stroke_fill=tuple(e["cor_contorno"]))
            y += tam + e["espaco_linhas"]
        im.save(caminho_png)

    def png_selo(self, caminho_png):
        s = self.ep["selo"]
        im = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        f = self.fonte(s["tamanho"], s["peso"])
        w = d.textlength(s["texto"], font=f)
        x0, y0, alt = s["x"], s["y"], s["altura"]
        d.rounded_rectangle((x0, y0, x0 + w + 40, y0 + alt), s["raio"], fill=tuple(s["fundo"]))
        d.text((x0 + 20, y0 + alt / 2), s["texto"], font=f, fill=self.cor(s.get("cor", "branco")),
               anchor="lm")
        im.save(caminho_png)

    def png_final(self, caminho_png):
        cf = self.ep["cartao_final"]
        im = Image.new("RGB", (self.W, self.H), tuple(cf["fundo"]))
        d = ImageDraw.Draw(im)
        y = cf["y"]
        for fr in cf["frases"]:
            d.text((self.W // 2, y), fr["texto"], font=self.fonte(fr["tamanho"]),
                   fill=self.cor(fr["cor"]), anchor="mm")
            y += fr["tamanho"] + 30
        y += 120
        linhas = cf.get("aviso_linhas") or [self.ep["aviso_final"]]
        fa = self.fonte(cf.get("aviso_tamanho", 40), cf.get("aviso_peso", 500))
        for txt in linhas:
            d.text((self.W // 2, y), txt, font=fa, fill=tuple(cf.get("aviso_cor", [200, 205, 215])),
                   anchor="mm")
            y += cf.get("aviso_passo", 58)
        im.save(caminho_png)

    # ---------- clipes ----------
    def correcao(self, cc, rotulo_in, idx_extra):
        """Filtro de uma correcao. Devolve (entradas_extra, filtro, rotulo_out)."""
        en = ""
        if "ate_s" in cc:
            en = f":enable='lt(t,{cc['ate_s']})'"
        elif "desde_s" in cc:
            en = f":enable='gte(t,{cc['desde_s']})'"
        if cc["tipo"] == "desfocar_mascara":
            mw, mh = cc["mascara_tamanho"]
            entradas = ["-loop", "1", "-i", caminho(cc["mascara"], AQUI)]
            filtro = (f"{rotulo_in}split[a][b];[b]boxblur={cc['boxblur']}[bl];"
                      f"[{idx_extra}]format=gray,scale={mw}:{mh}[m];"
                      f"[bl][m]alphamerge[blm];[a][blm]overlay=0:0{en}:shortest=1")
            return entradas, filtro
        if cc["tipo"] == "desfocar_faixa":
            cw, ch, cx, cy = cc["crop"]
            filtro = (f"{rotulo_in}split[a][b];[b]crop={cw}:{ch}:{cx}:{cy},boxblur={cc['boxblur']}[bl];"
                      f"[a][bl]overlay={cx}:{cy}{en}")
            return [], filtro
        raise ValueError(f"correcao desconhecida: {cc['tipo']}")

    def normaliza(self, cena, saida):
        n = cena["n"]
        dur = cena.get("duracao", self.v["duracao_clipe"])
        vf = f"scale={self.W}:{self.H}:flags=lanczos,fps={self.FPS},setsar=1"
        clipe = caminho(cena["arquivo"], self.clipes_dir)
        tc = self.ep.get("tela_celular")
        tem_tela = bool(tc) and tc["clipe"] == n
        correcoes = [c for c in self.ep.get("correcoes_clipes", []) if c["clipe"] == n]

        entradas, partes = [], []
        if tem_tela:
            if tc.get("baloes"):
                png = tela_celular.gerar(self.ep, self.t("tela_celular.png"), self.clipes_dir, self.tmp)
            else:
                png = caminho(tc.get("png", "tela_celular.png"), AQUI)
            entradas += ["-i", png, "-i", clipe]  # imagem sem -loop: zoompan d= define a duracao
            idx_clipe, prox = 1, 2
        else:
            entradas += ["-i", clipe]
            idx_clipe, prox = 0, 1

        rot = f"[{idx_clipe}:v]"
        for k, cc in enumerate(correcoes):
            ext, filtro = self.correcao(cc, rot, prox)
            entradas += ext
            prox += 1 if ext else 0
            partes.append(filtro + f"[c{k}]")
            rot = f"[c{k}]"

        if tem_tela:
            ins = tc["duracao_insert"]
            ew, eh = tc["escala_insert"]
            dq = round(ins * self.FPS)
            partes.append(
                f"[0]scale={ew}:{eh},zoompan=z='1+{tc['zoom_por_quadro']}*on'"
                f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d={dq}:s={self.W}x{self.H}:fps={self.FPS},setsar=1[ins]")
            partes.append(f"{rot}trim={ins}:{dur},setpts=PTS-STARTPTS,{vf}[r]")
            partes.append("[ins][r]concat=n=2:v=1[v]")
        else:
            partes.append(f"{rot}{vf}[v]")

        roda(["ffmpeg", "-v", "error", "-y"] + entradas +
             ["-filter_complex", ";".join(partes), "-map", "[v]", "-map", f"{idx_clipe}:a",
              "-t", str(dur)] + self.cod_clipe() + [saida])

    # ---------- montagem ----------
    def montar(self, saida_final):
        v = self.v
        pedacos = []
        for cena in self.cenas:
            p = self.t(f"n{cena['n']}.mkv")
            self.normaliza(cena, p)
            pedacos.append(p)

        cf = self.ep["cartao_final"]
        self.png_final(self.t("final.png"))
        pf = self.t("final.mkv")
        roda(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", str(cf["duracao"]), "-i", self.t("final.png"),
              "-f", "lavfi", "-t", str(cf["duracao"]), "-i", f"anullsrc=r={v['audio_hz']}:cl=stereo",
              "-vf", f"fps={self.FPS},setsar=1,fade=t=in:st=0:d={cf['fade_in']}",
              "-c:v", "libx264", "-crf", str(v["crf_clipes"]), "-pix_fmt", "yuv420p",
              "-c:a", "pcm_s16le", pf])
        pedacos.append(pf)

        lista = self.t("lista.txt")
        with open(lista, "w") as f:
            for p in pedacos:
                f.write(f"file '{p}'\n")
        base = self.t("base.mkv")
        roda(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista,
              "-c:v", "libx264", "-crf", str(v["crf_clipes"]), "-preset", v["preset"], "-pix_fmt", "yuv420p",
              "-c:a", "pcm_s16le", base])

        entradas, filtros = [], []
        cadeia = "[0:v]"
        k = 0
        for k, lg in enumerate(self.ep["legendas"]):
            p = self.t(f"leg{k}.png")
            self.png_legenda(lg["linhas"], p)
            entradas += ["-i", p]
            t0 = self.inicio[lg["clipe"]] + lg["inicio"]
            t1 = self.inicio[lg["clipe"]] + lg["fim"]
            filtros.append(f"{cadeia}[{k + 1}:v]overlay=0:0:enable='between(t,{t0:.2f},{t1:.2f})'[s{k}]")
            cadeia = f"[s{k}]"
        n = len(self.ep["legendas"]) + 1
        if self.ep.get("selo"):
            s = self.ep["selo"]
            self.png_selo(self.t("selo.png"))
            entradas += ["-i", self.t("selo.png")]
            filtros.append(f"{cadeia}[{n}:v]overlay=0:0:enable='between(t,{s['inicio']},{s['fim']})'[vout]")
        else:
            filtros.append(f"{cadeia}null[vout]")
        ln = v["loudnorm"]
        roda(["ffmpeg", "-v", "error", "-y", "-i", base] + entradas +
             ["-filter_complex", ";".join(filtros) +
              f";[0:a]loudnorm=I={ln['I']}:TP={ln['TP']}:LRA={ln['LRA']}[aout]",
              "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-crf", str(v["crf_final"]),
              "-preset", v["preset"], "-pix_fmt", "yuv420p", "-r", str(self.FPS),
              "-c:a", "aac", "-b:a", f"{v['audio_kbps']}k", "-ar", str(v["audio_hz"]),
              "-movflags", "+faststart", saida_final])


def main():
    ap = argparse.ArgumentParser(description="Monta um episodio cinema a partir do JSON.")
    ap.add_argument("json")
    ap.add_argument("--saida", help="MP4 final (padrao: 'saida' do JSON, relativo a pasta do JSON)")
    a = ap.parse_args()
    with open(a.json, encoding="utf-8") as f:
        ep = json.load(f)
    saida = os.path.abspath(a.saida or caminho(ep["saida"], os.path.dirname(os.path.abspath(a.json))))
    with tempfile.TemporaryDirectory(prefix=f"ep{ep.get('ep', '')}_") as tmp:
        Montador(ep, tmp).montar(saida)
    print("pronto", saida)


if __name__ == "__main__":
    sys.exit(main())
