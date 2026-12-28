# Teco Papelote: vídeos

Repositório de trabalho do Teco Papelote.

- `fabrica/`: scripts que geram cada episódio (animação 2.5D + voz Kokoro "pm_alex").
- `roteiros/`: roteiro de cada episódio em JSON.
- `videos/`: vídeos e capas dos próximos posts. Cada arquivo é apagado depois de publicado.

Gerar um episódio: `python3 fabrica/episodio.py roteiros/epNN.json saida.mp4`
(precisa de `pip install cairocffi kokoro-onnx soundfile` e dos arquivos `kokoro-v1.0.onnx` e `voices-v1.0.bin` em `TECO_VOZ_DIR`).
