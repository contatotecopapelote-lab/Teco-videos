"""Gera um episódio completo do Teco Papelote: narração (Chatterbox, voz expressiva; Kokoro como alternativa) + animação 2.5D sincronizada.
Uso: python3 episodio.py roteiro.json saida.mp4
"""
import json, math, subprocess, sys, wave, os, tempfile
import cairocffi as cairo
import teco_teste as T

VOZ_DIR = os.environ.get("TECO_VOZ_DIR", "/home/claude/voz2")
MOTOR = os.environ.get("TECO_MOTOR", "chatterbox")  # "chatterbox" (voz expressiva, escolhida em 28/12/2026) ou "kokoro"
VOZ = "pm_alex"   # só para o motor kokoro
VELOCIDADE = 1.1
EXAGERO = 0.8     # chatterbox: entonação
CFG = 0.5         # chatterbox: ritmo
PAUSA = 0.28  # segundos entre falas
_kokoro = None
_cb = None


def _frases(texto):
    import re
    partes = [p.strip() for p in re.split(r"(?<=[.!?:])\s+", texto) if p.strip()]
    juntas, buf = [], ""
    for p in partes:  # junta frases muito curtas
        buf = f"{buf} {p}".strip()
        if len(buf) >= 25:
            juntas.append(buf); buf = ""
    if buf:
        if juntas: juntas[-1] += " " + buf
        else: juntas.append(buf)
    return juntas


_whisper = None


def _norm(t):
    import re, unicodedata
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.findall(r"[a-z0-9]+", t)


def _nota(frase, audio, sr):
    """0 a 1: quanto o áudio bate com o texto (Whisper) e se não sobra fala inventada."""
    global _whisper
    import difflib, numpy as np, librosa
    from faster_whisper import WhisperModel
    if _whisper is None:
        _whisper = WhisperModel("small", device="cpu", compute_type="int8")
    a16 = librosa.resample(audio.astype(np.float32), orig_sr=sr, target_sr=16000)
    ouvido = " ".join(s.text for s in _whisper.transcribe(a16, language="pt", beam_size=1)[0])
    esperado, ouv = _norm(frase), _norm(ouvido)
    if not esperado or not ouv:
        return 0.0
    r = difflib.SequenceMatcher(None, esperado, ouv).ratio()
    dur_esperada = max(1.2, len(frase) / 13.0)
    if len(audio) / sr > 1.8 * dur_esperada + 0.8:  # fala sobrando no fim
        r *= 0.5
    return r


def tts(texto, wav_out):
    global _kokoro, _cb
    import soundfile as sf
    if MOTOR == "kokoro":
        from kokoro_onnx import Kokoro
        if _kokoro is None:
            _kokoro = Kokoro(os.path.join(VOZ_DIR, "kokoro-v1.0.onnx"), os.path.join(VOZ_DIR, "voices-v1.0.bin"))
        audio, sr = _kokoro.create(texto, voice=VOZ, speed=VELOCIDADE, lang="pt-br")
        sf.write(wav_out, audio, sr, subtype="PCM_16")
        return
    import numpy as np, torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    if _cb is None:
        _cb = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    pedacos = []
    for k, frase in enumerate(_frases(texto)):
        melhor, nota_melhor = None, -1.0
        for tentativa in range(6):  # gera, confere com o Whisper e repete se sair errado
            torch.manual_seed(7 + k + 101 * tentativa)
            w = _cb.generate(frase, language_id="pt", exaggeration=EXAGERO, cfg_weight=CFG)
            a = w.squeeze(0).numpy()
            idx = np.where(np.abs(a) > 0.01)[0]  # corta silêncio das pontas
            if len(idx):
                a = a[max(0, idx[0] - 600): idx[-1] + 1200]
            nota = _nota(frase, a, _cb.sr)
            if nota > nota_melhor:
                melhor, nota_melhor = a, nota
            if nota >= 0.7:
                break
        print(f"  voz {nota_melhor:.2f} | {frase}", flush=True)
        pedacos += [melhor, np.zeros(int(_cb.sr * 0.12), dtype=melhor.dtype)]
    sf.write(wav_out, np.concatenate(pedacos[:-1]), _cb.sr, subtype="PCM_16")


def montar_audio(segmentos, pasta):
    """Gera cada fala, junta com pausas e devolve (wav_final, [(inicio, fim)])."""
    partes, tempos, t = [], [], 0.4
    params = None
    for i, seg in enumerate(segmentos):
        w = os.path.join(pasta, f"s{i}.wav")
        tts(seg["fala"], w)
        with wave.open(w) as f:
            params = f.getparams()
            frames = f.readframes(f.getnframes())
            dur = f.getnframes() / f.getframerate()
        partes.append(frames)
        tempos.append((t, t + dur))
        t += dur + PAUSA
    sr, sw, ch = params.framerate, params.sampwidth, params.nchannels
    silencio = lambda s: b"\x00" * int(s * sr) * sw * ch
    out = os.path.join(pasta, "voz.wav")
    with wave.open(out, "wb") as f:
        f.setparams(params)
        f.writeframes(silencio(0.4))
        for p in partes:
            f.writeframes(p)
            f.writeframes(silencio(PAUSA))
        f.writeframes(silencio(1.2))
    return out, tempos, t + 1.2


def palavras_com_tempo(texto, ini, fim):
    ws = texto.split()
    pesos = [len(w) + 2 for w in ws]
    tot = sum(pesos)
    res, acc = [], ini
    for w, p in zip(ws, pesos):
        d = (fim - ini) * p / tot
        res.append((w, acc, acc + d))
        acc += d
    return res


def legenda(c, palavras, t, chaves, y_base, cx=None):
    """Mostra a frase atual em blocos de até 3 palavras, palavra por palavra, chave em destaque."""
    atual = [i for i, (_, a, b) in enumerate(palavras) if a <= t]
    if not atual:
        return
    i = atual[-1]
    if t > palavras[-1][2] + 0.15:
        return
    bloco = i // 3
    grupo = palavras[bloco * 3: bloco * 3 + 3]
    size = 84 if cx is None else 70
    gap = 24
    limite = 960 if cx is None else 640
    while size > 40 and sum(T.text_w(c, w, size) + 32 for w, _, _ in grupo) + gap * (len(grupo) - 1) > limite:
        size -= 2
    ws = [T.text_w(c, w, size) for w, _, _ in grupo]
    cx = T.W / 2 if cx is None else cx
    x = cx - (sum(ws) + gap * (len(grupo) - 1)) / 2
    for k, ((w, a, b), ww) in enumerate(zip(grupo, ws)):
        if t < a:
            break
        p = T.ease_out_back(T.prog(t, a, a + 0.18))
        limpa = w.strip(",.!?:;\"'").lower()
        c.save()
        c.translate(x + ww / 2, y_base)
        c.scale(p, p)
        if limpa in chaves:
            T.rrect(c, -ww / 2 - 16, -62, ww + 32, 100, 16)
            c.set_source_rgb(*T.ACC); c.fill()
            T.text(c, w, 0, 26, size, T.BG1)
        else:
            c.set_source_rgba(0, 0, 0, 0.55)
            T.text(c, w, 3, 29, size, (0, 0, 0))
            T.text(c, w, 0, 26, size, T.WHITE)
        c.restore()
        x += ww + gap


def cartao_item(c, i, item, t, a):
    p = T.ease_out(T.prog(t, a, a + 0.35))
    y = 470 + i * 150
    x = -700 * (1 - p) + 70
    c.save()
    c.translate(x, y)
    T.rrect(c, 0, 0, 640, 120, 22)
    c.set_source_rgba(1, 1, 1, 0.10); c.fill()
    c.arc(64, 60, 40, 0, 2 * math.pi)
    c.set_source_rgb(*T.ACC); c.fill()
    T.text(c, str(i + 1), 64, 82, 58, T.BG1)
    size = T.fit(c, item, 46, 488)
    T.text(c, item, 128, 76, size, T.WHITE, anchor="l")
    c.restore()


def cena(c, t, ep, segs, tempos, palavras, chaves, roteiro):
    T.background(c)
    n_itens = len(roteiro["itens"])
    i_lista = 2                     # segmentos 0 gancho, 1 promessa, 2..6 itens
    t_lista = tempos[1][0]
    t_caiu = tempos[i_lista + n_itens][0]
    t_cta = tempos[-1][0]
    side = T.ease_out(T.prog(t, t_lista, t_lista + 0.7))
    caiu = T.ease_out(T.prog(t, t_caiu, t_caiu + 0.5))
    enter = T.ease_out_back(T.prog(t, 0.0, 0.6))
    # Teco
    tx = T.W / 2 + side * 340
    ty = 1560 + (1 - enter) * 700
    sc = 1.15 - side * 0.45
    blink = (t % 3.1) < 0.12
    T.phone(c, T.W / 2 - 300 - side * 400, 1080, 0.95, t, (1 - side) if t > 0.4 else 0)
    T.teco(c, tx, ty, sc, t, point=side, blink=blink, ep=ep)
    # título fixo + lista acumulando
    if t >= t_lista:
        p = T.ease_out_back(T.prog(t, t_lista, t_lista + 0.4))
        c.save(); c.translate(T.W / 2, 250); c.scale(p, p)
        T.rrect(c, -430, -85, 860, 130, 22); c.set_source_rgb(*T.ACC); c.fill()
        T.text(c, roteiro["titulo"], 0, 5, T.fit(c, roteiro["titulo"], 72, 800), T.BG1)
        c.restore()
        feitos = 0
        for k, item in enumerate(roteiro["itens"]):
            a = tempos[i_lista + k][0]
            if t >= a:
                feitos += 1
                if caiu < 1:
                    c.push_group()
                    cartao_item(c, k, item, t, a)
                    c.pop_group_to_source()
                    c.paint_with_alpha(1 - caiu)
        if feitos and caiu < 1:
            T.text(c, f"{feitos}/{n_itens}", T.W - 110, 410, 54, T.ACC)
    # quadro "caiu no golpe?"
    if caiu > 0:
        c.save()
        c.translate(70 - (1 - caiu) * 700, 480)
        T.rrect(c, 0, 0, 660, 560, 30); c.set_source_rgb(*T.RED); c.fill()
        T.text(c, roteiro["caiu_titulo"], 330, 90, T.fit(c, roteiro["caiu_titulo"], 56, 600), T.WHITE)
        for k, linha in enumerate(roteiro["caiu_passos"]):
            a = tempos[i_lista + n_itens][0] + 0.6 + k * 0.9
            if t >= a:
                pp = T.ease_out(T.prog(t, a, a + 0.3))
                c.save(); c.translate(0, (1 - pp) * 30)
                T.text(c, f"{k + 1}. {linha}", 50, 190 + k * 95, T.fit(c, f"{k + 1}. {linha}", 44, 570), T.WHITE, anchor="l")
                c.restore()
        T.text(c, roteiro["base_legal"], 330, 515, T.fit(c, roteiro["base_legal"], 26, 600), (1, 0.92, 0.92))
        c.restore()
    # chamada final
    if t >= t_cta:
        p = T.ease_out_back(T.prog(t, t_cta, t_cta + 0.4))
        c.save(); c.translate(T.W / 2, 1810); c.scale(p, p)
        T.rrect(c, -450, -70, 900, 110, 55); c.set_source_rgb(*T.ACC); c.fill()
        T.text(c, "Salva pra quando precisar", 0, 8, 50, T.BG1)
        c.restore()
    # legenda falada (terço de cima no gancho; embaixo durante a lista)
    seg_atual = max([k for k, (a, b) in enumerate(tempos) if a <= t + 0.01] or [0])
    if seg_atual == 0:
        legenda(c, palavras[seg_atual], t, chaves, 560)
    else:
        legenda(c, palavras[seg_atual], t, chaves, 1290, cx=390)
    T.text(c, "TECO PAPELOTE", T.W / 2, 120, 34, (0.75, 0.78, 0.9))


def capa(roteiro, ep, out_png):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, T.W, T.H)
    c = cairo.Context(surf)
    T.background(c)
    T.teco(c, T.W / 2, 1640, 1.25, 0.0, ep=ep)
    T.rrect(c, 60, 140, 960, 96, 48); c.set_source_rgb(0.08, 0.09, 0.15); c.fill()
    T.text(c, f"TECO PAPELOTE • EP. {ep}", T.W / 2, 205, 46, T.WHITE)
    y = 420
    for linha in roteiro["capa"]:
        tam = min(100, int(100 * 920 / T.text_w(c, linha, 100)))
        w = T.text_w(c, linha, tam)
        T.rrect(c, T.W / 2 - w / 2 - 30, y - 92 * tam / 100, w + 60, 124 * tam / 100, 24); c.set_source_rgb(*T.ACC); c.fill()
        T.text(c, linha, T.W / 2, y, tam, T.BG1)
        y += 170
    surf.write_to_png(out_png)


def main(roteiro_path, out):
    roteiro = json.load(open(roteiro_path))
    ep = roteiro["ep"]
    T.EP = ep
    if roteiro.get("celular"):
        T.PHONE = tuple(roteiro["celular"])
    segs = roteiro["falas"]
    pasta = tempfile.mkdtemp()
    wav, tempos, dur = montar_audio(segs, pasta)
    palavras = [palavras_com_tempo(s["fala"], a, b) for s, (a, b) in zip(segs, tempos)]
    chaves = set(w.lower() for w in roteiro["chaves"])
    fps = T.FPS
    n = int(dur * fps)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, T.W, T.H)
    c = cairo.Context(surf)
    c.set_antialias(cairo.ANTIALIAS_BEST)
    ff = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{T.W}x{T.H}",
        "-r", str(fps), "-i", "-", "-i", wav,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(n):
        cena(c, i / fps, ep, segs, tempos, palavras, chaves, roteiro)
        surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
    ff.stdin.close(); ff.wait()
    capa(roteiro, ep, os.path.splitext(out)[0] + " - capa.png")
    print(f"ok {dur:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
