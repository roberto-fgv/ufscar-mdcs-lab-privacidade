"""Pacote didático do Laboratório de Privacidade e Proteção de Dados (UFSCar / MDCS).

Desenvolvido para a disciplina Big Data, Cultura e Sociedade (5º semestre, PPC MDCS),
articulando rigor computacional, Ciência da Informação e LGPD sobre microdados
públicos brasileiros (CETIC.br / NIC.br, TIC Domicílios 2025) e tabelas sintéticas.
"""

from .anonimizacao import (
    aplicar_supressao_k,
    auditar_l_diversidade,
    calcular_k_anonimato,
    demonstrar_fragilidade_hash_cpf,
    generalizar_cep,
    generalizar_idade_faixa,
    resumo_risco_reidentificacao,
)
from .privacidade_diferencial import (
    OrcamentoPrivacidade,
    consulta_contagem_laplace,
    simular_tradeoff_epsilon,
)
from .rag_governado import (
    DocumentoGovernado,
    RepositorioRAGGovernado,
)

__all__ = [
    "calcular_k_anonimato",
    "resumo_risco_reidentificacao",
    "auditar_l_diversidade",
    "generalizar_cep",
    "generalizar_idade_faixa",
    "aplicar_supressao_k",
    "demonstrar_fragilidade_hash_cpf",
    "consulta_contagem_laplace",
    "OrcamentoPrivacidade",
    "simular_tradeoff_epsilon",
    "DocumentoGovernado",
    "RepositorioRAGGovernado",
]
