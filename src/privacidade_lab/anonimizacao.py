"""Ferramentas didáticas de diagnóstico e mitigação de risco de reidentificação.

Implementa verificação de k-anonimato (Sweeney, 2002), auditoria de l-diversidade
(ataque de homogeneidade), generalização e supressão controlada com medição de perda
de utilidade, e demonstração da fragilidade do hashing simples de CPF (pseudonimização,
Art. 13, §4º da LGPD).
"""

from __future__ import annotations

import hashlib
from typing import Iterable, Sequence

import pandas as pd


def calcular_k_anonimato(df: pd.DataFrame, quasi_identifiers: Sequence[str]) -> int:
    """Retorna o valor de k (menor classe de equivalência) para os quasi-identifiers."""
    if df.empty:
        return 0
    classes = df.groupby(list(quasi_identifiers), dropna=False).size()
    return int(classes.min())


def resumo_risco_reidentificacao(
    df: pd.DataFrame,
    quasi_identifiers: Sequence[str],
    limiares: Iterable[int] = (1, 3, 5, 10),
) -> dict[str, float | int]:
    """Calcula métricas de exposição a ataques de ligação sobre uma tabela.

    Retorna total de registros, número de classes de equivalência, valor mínimo k,
    mediana do tamanho das classes e proporção de registros em classes abaixo de
    cada limiar (especialmente registros únicos, k = 1).
    """
    if df.empty:
        raise ValueError("DataFrame vazio: não é possível avaliar risco de reidentificação.")

    n_total = len(df)
    classes = df.groupby(list(quasi_identifiers), dropna=False).size()
    resultado: dict[str, float | int] = {
        "n_registros": n_total,
        "n_classes": int(len(classes)),
        "k_minimo": int(classes.min()),
        "k_mediano": float(classes.median()),
        "registros_unicos_k1": int(classes[classes == 1].sum()),
        "pct_unicos_k1": round(float(classes[classes == 1].sum()) / n_total * 100.0, 2),
    }
    for limiar in limiares:
        if limiar <= 1:
            continue
        em_risco = int(classes[classes < limiar].sum())
        resultado[f"registros_k_menor_{limiar}"] = em_risco
        resultado[f"pct_k_menor_{limiar}"] = round(em_risco / n_total * 100.0, 2)
    return resultado


def auditar_l_diversidade(
    df: pd.DataFrame,
    quasi_identifiers: Sequence[str],
    atributo_sensivel: str,
) -> pd.DataFrame:
    """Audita diversidade do atributo sensível dentro de cada classe de equivalência.

    Classes com tamanho k >= 3 mas apenas 1 valor distinto do atributo sensível
    (l = 1) permanecem vulneráveis ao ataque de homogeneidade.
    """
    agrupado = (
        df.groupby(list(quasi_identifiers), dropna=False)[atributo_sensivel]
        .agg(
            tamanho_classe_k="size",
            valores_distintos_l="nunique",
            valor_dominante=lambda s: s.value_counts(dropna=False).index[0],
            freq_dominante=lambda s: int(s.value_counts(dropna=False).iloc[0]),
        )
        .reset_index()
    )
    agrupado["vulneravel_homogeneidade"] = agrupado["valores_distintos_l"] == 1
    return agrupado.sort_values(
        by=["valores_distintos_l", "tamanho_classe_k"],
        ascending=[True, False],
    ).reset_index(drop=True)


def generalizar_cep(serie_cep: pd.Series, digitos_visiveis: int = 4) -> pd.Series:
    """Aplica supressão parcial de sufixo em CEPs brasileiros (ex.: 18052-780 -> 1805*)."""
    if digitos_visiveis < 1 or digitos_visiveis > 8:
        raise ValueError("digitos_visiveis deve estar entre 1 e 8.")
    limpo = serie_cep.astype(str).str.replace(r"\D", "", regex=True)
    return limpo.str.slice(0, digitos_visiveis) + "*"


def generalizar_idade_faixa(serie_idade: pd.Series) -> pd.Series:
    """Generaliza idade exata em faixas decenais para redução de granularidade."""
    bins = [-1, 15, 19, 29, 39, 49, 59, 150]
    labels = ["10-15", "16-19", "20-29", "30-39", "40-49", "50-59", "60+"]
    return pd.cut(serie_idade, bins=bins, labels=labels).astype(str)


def aplicar_supressao_k(
    df: pd.DataFrame,
    quasi_identifiers: Sequence[str],
    k_alvo: int = 5,
) -> tuple[pd.DataFrame, dict[str, float | int]]:
    """Suprime registros pertencentes a classes de equivalência com tamanho < k_alvo.

    Retorna a tabela mitigada e um relatório de trade-off entre privacidade (k atingido)
    e utilidade (percentual de registros preservados e suprimidos).
    """
    if k_alvo < 2:
        raise ValueError("k_alvo deve ser pelo menos 2.")

    tamanhos = df.groupby(list(quasi_identifiers), dropna=False)[
        quasi_identifiers[0]
    ].transform("size")
    mascara_manter = tamanhos >= k_alvo
    df_mitigado = df.loc[mascara_manter].copy().reset_index(drop=True)

    n_original = len(df)
    n_mantidos = len(df_mitigado)
    n_suprimidos = n_original - n_mantidos
    k_final = calcular_k_anonimato(df_mitigado, quasi_identifiers) if n_mantidos > 0 else 0

    relatorio = {
        "n_original": n_original,
        "n_mantidos": n_mantidos,
        "n_suprimidos": n_suprimidos,
        "pct_retencao_utilidade": round(n_mantidos / n_original * 100.0, 2) if n_original else 0.0,
        "pct_supressao": round(n_suprimidos / n_original * 100.0, 2) if n_original else 0.0,
        "k_alvo": k_alvo,
        "k_atingido": k_final,
    }
    return df_mitigado, relatorio


def _calcular_digitos_cpf(nove_digitos: str) -> str:
    """Calcula os dois dígitos verificadores oficiais de um CPF de 9 dígitos base."""
    soma1 = sum(int(d) * peso for d, peso in zip(nove_digitos, range(10, 1, -1)))
    dv1 = (soma1 * 10) % 11
    dv1 = 0 if dv1 == 10 else dv1

    dez_digitos = f"{nove_digitos}{dv1}"
    soma2 = sum(int(d) * peso for d, peso in zip(dez_digitos, range(11, 1, -1)))
    dv2 = (soma2 * 10) % 11
    dv2 = 0 if dv2 == 10 else dv2
    return f"{nove_digitos}{dv1}{dv2}"


def demonstrar_fragilidade_hash_cpf(
    prefixo_7_digitos: str = "1234567",
    alvo_sufixo_2_digitos: int = 42,
) -> dict[str, str | int | bool]:
    """Demonstra por que SHA-256 de CPF é pseudonimização reversível, não anonimização.

    Como o CPF possui apenas 9 dígitos livres (10^9 combinações, já que os 2 últimos
    são dígitos verificadores determinísticos), uma busca exaustiva reverte o hash.
    Para execução instantânea em sala, o experimento percorre um espaço reduzido de
    100 CPFs válidos (variando os 2 dígitos finais da raiz) e recupera o CPF original.
    """
    if len(prefixo_7_digitos) != 7 or not prefixo_7_digitos.isdigit():
        raise ValueError("prefixo_7_digitos deve conter exatamente 7 dígitos numéricos.")
    if not (0 <= alvo_sufixo_2_digitos <= 99):
        raise ValueError("alvo_sufixo_2_digitos deve estar entre 0 e 99.")

    cpf_real = _calcular_digitos_cpf(f"{prefixo_7_digitos}{alvo_sufixo_2_digitos:02d}")
    hash_alvo = hashlib.sha256(cpf_real.encode("utf-8")).hexdigest()

    tentativas = 0
    cpf_recuperado = None
    for sufixo in range(100):
        tentativas += 1
        candidato = _calcular_digitos_cpf(f"{prefixo_7_digitos}{sufixo:02d}")
        if hashlib.sha256(candidato.encode("utf-8")).hexdigest() == hash_alvo:
            cpf_recuperado = candidato
            break

    return {
        "cpf_ficticio_original": cpf_real,
        "sha256_publicado": hash_alvo,
        "cpf_recuperado_por_ataque": cpf_recuperado or "",
        "reversao_bem_sucedida": cpf_recuperado == cpf_real,
        "tentativas_no_recorte": tentativas,
        "espaco_total_cpfs_brasil": 10**9,
    }
