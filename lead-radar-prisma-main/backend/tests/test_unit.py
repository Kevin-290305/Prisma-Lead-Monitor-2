from datetime import datetime, timezone

from monitor.services.normalizer import normalizar_evento
from monitor.services.primeira_etapa import is_primeira_etapa
from monitor.services.report import mensagem_padrao, relatorio_template
from monitor.utils.horario import dentro_horario_comercial
from monitor.utils.text import dividir_mensagem, formatar_duracao, limpar_markdown_whatsapp, normalizar_numero

TZ = "America/Sao_Paulo"
DIAS_UTEIS = [1, 2, 3, 4, 5]


def sp(y, m, d, h, mi):
    from zoneinfo import ZoneInfo
    return datetime(y, m, d, h, mi, tzinfo=ZoneInfo(TZ))


# ---------- normalização do payload ----------
def test_normaliza_estilo_lead():
    n = normalizar_evento({"event": "lead.created", "id": "L1", "name": "Ana", "phone": "11999990000",
                           "stage": {"id": "S1", "name": "Novo Lead"}, "attendant": {"id": "A1", "name": "Bia"},
                           "createdAt": "2026-01-10T12:00:00Z"})
    assert n["datacrazyId"] == "L1" and n["datacrazyLeadId"] == "L1"
    assert n["nome"] == "Ana" and n["telefone"] == "11999990000"
    assert n["etapaNome"] == "Novo Lead" and n["etapaId"] == "S1"
    assert n["vendedorNome"] == "Bia" and n["vendedorId"] == "A1"
    assert n["evento"] == "criacao"
    assert n["createdAt"] == datetime(2026, 1, 10, 12, tzinfo=timezone.utc)


def test_normaliza_estilo_negocio_so_ids():
    n = normalizar_evento({"id": "B9", "leadId": "L9", "stageId": "S2", "attendantId": "A2", "status": "in_process"})
    assert n["datacrazyId"] == "B9" and n["datacrazyLeadId"] == "L9"
    assert n["etapaId"] == "S2" and n["etapaNome"] is None
    assert n["vendedorId"] == "A2" and n["status"] == "in_process"


def test_normaliza_aninhado_em_data():
    n = normalizar_evento({"type": "business.moved", "data": {"business": {"id": "B5", "leadId": "L5"},
                           "lead": {"id": "L5", "name": "Caio", "rawPhone": "5511988887777"},
                           "stageName": "Qualificação", "owner": {"name": "Duda"}}})
    assert n["datacrazyId"] == "B5" and n["datacrazyLeadId"] == "L5"
    assert n["nome"] == "Caio" and n["telefone"] == "5511988887777"
    assert n["etapaNome"] == "Qualificação" and n["vendedorNome"] == "Duda"
    assert n["evento"] == "movimentacao"


def test_normaliza_exclusao_e_sem_id():
    assert normalizar_evento({"event": "lead.deleted", "id": "X"})["evento"] == "exclusao"
    assert normalizar_evento({"name": "sem id"})["datacrazyId"] is None


# ---------- horário comercial ----------
def test_horario_limites_inclusivos():
    assert dentro_horario_comercial(sp(2026, 1, 12, 8, 0), True, "08:00", "19:00", DIAS_UTEIS, TZ)
    assert dentro_horario_comercial(sp(2026, 1, 12, 19, 0), True, "08:00", "19:00", DIAS_UTEIS, TZ)
    assert not dentro_horario_comercial(sp(2026, 1, 12, 7, 59), True, "08:00", "19:00", DIAS_UTEIS, TZ)
    assert not dentro_horario_comercial(sp(2026, 1, 12, 19, 1), True, "08:00", "19:00", DIAS_UTEIS, TZ)


def test_horario_fim_de_semana_e_desativado():
    sabado, domingo = sp(2026, 1, 10, 10, 0), sp(2026, 1, 11, 10, 0)
    assert not dentro_horario_comercial(sabado, True, "08:00", "19:00", DIAS_UTEIS, TZ)
    assert not dentro_horario_comercial(domingo, True, "08:00", "19:00", DIAS_UTEIS, TZ)
    assert dentro_horario_comercial(domingo, True, "08:00", "19:00", [0], TZ)
    assert dentro_horario_comercial(domingo, False, "08:00", "19:00", DIAS_UTEIS, TZ)


def test_horario_converte_utc_para_sao_paulo():
    utc_10h = datetime(2026, 1, 12, 10, 30, tzinfo=timezone.utc)  # 07:30 em SP
    assert not dentro_horario_comercial(utc_10h, True, "08:00", "19:00", DIAS_UTEIS, TZ)


# ---------- regra da primeira etapa ----------
def test_primeira_etapa_por_id_e_nome():
    assert is_primeira_etapa("S1", None, None, ["S1"], [], False, [])
    assert is_primeira_etapa(None, "NOVO LEAD", None, [], ["Novo Lead"], False, [])
    assert is_primeira_etapa(None, "Atenção", None, [], ["atencao"], False, [])
    assert not is_primeira_etapa("S2", "Qualificação", None, ["S1"], ["Novo Lead"], False, [])


def test_primeira_etapa_indice_zero():
    info = {"index": 0, "pipelineId": "P1"}
    assert is_primeira_etapa("S7", "Entrada", info, [], [], True, [])
    assert not is_primeira_etapa("S7", "Entrada", info, [], [], False, [])
    assert is_primeira_etapa("S7", "Entrada", info, [], [], True, ["P1"])
    assert not is_primeira_etapa("S7", "Entrada", info, [], [], True, ["P2"])
    assert not is_primeira_etapa("S8", "Proposta", {"index": 2, "pipelineId": "P1"}, [], [], True, [])


# ---------- relatório ----------
def _dados(criticos=0, novos=0, avancos=0):
    leads = [{"nome": f"Lead {i}", "telefone": f"1199999{i:04d}", "tempoFmt": "45 min", "vendedor": "Bia",
              "minutosParado": 45} for i in range(criticos)]
    return {"geradoEm": "12/01/2026 10:30", "janelaMinutos": 30, "limiteAtrasoMinutos": 30,
            "criticos": {"total": criticos, "omitidos": 0, "leads": leads,
                         "porVendedor": [{"vendedor": "Bia", "total": criticos, "maisAntigoFmt": "45 min",
                                          "maisAntigoMin": 45}] if criticos else []},
            "novos": {"total": novos, "omitidos": 0, "leads": [],
                      "porVendedor": [{"vendedor": "Caio", "total": novos, "maisAntigoFmt": "5 min",
                                       "maisAntigoMin": 5}] if novos else []},
            "avancos": {"total": avancos}}


def test_fallback_template_tem_todas_as_secoes():
    t = relatorio_template(_dados(criticos=8, novos=3, avancos=2))
    for trecho in ("🚨", "🆕", "✅", "🎯", "Lead 0", "+3 leads não listados", "Bia: 8", "Avanços no funil: 2"):
        assert trecho in t
    assert "**" not in t and "#" not in t


def test_mensagem_padrao():
    assert "Avanços" not in mensagem_padrao(_dados())
    assert "Avanços no funil: 4" in mensagem_padrao(_dados(avancos=4))


def test_limpeza_markdown():
    t = limpar_markdown_whatsapp("# Título\n**forte** e [link](https://x.com)")
    assert t == "*Título*\n*forte* e link"


# ---------- divisão de mensagens e utilitários ----------
def test_divisao_mensagens_por_linha():
    texto = "\n".join(f"linha {i} " + "x" * 90 for i in range(100))
    partes = dividir_mensagem(texto, 3500)
    assert len(partes) > 1
    assert all(len(p) <= 3500 for p in partes)
    assert "\n".join(partes) == texto


def test_mensagem_curta_nao_divide():
    assert dividir_mensagem("oi", 3500) == ["oi"]


def test_normaliza_numero_e_duracao():
    assert normalizar_numero("(11) 99999-8888") == "5511999998888"
    assert normalizar_numero("5511999998888") == "5511999998888"
    assert formatar_duracao(45) == "45 min"
    assert formatar_duracao(80) == "1h20"
    assert formatar_duracao(1500) == "1d 1h"
