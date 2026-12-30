# Teco Papelote: vídeos

Repositório de trabalho do Teco Papelote.

- `fabrica/`: scripts que geram cada episódio normal (animação 2.5D + narração). O motor de voz padrão é o Chatterbox (multilíngue, em português, conferido pelo Whisper); o Kokoro (voz "pm_alex") é o plano B, com `TECO_MOTOR=kokoro`.
- `fabrica/cinema/`: formato cinema (cenas do Google Flow/Veo, sem o Teco). Montar: `python3 fabrica/cinema/montar.py roteiros/epNN.json --saida videos/epNN.mp4`. Padrão semanal: [fabrica/cinema/PADRAO.md](fabrica/cinema/PADRAO.md).
- `roteiros/`: roteiro de cada episódio em JSON.
- `videos/`: vídeos e capas dos próximos posts. Cada arquivo é apagado depois de publicado.

Gerar um episódio: `python3 fabrica/episodio.py roteiros/epNN.json saida.mp4`
(o código importa `cairocffi`, `soundfile`, `numpy`, `torch`, `chatterbox`, `faster_whisper` e `librosa`; com `TECO_MOTOR=kokoro`, usa `kokoro_onnx` e os arquivos `kokoro-v1.0.onnx` e `voices-v1.0.bin` em `TECO_VOZ_DIR`).
