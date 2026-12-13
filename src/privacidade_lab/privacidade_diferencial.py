"""Mecanismo didático de Privacidade Diferencial (epsilon-DP).

Implementa o mecanismo de Laplace para consultas de contagem (sensibilidade L1 = 1),
controle de orçamento cumulativo de privacidade (composição sequencial básica,
Dwork & Roth, 2014) e simulação do trade-off entre privacidade e utilidade estatística.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

import numpy as np
import pandas as pd


def consulta_contagem_laplace(
    contagem_real: int | float,
    epsilon: float,
    sensibilidade: float = 1.0,
    seed: int | None = None,
) -> float:
    """Aplica ruído de Laplace calibrado (escala = sensibilidade / epsilon) a uma contagem."""
    if epsilon <= 0:
        raise ValueError("epsilon deve ser estritamente positivo.")
    if sensibilidade <= 0:
        raise ValueError("sensibilidade deve ser estritamente positiva.")

    rng = np.random.default_rng(seed)
    escala = sensibilidade / epsilon
    ruido = float(rng.laplace(loc=0.0, scale=escala))
    return max(0.0, float(contagem_real) + ruido)


@dataclass
class OrcamentoPrivacidade:
    """Controlador de orçamento cumulativo epsilon por composição sequencial.

    Cada consulta consome parte do orçamento total. Quando o teto é atingido,
    novas consultas são bloqueadas para evitar vazamento cumulativo por repetição.
    """

    epsilon_maximo: float
    epsilon_gasto: float = 0.0
    historico: list[dict[str, object]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.epsilon_maximo <= 0:
            raise ValueError("epsilon_maximo deve ser estritamente positivo.")

    @property
    def epsilon_restante(self) -> float:
        return round(max(0.0, self.epsilon_maximo - self.epsilon_gasto), 6)

    def executar_contagem(
        self,
        nome_consulta: str,
        contagem_real: int,
        epsilon_consulta: float,
        seed: int | None = None,
    ) -> float:
        """Executa consulta ruidosa se houver orçamento disponível, registrando log."""
        if epsilon_consulta <= 0:
            raise ValueError("epsilon_consulta deve ser estritamente positivo.")
        if self.epsilon_gasto + epsilon_consulta > self.epsilon_maximo + 1e-12:
            raise RuntimeError(
                f"Orçamento esgotado: restam {self.epsilon_restante:.3f}, "
                f"mas a consulta '{nome_consulta}' exige {epsilon_consulta:.3f}."
            )

        resposta = consulta_contagem_laplace(
            contagem_real=contagem_real,
            epsilon=epsilon_consulta,
            sensibilidade=1.0,
            seed=seed,
        )
        self.epsilon_gasto = round(self.epsilon_gasto + epsilon_consulta, 6)
        self.historico.append(
            {
                "consulta": nome_consulta,
                "epsilon_consumido": epsilon_consulta,
                "epsilon_acumulado": self.epsilon_gasto,
                "resposta_ruidosa": round(resposta, 2),
                "erro_absoluto": round(abs(resposta - contagem_real), 2),
            }
        )
        return resposta


def simular_tradeoff_epsilon(
    contagem_real: int,
    epsilons: Sequence[float] = (0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0),
    n_repeticoes: int = 500,
    seed: int = 42,
) -> pd.DataFrame:
    """Simula o erro absoluto e relativo do mecanismo de Laplace para vários valores de epsilon."""
    rng = np.random.default_rng(seed)
    linhas = []
    for eps in epsilons:
        if eps <= 0:
            raise ValueError("Todos os valores de epsilon devem ser positivos.")
        ruidos = rng.laplace(loc=0.0, scale=1.0 / eps, size=n_repeticoes)
        estimativas = np.maximum(0.0, contagem_real + ruidos)
        erros_abs = np.abs(estimativas - contagem_real)
        erro_rel_pct = (erros_abs / contagem_real * 100.0) if contagem_real > 0 else np.zeros_like(erros_abs)
        linhas.append(
            {
                "epsilon": eps,
                "escala_laplace": round(1.0 / eps, 3),
                "erro_absoluto_medio": round(float(erros_abs.mean()), 2),
                "erro_absoluto_p95": round(float(np.percentile(erros_abs, 95)), 2),
                "erro_relativo_medio_pct": round(float(erro_rel_pct.mean()), 3),
            }
        )
    return pd.DataFrame(linhas)
