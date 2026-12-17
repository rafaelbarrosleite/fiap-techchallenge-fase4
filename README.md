# Tech Challenge — Fase 4 — Monitoramento multimodal de pacientes

Projeto da Pós Tech FIAP (IA para Devs, 8IADT). Sistema que monitora pacientes de um hospital fictício combinando **vídeo** (OpenPose e YOLOv8), **áudio e texto** (Azure Speech to Text e Azure Text Analytics) e **detecção de anomalias** em sinais vitais, prescrições e movimentação, gerando alertas para a equipe médica.

> **Uso exclusivamente acadêmico.** Pacientes e prescrições são fictícios. Não é ferramenta clínica.

**Estado:** em construção. O plano completo está em [`docs/plano_implementacao.md`](docs/plano_implementacao.md).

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
