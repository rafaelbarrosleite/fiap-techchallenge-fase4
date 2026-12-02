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
