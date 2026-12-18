"""Painel da equipe médica em Streamlit (M6).

    uv run streamlit run src/monitoramento/app/ui.py

Usa o mesmo monitor da linha de comando. Vídeo e áudio mostram análises já feitas por
`analyze-video` e `analyze-audio`; nada é enviado à Azure a partir daqui.
"""

from __future__ import annotations

import html
import json
import re
import time
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from monitoramento.anomaly import detect, vitals
from monitoramento.app.live import ANTES, ORIGENS, Sessao, casos_criticos, relatorio_paciente, situacao
from monitoramento.audio.report import SENTIMENTOS
from monitoramento.config import load_settings
from monitoramento.fusion.alerts import Alerta, gravador
from monitoramento.fusion.events import Evento
from monitoramento.fusion.sources import AUDIO, VIDEO, ler_yaml, reunir
from monitoramento.stream.monitor import ROTULO_NIVEL, periodo, pontos, rotulos
from monitoramento.video.report import EXERCICIOS

PAGINAS = ["Alertas ao vivo", "Vídeo", "Áudio", "Sinais e prescrições", "Relatório do paciente"]
# Cor nunca vai sozinha: todo estado tem ícone e texto.
ICONE_NIVEL = {"critico": "🔴", "alto": "🟠", "moderado": "🟡", "baixo": "🟢"}
ICONE_PRIORIDADE = {"critica": "🔴 Crítico", "alta": "🟠 Alto", "media": "🟡 Médio", "baixa": "⚪ Técnico"}
ICONE_GRAVIDADE = {"alta": "🟠 Alta", "media": "🟡 Média", "baixa": "⚪ Baixa"}
AZUL = "#257de0"
CORES = {"alta": "#dc3c3d", "media": "#fbb315", "baixa": "#8a8a8a"}
VELOCIDADES = {"1 min por segundo": 1, "2 min por segundo": 2, "5 min por segundo": 5, "15 min por segundo": 15}
JANELA = pd.Timedelta(hours=6)
MAX_PENDENTES = 6
MEDIDAS_VOZ = {"taxa_fala": "Ritmo da fala (palavras/min)", "palavras_por_grupo": "Palavras entre pausas",
               "proporcao_pausas": "Fração do tempo em pausa", "respiracoes_por_min": "Respirações audíveis por minuto",
               "variacao_tom_st": "Variação do tom (semitons)"}

st.set_page_config(page_title="Monitoramento multimodal", page_icon="🩺", layout="wide")


# --- dados ------------------------------------------------------------------------------

def versao() -> float:
    """Muda quando uma análise ou configuração é refeita, para o painel não mostrar dados antigos."""
    arquivos = [*Path("configs").glob("*.yaml"), *VIDEO.glob("*/relatorio.json"), *AUDIO.glob("*/*/relatorio.json"),
                detect.SINAIS, *detect.SINTETICOS.glob("*.csv")]
    return max(p.stat().st_mtime for p in arquivos if p.exists()) + len(arquivos)


@st.cache_resource(show_spinner="Analisando a internação...", max_entries=1)
def carregar(_versao: float) -> dict:
    cfg, anomalias, nomes = ler_yaml("configs/fusao.yaml"), ler_yaml("configs/anomalias.yaml"), rotulos()
    sinais, prescricoes, movimentacao = detect.carregar()
    eventos, faltam = reunir(cfg)
    inicio, fim = periodo()
    return {"cfg": cfg, "cfg_sinais": anomalias["sinais_vitais"], "rotulos": nomes, "eventos": eventos, "faltam": faltam,
            "inicio": inicio, "fim": fim, "prescricoes": prescricoes, "movimentacao": movimentacao,
            "sinais": {p: vitals.limpar(g, anomalias["sinais_vitais"]) for p, g in sinais.groupby("paciente_id")},
            "casos": casos_criticos(eventos, cfg, nomes, inicio, fim)}


def iniciar(dados: dict, caso: Alerta) -> None:
    log = load_settings().log_dir / "alertas_painel.jsonl"
    log.unlink(missing_ok=True)  # cada simulação recomeça o registro
    st.session_state.sessao = Sessao(dados["eventos"], dados["cfg"], dados["rotulos"], dados["inicio"], dados["fim"],
                                     caso.momento - ANTES, gravador(log))
    st.session_state.paciente = caso.paciente_id
    st.session_state.tocando = False


# --- componentes ------------------------------------------------------------------------

def grafico_sinal(serie: pd.Series, c: dict, eventos: list[Evento], altura: int = 110) -> alt.Chart:
    """Linha do sinal, limites clínicos e períodos com evento."""
    df = pd.DataFrame({"momento": serie.index, "valor": serie.to_numpy()})
    formato = "%d/%m %H:%M"
    x = alt.X("momento:T", title=None, axis=alt.Axis(format="%H:%M" if len(df) < 1440 else "%d/%m %Hh", tickCount=8))
    y = alt.Y("valor:Q", title=c["unidade"], scale=alt.Scale(zero=False), axis=alt.Axis(tickCount=4))
    camadas = []
    if eventos:
        faixas = pd.DataFrame([{"inicio": max(e.inicio, df["momento"].iloc[0]), "fim": e.fim, "gravidade": e.gravidade,
                                "descricao": e.descricao} for e in eventos])
        camadas.append(alt.Chart(faixas).mark_rect(opacity=0.28).encode(
            x="inicio:T", x2="fim:T",
            color=alt.Color("gravidade:N", scale=alt.Scale(domain=list(CORES), range=list(CORES.values())), legend=None),
            tooltip=[alt.Tooltip("descricao:N", title="Evento"), alt.Tooltip("gravidade:N", title="Gravidade"),
                     alt.Tooltip("inicio:T", title="Início", format=formato)]))
    limites = pd.DataFrame({"valor": [c[k] for k in ("limite_min", "limite_max") if k in c]})
    dentro = limites[limites["valor"].between(df["valor"].min() - 10, df["valor"].max() + 10)]
    if len(dentro):  # um limite distante achataria a curva
        camadas.append(alt.Chart(dentro).mark_rule(strokeDash=[4, 4], color="#8a8a8a").encode(y="valor:Q"))
    linha = alt.Chart(df).mark_line(strokeWidth=2 if len(df) < 1440 else 1, color=AZUL).encode(x=x, y=y)
    perto = alt.selection_point(nearest=True, on="pointerover", fields=["momento"], empty=False)
    ponto = alt.Chart(df.dropna()).mark_point(size=70, filled=True, color=AZUL).encode(
        x=x, y=y, opacity=alt.condition(perto, alt.value(1), alt.value(0)),
        tooltip=[alt.Tooltip("momento:T", title="Horário", format=formato),
                 alt.Tooltip("valor:Q", title=c["nome"], format=".0f")]).add_params(perto)
    return alt.layer(*camadas, linha, ponto).properties(height=altura)


def graficos_sinais(limpo: pd.DataFrame, eventos: list[Evento], cfg: dict, chave: str, altura: int = 110) -> None:
    if limpo.empty or limpo.isna().all(axis=None):
        st.info("Ainda não há leituras deste paciente neste horário.")
        return
    for s, c in cfg["sinais"].items():
        limites = " e ".join(str(c[k]) for k in ("limite_min", "limite_max") if k in c)
        st.caption(f"**{c['nome']}** ({c['unidade']}) · alerta além de {limites}")
        if limpo[s].isna().all():
            st.caption("Sem leitura no período.")
            continue
        meus = [e for e in eventos if e.tipo in (c.get("abaixo"), c.get("acima")) and e.fim >= limpo.index[0]]
        st.altair_chart(grafico_sinal(limpo[s], c, meus, altura), width="stretch", key=f"{chave}_{s}")


def tabela_eventos(eventos: list[Evento], nomes: dict) -> None:
    st.dataframe(pd.DataFrame([{"Início": e.inicio, "Evento": nomes.get(e.tipo, e.tipo), "Gravidade": ICONE_GRAVIDADE[e.gravidade],
                                "Evidência": e.descricao} for e in eventos]), hide_index=True, width="stretch",
                 column_config={"Início": st.column_config.DatetimeColumn(format="DD/MM HH:mm"),
                                "Evidência": st.column_config.TextColumn(width="large")})


def cartao_paciente(sessao: Sessao, dados: dict, p: str) -> None:
    r = sessao.risco(p)
    ultimos = dados["sinais"][p].loc[:sessao.momento].tail(5)  # leitura mais recente dos últimos 5 minutos
    recente = len(ultimos) and ultimos.index[-1] >= sessao.momento - pd.Timedelta(minutes=5)

    def ler(s: str) -> str:
        v = ultimos[s].dropna() if recente else []
        return f"{v.iloc[-1]:.0f}" if len(v) else "–"

    with st.container(border=True):
        st.markdown(f"**{p}**  \n{ICONE_NIVEL[r.nivel]} {ROTULO_NIVEL[r.nivel].capitalize()}")
        st.caption(f"Risco {pontos(r.pontos)}  \nFC {ler('fc')} · PA {ler('pas')}  \nSpO2 {ler('spo2')} · FR {ler('fr')}")


def responder(id_alerta: str) -> None:
    s: Sessao = st.session_state.sessao
    s.monitor.reconhecer(id_alerta, s.momento, st.session_state.get("responsavel", "").strip() or "Equipe",
                         st.session_state.get(f"nota_{id_alerta}", "").strip())


def evidencia(e: str) -> str:
    return re.sub(r"\[(\w+)\]", lambda m: f"· *{ORIGENS.get(m.group(1), m.group(1))}* ·", e, count=1)


def cartao_alerta(a: Alerta) -> None:
    with st.container(border=True):
        st.markdown(f"**{ICONE_PRIORIDADE[a.prioridade]} · {a.paciente_id} · {a.titulo}**")
        st.caption(f"{a.momento:%d/%m %H:%M} · {a.id} · risco {pontos(a.risco)} · para {', '.join(a.destinatarios)}")
        if a.estado == "reconhecido":
            st.markdown(f"✅ {situacao(a).capitalize()}")
            return
        if a.estado == "escalado":
            st.markdown(f"⏫ {situacao(a).capitalize()}")
        st.markdown("\n".join(f"- {evidencia(e)}" for e in a.evidencias[:3]))
        if len(a.evidencias) > 3:
            with st.expander(f"Mais {len(a.evidencias) - 3} evidências"):
                st.markdown("\n".join(f"- {evidencia(e)}" for e in a.evidencias[3:]))
        st.markdown(f"**Conduta sugerida:** {a.conduta}")
        nota, botao = st.columns([3, 1], vertical_alignment="bottom")
        nota.text_input("O que foi feito (opcional)", key=f"nota_{a.id}")
        botao.button("Atender", key=f"atender_{a.id}", type="primary" if a.prioridade == "critica" else "secondary",
                     on_click=responder, args=(a.id,), width="stretch")


# --- páginas ----------------------------------------------------------------------------

def mudar_ritmo() -> None:
    st.session_state.tocando = not st.session_state.tocando
    st.session_state.mudou_ritmo = True


def pagina_ao_vivo(dados: dict) -> None:
    if st.session_state.pop("mudou_ritmo", False):
        st.rerun()  # o intervalo de atualização só é registrado quando a página inteira roda
    sessao: Sessao = st.session_state.sessao
    if st.session_state.tocando and time.monotonic() - st.session_state.get("ultimo_passo", 0) >= 0.9:
        st.session_state.ultimo_passo = time.monotonic()
        novos = sessao.avancar(VELOCIDADES[st.session_state.velocidade], st.session_state.pausar)
        if sessao.terminou or (st.session_state.pausar and any(a.prioridade == "critica" for a in novos)):
            st.session_state.tocando = False
            st.rerun()

    relogio, tocar, passo = st.columns([4, 1, 1], vertical_alignment="center")
    estado = "fim da internação" if sessao.terminou else "ao vivo (simulado)" if st.session_state.tocando else "pausado"
    relogio.markdown(f"### 🕒 {sessao.momento:%d/%m %H:%M} · {estado}")
    tocar.button("⏸ Pausar" if st.session_state.tocando else "▶ Iniciar", key="tocar", on_click=mudar_ritmo, type="primary",
                 disabled=sessao.terminou, width="stretch")
    passo.button("+10 min", key="passo", on_click=sessao.avancar, args=(10, st.session_state.pausar),
                 disabled=st.session_state.tocando or sessao.terminou, width="stretch")

    for col, p in zip(st.columns(len(dados["sinais"])), dados["sinais"], strict=True):
        with col:
            cartao_paciente(sessao, dados, p)

    esquerda, direita = st.columns([3, 2], gap="large")
    with esquerda:
        pendentes, atendidos = sessao.alertas(pendentes=True), sessao.alertas(pendentes=False)
        st.subheader(f"Alertas pendentes ({len(pendentes)})")
        if not pendentes:
            st.info("Nenhum alerta pendente desde o início desta simulação.")
        for a in pendentes[:MAX_PENDENTES]:
            cartao_alerta(a)
        if len(pendentes) > MAX_PENDENTES:
            st.caption(f"Mais {len(pendentes) - MAX_PENDENTES} alertas menos urgentes aparecem ao atender os de cima.")
        if atendidos:
            st.subheader(f"Atendidos ({len(atendidos)})")
            for a in atendidos[:5]:
                cartao_alerta(a)
    with direita:
        p = st.session_state.paciente
        st.subheader(f"{p}: últimas 6 horas")
        limpo = dados["sinais"][p].loc[sessao.momento - JANELA:sessao.momento]
        graficos_sinais(limpo, sessao.ocorridos(p), dados["cfg_sinais"], "vivo", 90)


def pagina_video(dados: dict) -> None:
    st.header("Vídeo de fisioterapia")
    st.caption("Postura com OpenPose e objetos com YOLOv8. Processamento local: o vídeo não sai do computador.")
    prontos = sorted(p.parent for p in VIDEO.glob("*/relatorio.json"))
    faltam = [i["video"] for i in dados["cfg"]["cenario"] if i.get("video") in dados["faltam"]]
    if faltam:
        with st.expander(f"Gravações previstas e ainda não analisadas ({len(faltam)})"):
            st.markdown("\n".join(f"- `{n}`" for n in faltam))
    if not prontos:
        st.info("Nenhum vídeo analisado. Rode `uv run analyze-video`.")
        return
    pasta = st.selectbox("Gravação", prontos, format_func=lambda p: p.name, key="video")
    rel = json.loads((pasta / "relatorio.json").read_text(encoding="utf-8"))
    r = rel["resumo"]
    esquerda, direita = st.columns([2, 3], gap="large")
    with esquerda:
        if (pasta / "anotado.mp4").exists():
            st.video(str(pasta / "anotado.mp4"))
        else:
            st.info("Vídeo anotado não disponível neste computador.")
    with direita:
        a, b, c = st.columns(3)
        a.metric("Exercício", EXERCICIOS.get(rel["exercicio"], rel["exercicio"]))
        b.metric("Duração", f"{r['duracao_s']:.0f} s")
        c.metric("Quadros com postura", f"{100 * r['quadros_com_pose']:.0f}%")
        st.subheader("Desvios encontrados")
        if rel["desvios"]:
            st.dataframe(pd.DataFrame([{"Início (s)": d["inicio_s"], "Desvio": dados["rotulos"].get(d["tipo"], d["tipo"]),
                                        "Gravidade": ICONE_GRAVIDADE[d["gravidade"]], "Evidência": d["descricao"]}
                                       for d in rel["desvios"]]), hide_index=True, width="stretch")
        else:
            st.success("Nenhum desvio: exercício dentro do esperado.", icon="✅")
        if (pasta / "medidas.png").exists():
            st.image(str(pasta / "medidas.png"), caption="Medidas ao longo do vídeo")
    mostrar_relatorio(pasta / "relatorio.md")


def destacar(texto: str, trechos: list[str]) -> str:
    """Texto seguro para HTML, com os termos críticos marcados."""
    seguro = html.escape(texto)
    if trechos:
        padrao = "|".join(re.escape(html.escape(t)) for t in sorted(set(trechos), key=len, reverse=True))
        seguro = re.sub(padrao, lambda m: f"<mark>{m.group()}</mark>", seguro, flags=re.IGNORECASE)
    return seguro


def termos_citados(achados: list[dict]) -> list[str]:
    return [m.group(1) for a in achados if (m := re.match(r"“([^”]+)” em:", a["descricao"]))]


def mostrar_relatorio(caminho: Path) -> None:
    if caminho.exists():
        st.download_button("Baixar relatório", caminho.read_text(encoding="utf-8"),
                           file_name=f"{caminho.parent.name}_relatorio.md", mime="text/markdown")


def pagina_audio(dados: dict) -> None:
    st.header("Áudio de consulta")
    prontos = {p.parent.parent.name: p.parent for provider in ("fake", "azure")  # a resposta real tem preferência
               for p in sorted(AUDIO.glob(f"*/{provider}/relatorio.json"))}
    if not prontos:
        st.info("Nenhum áudio analisado. Rode `uv run analyze-audio`.")
        return
    nomes = sorted(prontos)
    nome = st.selectbox("Gravação", nomes, index=nomes.index("consulta_b_dispneia") if "consulta_b_dispneia" in nomes else 0,
                        key="audio")
    pasta = prontos[nome]
    rel = json.loads((pasta / "relatorio.json").read_text(encoding="utf-8"))
    if rel["provider"] == "azure":
        st.caption("☁️ Transcrição: Azure Speech to Text. Sentimento, frases-chave e termos de saúde: Azure Text Analytics. "
                   "Voz: análise acústica local.")
    else:
        st.warning("Transcrição e texto simulados, sem uso da Azure.")
    original = Path("data/raw/audio") / rel["audio"]
    if original.exists():
        st.audio(str(original))
    else:
        st.caption("A gravação original não está neste computador.")

    esquerda, direita = st.columns(2, gap="large")
    with esquerda:
        st.subheader("Achados")
        if rel["achados"]:
            for a in rel["achados"]:
                st.markdown(f"{ICONE_GRAVIDADE[a['gravidade']]} · **{dados['rotulos'].get(a['tipo'], a['tipo'])}**: {a['descricao']}")
        else:
            st.success("Nenhum sinal de alerta na voz nem no texto.", icon="✅")
        st.subheader("Transcrição")
        termos = termos_citados(rel["achados"])
        st.markdown("<br>".join(f"<small>{f['inicio_s']:.0f} s</small>&nbsp; {destacar(f['texto'], termos)}"
                                for f in rel["transcricao"]), unsafe_allow_html=True)
    with direita:
        st.subheader("Voz")
        ref = rel["voz_referencia"]
        num = lambda v: "não medido" if v is None else f"{v:.2f}".replace(".", ",")  # noqa: E731
        st.dataframe(pd.DataFrame([{"Medida": n, "Nesta gravação": num(rel["voz"][k]),
                                    **({"Voz normal": num(ref[k])} if ref else {})} for k, n in MEDIDAS_VOZ.items()]),
                     hide_index=True, width="stretch")
        st.image(str(pasta / "voz.png"))
        st.subheader("Texto")
        tx = rel["texto"]
        st.markdown(f"**Sentimento geral:** {SENTIMENTOS.get(tx['sentimento'], tx['sentimento'])}")
        for coluna, (k, n) in zip(st.columns(3), (("positive", "Positivo"), ("neutral", "Neutro"), ("negative", "Negativo")),
                                  strict=True):
            coluna.metric(n, f"{100 * tx['escores'][k]:.0f}%")
        if tx["frases_chave"]:
            st.markdown("**Frases-chave:** " + ", ".join(tx["frases_chave"]))
        if tx["saude"]:
            with st.expander(f"Termos reconhecidos pelo Text Analytics for Health ({len(tx['saude'])})"):
                st.dataframe(pd.DataFrame(tx["saude"])[["texto", "categoria", "confianca"]], hide_index=True, width="stretch")
    mostrar_relatorio(pasta / "relatorio.md")


def pagina_sinais(dados: dict) -> None:
    p, nomes = st.session_state.paciente, dados["rotulos"]
    st.header(f"Sinais, prescrições e movimentação de {p}")
    st.caption("Internação completa. Sinais reais e anônimos do MIMIC-III; prescrições e movimentação sintéticas.")
    eventos = [e for e in dados["eventos"] if e.paciente_id == p]
    sinais, prescricoes, movimentacao, acerto = st.tabs(["Sinais vitais", "Prescrições", "Movimentação", "Avaliação"])
    por_origem = {o: [e for e in eventos if e.origem == o] for o in ORIGENS}
    with sinais:
        graficos_sinais(dados["sinais"][p], por_origem["sinais_vitais"], dados["cfg_sinais"], "todos", 130)
        tabela_eventos(por_origem["sinais_vitais"], nomes)
    with prescricoes:
        for e in por_origem["prescricao"]:
            st.warning(f"**{nomes.get(e.tipo, e.tipo)}** em {e.inicio:%d/%m %H:%M}: {e.descricao}", icon="⚠️")
        df = dados["prescricoes"].query("paciente_id == @p")
        st.dataframe(df[["momento", "medicamento", "acao", "dose", "unidade", "via", "intervalo_h", "dose_diaria"]],
                     hide_index=True, width="stretch",
                     column_config={"momento": st.column_config.DatetimeColumn("Momento", format="DD/MM HH:mm"),
                                    "medicamento": "Medicamento", "acao": "Ação", "dose": "Dose", "unidade": "Unidade",
                                    "via": "Via", "intervalo_h": "Intervalo (h)", "dose_diaria": "Dose diária"})
    with movimentacao:
        df = dados["movimentacao"].query("paciente_id == @p").set_index("momento")["atividade"]
        st.caption("**Atividade** (0 = parado, 1 = muito ativo), a cada 10 minutos")
        st.altair_chart(grafico_sinal(df, {"nome": "Atividade", "unidade": "0 a 1"}, por_origem["movimentacao"], 180),
                        width="stretch", key="movimentacao")
        if por_origem["movimentacao"]:
            tabela_eventos(por_origem["movimentacao"], nomes)
        else:
            st.success("Nenhuma anomalia de movimentação.", icon="✅")
    with acerto:
        caminho = detect.SAIDA / "avaliacao.json"
        if caminho.exists():
            secao = detect.secao_avaliacao(json.loads(caminho.read_text(encoding="utf-8")))
            st.markdown("\n".join(linha.replace("### ", "#### ") for linha in secao if linha != "## Avaliação"))
        else:
            st.info("Rode `uv run detect-anomalies` para gerar a avaliação.")


def pagina_relatorio(dados: dict) -> None:
    texto = relatorio_paciente(st.session_state.sessao, st.session_state.paciente, dados["rotulos"])
    st.download_button("Baixar relatório", texto, file_name=f"relatorio_{st.session_state.paciente}.md", mime="text/markdown")
    st.markdown(texto)


def main() -> None:
    dados = carregar(versao())
    casos: list[Alerta] = dados["casos"]
    if "sessao" not in st.session_state:
        inicial = next((a for a in casos if "insuficiencia_respiratoria" in a.motivos), casos[0])
        iniciar(dados, inicial)
        st.session_state.caso = casos.index(inicial)

    with st.sidebar:
        st.title("🩺 Monitoramento multimodal")
        pagina = st.radio("Página", PAGINAS, key="pagina", label_visibility="collapsed")
        st.selectbox("Paciente", list(dados["sinais"]), key="paciente")
        st.divider()
        st.markdown("**Simulação**")
        st.selectbox("Ponto de partida", range(len(casos)), key="caso",
                     format_func=lambda i: f"{casos[i].paciente_id} · {casos[i].momento:%d/%m %H:%M} · {casos[i].titulo}",
                     help="Começa 10 minutos antes do alerta crítico escolhido.")
        st.button("Recomeçar daqui", on_click=lambda: iniciar(dados, casos[st.session_state.caso]), width="stretch")
        st.selectbox("Velocidade", list(VELOCIDADES), key="velocidade")
        st.toggle("Pausar em alerta crítico", value=True, key="pausar")
        st.text_input("Quem está atendendo", value="Enfermagem", key="responsavel")
        st.caption("Uso acadêmico, sem valor clínico. Consultas e fisioterapia encenadas e ligadas a pacientes anônimos do "
                   "MIMIC-III. Os alertas não são enviados para fora deste computador.")

    if pagina != PAGINAS[0]:
        st.session_state.tocando = False  # o relógio só anda com o painel à vista
    if pagina == PAGINAS[0]:
        st.fragment(pagina_ao_vivo, run_every=1.0 if st.session_state.tocando else None)(dados)
    else:
        dict(zip(PAGINAS[1:], (pagina_video, pagina_audio, pagina_sinais, pagina_relatorio), strict=True))[pagina](dados)


main()
