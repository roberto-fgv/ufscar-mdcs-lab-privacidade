"""Testes automatizados do pacote privacidade_lab (UFSCar / MDCS, Tema 7)."""

from pathlib import Path

import pandas as pd
import pytest

from privacidade_lab import (
    DocumentoGovernado,
    OrcamentoPrivacidade,
    RepositorioRAGGovernado,
    aplicar_supressao_k,
    auditar_l_diversidade,
    calcular_k_anonimato,
    consulta_contagem_laplace,
    demonstrar_fragilidade_hash_cpf,
    generalizar_cep,
    generalizar_idade_faixa,
    resumo_risco_reidentificacao,
    simular_tradeoff_epsilon,
)

DADOS_DIR = Path(__file__).resolve().parents[1] / "dados"


def test_microtabela_sorocaba_k_anonimato_e_homogeneidade() -> None:
    df = pd.read_csv(DADOS_DIR / "microtabela_sorocaba_sintetica.csv")
    assert calcular_k_anonimato(df, ["cep", "idade", "sexo"]) == 1

    df["cep_gen"] = generalizar_cep(df["cep"], digitos_visiveis=4)
    df["faixa_idade"] = generalizar_idade_faixa(df["idade"])
    assert calcular_k_anonimato(df, ["cep_gen", "faixa_idade", "sexo"]) == 1

    df_mit, rel = aplicar_supressao_k(df, ["cep_gen", "faixa_idade", "sexo"], k_alvo=3)
    assert rel["k_atingido"] == 3
    assert rel["n_suprimidos"] == 1

    auditoria = auditar_l_diversidade(df_mit, ["cep_gen", "faixa_idade", "sexo"], "diagnostico")
    vulneraveis = auditoria[auditoria["vulneravel_homogeneidade"]]
    assert len(vulneraveis) == 1
    assert vulneraveis.iloc[0]["valor_dominante"] == "HIV+"


def test_tic_domicilios_2025_diagnostico_e_mitigacao() -> None:
    df = pd.read_csv(DADOS_DIR / "tic_domicilios_2025_recorte_lab.csv")
    assert len(df) == 24535

    risco_bruto = resumo_risco_reidentificacao(
        df, ["uf", "area", "sexo", "idade", "raca_cor", "escolaridade_detalhada_cod"]
    )
    assert risco_bruto["k_minimo"] == 1
    assert risco_bruto["pct_unicos_k1"] > 60.0

    _, rel_mit = aplicar_supressao_k(
        df, ["regiao", "area", "sexo", "faixa_etaria", "escolaridade_agrupada"], k_alvo=5
    )
    assert rel_mit["k_atingido"] >= 5
    assert rel_mit["pct_retencao_utilidade"] > 98.0


def test_hash_cpf_reversivel() -> None:
    res = demonstrar_fragilidade_hash_cpf(prefixo_7_digitos="1234567", alvo_sufixo_2_digitos=42)
    assert res["reversao_bem_sucedida"] is True
    assert res["cpf_recuperado_por_ataque"] == res["cpf_ficticio_original"]


def test_privacidade_diferencial_e_orcamento() -> None:
    est = consulta_contagem_laplace(9429, epsilon=1.0, seed=123)
    assert est > 0

    orc = OrcamentoPrivacidade(epsilon_maximo=1.0)
    orc.executar_contagem("c1", 9429, epsilon_consulta=0.6, seed=1)
    assert orc.epsilon_restante == pytest.approx(0.4)
    with pytest.raises(RuntimeError):
        orc.executar_contagem("c2", 5408, epsilon_consulta=0.5, seed=2)

    sim = simular_tradeoff_epsilon(9429, epsilons=(0.1, 1.0, 5.0), n_repeticoes=200, seed=42)
    assert sim.iloc[0]["erro_absoluto_medio"] > sim.iloc[2]["erro_absoluto_medio"]


def test_rag_governado_controle_acesso_e_expurgo() -> None:
    repo = RepositorioRAGGovernado()
    repo.ingerir(
        DocumentoGovernado(
            doc_id="doc_pub",
            titular_id="instituicao",
            texto="Política pública de privacidade e proteção de dados na UFSCar",
            nivel_acesso="publico",
            base_legal_lgpd="Art. 7º, III (políticas públicas)",
            proveniencia="Portal Institucional",
        )
    )
    repo.ingerir(
        DocumentoGovernado(
            doc_id="doc_maria",
            titular_id="maria_001",
            texto="Prontuário médico restrito de Maria Silva com diagnóstico de hipertensão",
            nivel_acesso="restrito_saude",
            base_legal_lgpd="Art. 11, II, f (tutela da saúde)",
            proveniencia="Clínica Escola",
        )
    )

    # Sem permissão restrita, prontuário não pode vazar
    res_aluno = repo.buscar("diagnóstico hipertensão Maria", perfis_autorizados={"publico"})
    assert all(r["doc_id"] != "doc_maria" for r in res_aluno)

    # Exclusão incompleta deixa rastro fantasma no índice vetorial
    repo.excluir_apenas_documento_inseguro("maria_001")
    res_fantasma = repo.buscar(
        "diagnóstico hipertensão Maria", perfis_autorizados={"publico", "restrito_saude"}
    )
    assert any(r["doc_id"] == "doc_maria" for r in res_fantasma)

    # Expurgo sincronizado elimina o rastro vetorial (Art. 18 LGPD)
    expurgo = repo.expurgar_sincronizado_lgpd("maria_001")
    assert expurgo["embeddings_removidos"] == 1
    res_pos_expurgo = repo.buscar(
        "diagnóstico hipertensão Maria", perfis_autorizados={"publico", "restrito_saude"}
    )
    assert all(r["doc_id"] != "doc_maria" for r in res_pos_expurgo)
