# Padrão semanal do formato cinema

Este arquivo é para outra IA seguir sozinha. Frases curtas. Siga na ordem.

## 1. A semana

- Cada semana tem 7 posts: 6 episódios normais do Teco + 1 episódio cinema.
- O cinema sai na quarta-feira, às 17:56 (fuso America/Manaus).
- Antes de produzir, consulte o Metricool. Se a quarta da semana já tiver post agendado, não produza cinema nessa semana.
- A numeração continua a do último episódio em `HISTORICO.md`. Não repita tema que já está lá.

## 2. O que é um episódio cinema

- Tema: golpe ou cobrança.
- O Teco não aparece na tela.
- Personagens próprios, com nomes incomuns e fictícios.
- Uma advogada fictícia explica em termos gerais. Ela não orienta caso concreto.
- No fim, um cartão com este aviso, exatamente assim:
  "Personagens e nomes fictícios. Conteúdo informativo, não é orientação para caso concreto. Vídeo feito com IA."

## 3. Sem texto legível gerado pela IA

- Tela de celular: nós desenhamos. Use a chave `tela_celular` do JSON (gerada por `tela_celular.py`).
- Monitor ou tela que o Veo gerar: fica desfocado. Use `correcoes_clipes`.
- Legenda falsa que o Veo escrever: também é desfocada com `correcoes_clipes`.
- Nos prompts, sempre: "No on-screen text, no subtitles" e "no readable text".

## 4. Requisito antes de começar

- O Chrome do João precisa estar aberto no Mac, com a extensão Claude conectada (Claude in Chrome).
- Sem isso: mande ao João o roteiro e os prompts das 7 cenas. Peça para ele abrir o Chrome. Pare aí.

## 5. Fluxo, passo a passo

1. **Roteiro.** 7 cenas de 8 s. Cada fala com até 18 palavras. Números por extenso na fala (ex.: "dois mil e trezentos"). Salve em `roteiros/epNN.json` no esquema da seção 7.
2. **Fotos de referência.** Gere uma foto de cada personagem no Gemini (app do João: https://gemini.google.com). Baixe em `roteiros/epNN_refs/ref_<nome>.jpg`.
3. **Google Flow.** Abra https://flow.google.com e crie um projeto novo para o episódio.
   - Envie as fotos de referência.
   - O aviso "Direitos de uso desta imagem" só o João pode aceitar. Peça a ele.
   - Gere cada cena pelo agente do Flow, com Veo 3.1 Lite. Cada cena custa 10 créditos (70 por episódio).
   - Aprove cada geração.
   - O João tem cerca de 210 créditos por mês. O limite renova no dia 1. Confira o saldo antes.
   - Se o Flow falhar no áudio, o crédito volta. Refaça com a fala levemente reescrita.
4. **Baixar e conferir.** Baixe cada cena em 720p, como `c1.mp4` a `c7.mp4`, na pasta de `clipes_dir`.
   - Confira rosto e roupa de cada personagem. Se mudou, regenere a cena.
   - Confira as falas com o Whisper. Anote o início e o fim de cada fala em `falas`.
5. **Montar.** Na raiz do repositório:
   `python3 fabrica/cinema/montar.py roteiros/epNN.json --saida videos/epNN.mp4`
   Use sempre `--saida`. Leva cerca de 1 min 35 s.
6. **Capa.** Crie `videos/epNN-capa.png`: um quadro do vídeo com o rosto de um personagem e 2 linhas de texto no terço de cima.
7. **Aprovação.** Mostre vídeo e capa ao João. Só agende no Metricool depois do ok dele.

## 6. Regras que não mudam

- Base legal só entra se for conferida em fonte oficial, e em vigor, nesta execução. Sem conferir, não cite artigo nem lei.
- Não gastar dinheiro. Só os créditos do plano que o João já tem.
- Nunca apagar, repostar ou duplicar episódio publicado.
- O Teco nunca aparece como advogado.
- Nada de empresa real, pessoa real ou dado pessoal no vídeo, no JSON ou nos arquivos.

## 7. Esquema do JSON cinema

Modelo: `roteiros/ep35.json`. Chaves de primeiro nível:

- `ep`: número do episódio.
- `titulo`: título em maiúsculas.
- `formato`: sempre `"cinema"`.
- `data`: data e hora do post, `"AAAA-MM-DD HH:MM"` (fuso America/Manaus).
- `clipes_dir`: pasta onde estão `c1.mp4` a `c7.mp4` baixados do Flow.
- `saida`: nome padrão do MP4 (relativo à pasta do JSON); `--saida` tem prioridade.
- `video`: largura, altura, fps, duração do clipe, qualidade (crf, preset), áudio e `loudnorm`.
- `cores`: cores nomeadas em RGB (amarelo, vermelho, branco), usadas por nome nas legendas.
- `fonte`: caminho do arquivo da fonte (Montserrat).
- `estilo_veo`: frase de estilo que abre todo prompt de cena.
- `cenas`: lista das 7 cenas, cada uma com `n`, `arquivo`, `duracao`, `descricao` e `prompt` (prompt em inglês, fala em português).
- `personagens`: lista com `nome`, `papel` e `ref` (caminho da foto de referência).
- `falas`: cada fala com `cena`, `quem`, `texto`, `inicio`, `fim` (em segundos, conferidos no Whisper) e `obs` opcional.
- `legenda_estilo`: tamanho, peso, posição `y`, largura máxima, espaço entre linhas e contorno das legendas.
- `legendas`: blocos com `clipe`, `inicio`, `fim` e `linhas` (`texto` + `cor`). Aqui números podem ir em algarismos.
- `tela_celular`: tela de conversa desenhada por nós (clipe, duração do insert, zoom, contato, status, balões com linhas e hora).
- `correcoes_clipes`: desfoques por clipe. `tipo` é `desfocar_mascara` (com `mascara`, `ate_s`) ou `desfocar_faixa` (com `crop`, `desde_s`); sempre com `boxblur` e `motivo`.
- `selo`: tarja com a base legal na tela (texto, início, fim, posição, fundo). Só com lei conferida.
- `cartao_final`: cartão do fim (duração, fade, fundo, frases e `aviso_linhas`).
- `aviso_final`: o aviso exato da seção 2, em uma linha.
- `base_legal`: fonte oficial conferida (com link) do que a advogada diz.

## 8. Checklist da tarefa "Produção semanal Teco"

- [ ] Ler `HISTORICO.md` e pegar o próximo número e um tema novo.
- [ ] Ver no Metricool se a quarta já tem post. Se tiver, pular o cinema da semana.
- [ ] Conferir se o Chrome do João está conectado. Se não, mandar roteiro + prompts e parar.
- [ ] Escrever `roteiros/epNN.json` (7 cenas, falas de até 18 palavras, números por extenso).
- [ ] Conferir a base legal em fonte oficial nesta execução. Sem conferir, tirar `selo` e citação.
- [ ] Gerar fotos no Gemini e baixar em `roteiros/epNN_refs/`.
- [ ] Criar projeto novo no Flow, pedir ao João o aceite das imagens, gerar 7 cenas (70 créditos).
- [ ] Baixar em 720p, conferir rosto, roupa e falas (Whisper). Regenerar o que mudou.
- [ ] Desenhar a tela do celular e configurar desfoques de texto do Veo.
- [ ] Montar com `montar.py` e `--saida videos/epNN.mp4`.
- [ ] Fazer `videos/epNN-capa.png`.
- [ ] Assistir inteiro: sem texto legível da IA, cartão final com o aviso exato.
- [ ] Mostrar ao João. Agendar quarta 17:56 só depois do ok.
- [ ] Acrescentar a linha do episódio em `HISTORICO.md`.
