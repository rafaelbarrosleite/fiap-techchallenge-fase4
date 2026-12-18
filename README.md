# Tech Challenge — Fase 4 — Monitoramento multimodal de pacientes

Projeto da Pós Tech FIAP (IA para Devs, 8IADT). Sistema que monitora pacientes de um hospital fictício combinando **vídeo** (OpenPose e YOLOv8), **áudio e texto** (Azure Speech to Text e Azure Text Analytics) e **detecção de anomalias** em sinais vitais, prescrições e movimentação, gerando alertas para a equipe médica.

> **Uso exclusivamente acadêmico.** Pacientes e prescrições são fictícios. Não é ferramenta clínica.

**Documentos**

- [Relatório técnico](docs/relatorio_tecnico.md) ([PDF](docs/relatorio_tecnico.pdf)): fluxo, modelos, resultados e exemplos
- [Matriz de rastreabilidade](docs/matriz_rastreabilidade.md): cada item do enunciado, com código, teste e evidência
- [Plano de implementação](docs/plano_implementacao.md): decisões e limites de cada etapa

**Estado:** falta analisar 9 das 10 gravações de fisioterapia e publicar o vídeo de demonstração.

## Instalação

Requisitos: Python 3.11 ou 3.12 e [uv](https://docs.astral.sh/uv/).

```bash
git clone git@github.com:rafaelbarrosleite/fiap-techchallenge-fase4.git
cd fiap-techchallenge-fase4
uv sync
uv run pytest
```

## Configuração

```bash
cp .env.example .env
uv run check-env
```

Com `CLOUD_PROVIDER=fake` o projeto roda offline, sem credenciais. Para usar a Azure, crie os recursos **Speech** e **Language** no portal, preencha as chaves no `.env` e mude para `CLOUD_PROVIDER=azure`. O `check-env` informa o que falta, sem exibir as chaves.

No portal Azure:

1. **Criar um recurso** → procure *Speech* → região *Brazil South*, plano gratuito *F0*, se disponível.
2. **Criar um recurso** → procure *Language* (o antigo *Text Analytics*) → mesma região e plano.
3. Em cada um, abra **Chaves e Ponto de Extremidade**. Copie para o `.env` a chave 1 e a região (`brazilsouth`) do Speech, e a chave 1 e o ponto de extremidade do Language.

## Dados

```bash
uv run prepare-data
```

Baixa os pesos do OpenPose e do YOLOv8 (cerca de 216 MB) e os sinais vitais do PhysioNet (cerca de 1 MB), conferindo tamanho e SHA-256, e gera as prescrições e a movimentação sintéticas. Cada arquivo baixado fica registrado em `artifacts/data/manifest.json`. As origens dos dados e o protocolo das gravações próprias de vídeo e áudio estão em [`docs/protocolo_coleta.md`](docs/protocolo_coleta.md).

Sinais vitais: MIMIC-III Waveform Database Matched Subset (PhysioNet), licença ODbL. Moody B, Moody G, Villarroel M, Clifford GD, Silva I. https://doi.org/10.13026/c2294b

## Análise de vídeo

```bash
uv run analyze-video data/raw/video/marcha_obstaculo.mp4
```

Aceita vários arquivos. O exercício vem do nome do arquivo ou de `--exercicio` (`sentar_levantar`, `elevacao_bracos`, `marcha`). Para cada clipe, grava em `artifacts/video/<clipe>/`:

- `relatorio.md` e `relatorio.json`: repetições, amplitude, ritmo e desvios com horário, gravidade e evidência;
- `anotado.mp4` e `quadros/`: esqueleto, objetos, área de caminhada e desvios;
- `medidas.csv` e `medidas.png`: ângulos ao longo do tempo.

O **OpenPose** mede a postura e o **YOLOv8** encontra objetos na área de caminhada e confirma quedas quando a pose falha. Com `--referencia artifacts/video/<clipe_correto>/relatorio.json`, os limites passam a ser relativos à execução correta da mesma pessoa. Os limites ficam em [`configs/video.yaml`](configs/video.yaml).

Em um Apple M4, a análise leva cerca de 0,4 s por quadro a 10 quadros por segundo (uns 2 minutos para um clipe de 30 s). O resultado das redes fica em cache: mudar só os limites não exige processar o vídeo de novo.

## Análise de áudio

```bash
uv run analyze-audio data/raw/audio/consulta_b_dispneia.m4a --provider azure
```

Aceita WAV, outros formatos e vídeos (a conversão usa o `ffmpeg`). Para cada gravação, grava em `artifacts/audio/<áudio>/<provider>/`:

- `relatorio.md` e `relatorio.json`: achados com horário, gravidade e evidência, medidas da voz, sentimento, frases-chave e transcrição;
- `voz.png`: nível, pausas, respirações audíveis, tom e momento dos termos críticos;
- `resposta_azure.json`: a resposta real da Azure, reaproveitada enquanto o áudio for o mesmo (`--refazer` chama de novo). Com ela salva, a análise roda sem chave.

| Etapa | Ferramenta |
|---|---|
| Transcrição com tempo por palavra | Azure Speech to Text |
| Sentimento, frases-chave, entidades e entidades de saúde | Azure AI Language (Text Analytics) |
| Termos críticos, sem contar perguntas do médico e menções negadas | Lista em [`configs/audio.yaml`](configs/audio.yaml) |
| Cansaço e falta de ar na voz | Medidas locais com `librosa`, comparadas com a voz normal da mesma pessoa |

A gravação normal vem de `--referencia` ou, nos arquivos do protocolo, de `consulta_x_normal` na mesma pasta. O provider `fake` **não reconhece fala**: usa o texto conhecido da gravação (protocolo ou um `.txt` com o mesmo nome) e marca o relatório como simulado.

## Detecção de anomalias

```bash
uv run detect-anomalies
```

Analisa sinais vitais, prescrições e movimentação dos 7 pacientes e grava em `artifacts/anomalias/` o `relatorio.md`, os `eventos.csv`, um gráfico por paciente e a `avaliacao.json`.

| Dado | Técnica |
|---|---|
| Sinais vitais (reais, MIMIC-III) | Limite clínico; desvio em relação às horas anteriores do próprio paciente; Isolation Forest para combinações incomuns, treinado com os outros pacientes |
| Prescrições (sintéticas) | Regras: salto de dose, dose acima do limite, suspensão sem redução gradual, duplicidade terapêutica |
| Movimentação (sintética) | Regras: imobilidade prolongada, agitação noturna, saída do leito à noite |

Os detectores usam só dados do passado, como num monitoramento em tempo real, e cada evento registra quando o aviso seria possível. Os limites ficam em [`configs/anomalias.yaml`](configs/anomalias.yaml).

## Monitoramento e alertas

```bash
uv run monitor
```

Reproduz a internação minuto a minuto, junta vídeo, áudio, sinais vitais, prescrições e movimentação e emite os alertas. O relatório fica em `artifacts/alertas/` e cada ação em `logs/alertas.jsonl`.

Para acompanhar um caso em ritmo acelerado, com a equipe respondendo em 5 minutos:

```bash
uv run monitor --pacientes P06 --de "2026-11-03 14:00" --ate "2026-11-03 14:40" --velocidade 600 --responder-em 5
```

Como um alerta é decidido:

1. Cada fonte contribui com o seu evento mais grave ainda válido, e o risco do paciente é a soma.
2. Algumas combinações entre fontes geram alerta crítico, como falta de ar na consulta com saturação baixa no monitor.
3. Repetições do mesmo motivo são agrupadas para não cansar a equipe.
4. O alerta traz evidências, conduta sugerida e destinatários. Um crítico sem resposta em 10 minutos é repassado ao plantão.

Pesos, combinações, condutas e o cenário que liga as gravações aos pacientes ficam em [`configs/fusao.yaml`](configs/fusao.yaml). O envio é simulado: nenhuma mensagem sai do computador.

## Painel da equipe médica

```bash
uv run streamlit run src/monitoramento/app/ui.py
```

Abre em `http://localhost:8501`, acessível só neste computador.

| Página | O que mostra |
|---|---|
| Alertas ao vivo | Risco de cada paciente, alertas pendentes com evidências e conduta, sinais das últimas 6 horas |
| Vídeo | Vídeo anotado, desvios e medidas do exercício |
| Áudio | Gravação, transcrição com termos críticos, sentimento e medidas da voz |
| Sinais e prescrições | Internação completa, com os eventos marcados e a avaliação dos detectores |
| Relatório do paciente | Risco, alertas, respostas e linha do tempo até o instante da simulação, com download |

Para demonstrar: em **Ponto de partida**, escolha um alerta crítico e clique em **Recomeçar daqui**. Depois clique em **Iniciar**. A simulação começa 10 minutos antes e pausa quando o alerta aparece. Escreva o que foi feito e clique em **Atender**.

O painel lê as análises já gravadas em `artifacts/`; rode antes `prepare-data`, `analyze-video` e `analyze-audio`. Cada ação fica em `logs/alertas_painel.jsonl`.

## Avaliação

```bash
uv run detect-anomalies
uv run evaluate
```

O segundo comando junta tudo em [`artifacts/avaliacao/relatorio.md`](artifacts/avaliacao/relatorio.md):

| Parte | Como é medida |
|---|---|
| Transcrição (Azure) | Palavras erradas em relação ao texto lido nas gravações |
| Voz e termos críticos | Gabarito das gravações e frases novas, separadas em ajuste e teste |
| Vídeo | Desvios encontrados contra os esperados em cada gravação |
| Anomalias | Alterações artificiais em sinais reais e novas internações sintéticas |
| Alertas | Casos de ponta a ponta, com controles que não podem gerar alerta crítico |

Gravações que ainda não foram analisadas aparecem como pendentes no relatório.

## Relatório em PDF

```bash
uv run python scripts/build_report_pdf.py
```

Usa o Google Chrome instalado no macOS e precisa de internet para desenhar o diagrama. Os testes conferem se os principais números do relatório batem com os resultados em `artifacts/`.
