"""Mini-simulador didático de RAG Governado sob Ciência da Informação e LGPD.

Ilustra dois pontos críticos do Slide 14 e do Guia Docente (Seção 4.3):
1. Controle de acesso baseado em metadados (RBAC/ABAC) na recuperação vetorial,
   impedindo que usuários sem autorização recuperem fragmentos restritos.
2. Direito à eliminação (Art. 18 da LGPD): diferença entre apagar apenas o documento
   bruto (deixando 'rastro fantasma' nos embeddings) e executar expurgo sincronizado
   no repositório documental e no índice vetorial.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field


def _tokenizar(texto: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9_áàâãéêíóôõúç]+", texto.lower())


def _vetor_bow(texto: str) -> dict[str, float]:
    """Representação vetorial leve (bag-of-words normalizada) sem dependências externas."""
    tokens = _tokenizar(texto)
    contagem: dict[str, float] = {}
    for t in tokens:
        contagem[t] = contagem.get(t, 0.0) + 1.0
    norma = math.sqrt(sum(v * v for v in contagem.values())) or 1.0
    return {k: v / norma for k, v in contagem.items()}


def _similaridade_cosseno(v1: dict[str, float], v2: dict[str, float]) -> float:
    return sum(v1.get(k, 0.0) * v2.get(k, 0.0) for k in v1.keys() & v2.keys())


@dataclass
class DocumentoGovernado:
    """Registro documental com metadados descritivos, de proveniência e de acesso."""

    doc_id: str
    titular_id: str
    texto: str
    nivel_acesso: str  # "publico", "interno", "restrito_saude"
    base_legal_lgpd: str
    proveniencia: str


@dataclass
class RepositorioRAGGovernado:
    """Repositório híbrido (acervo documental + índice vetorial) com auditoria."""

    acervo_documental: dict[str, DocumentoGovernado] = field(default_factory=dict)
    indice_vetorial: dict[str, dict[str, object]] = field(default_factory=dict)
    log_auditoria: list[str] = field(default_factory=list)

    def ingerir(self, doc: DocumentoGovernado) -> None:
        """Armazena documento no acervo e indexa seu embedding com metadados de acesso."""
        self.acervo_documental[doc.doc_id] = doc
        self.indice_vetorial[doc.doc_id] = {
            "doc_id": doc.doc_id,
            "titular_id": doc.titular_id,
            "nivel_acesso": doc.nivel_acesso,
            "base_legal_lgpd": doc.base_legal_lgpd,
            "proveniencia": doc.proveniencia,
            "texto_chunk": doc.texto,
            "embedding": _vetor_bow(doc.texto),
        }
        self.log_auditoria.append(
            f"INGESTÃO doc_id={doc.doc_id} titular={doc.titular_id} nível={doc.nivel_acesso}"
        )

    def buscar(
        self,
        consulta: str,
        perfis_autorizados: set[str],
        aplicar_controle_acesso: bool = True,
        top_k: int = 3,
    ) -> list[dict[str, object]]:
        """Recupera chunks mais similares, filtrando opcionalmente por metadados de acesso."""
        vec_q = _vetor_bow(consulta)
        resultados = []
        for entrada in self.indice_vetorial.values():
            if aplicar_controle_acesso and entrada["nivel_acesso"] not in perfis_autorizados:
                continue
            score = _similaridade_cosseno(vec_q, entrada["embedding"])  # type: ignore[arg-type]
            if score > 0:
                resultados.append(
                    {
                        "doc_id": entrada["doc_id"],
                        "titular_id": entrada["titular_id"],
                        "nivel_acesso": entrada["nivel_acesso"],
                        "score": round(score, 4),
                        "texto_chunk": entrada["texto_chunk"],
                    }
                )
        resultados.sort(key=lambda x: x["score"], reverse=True)
        return resultados[:top_k]

    def excluir_apenas_documento_inseguro(self, titular_id: str) -> int:
        """Antipadrão: remove do acervo documental, mas esquece os embeddings no índice vetorial."""
        alvos = [d_id for d_id, d in self.acervo_documental.items() if d.titular_id == titular_id]
        for d_id in alvos:
            del self.acervo_documental[d_id]
        self.log_auditoria.append(
            f"EXCLUSÃO_INCOMPLETA titular={titular_id} removidos_acervo={len(alvos)} (embeddings mantidos!)"
        )
        return len(alvos)

    def expurgar_sincronizado_lgpd(self, titular_id: str) -> dict[str, int]:
        """Padrão governado (Art. 18 LGPD): remove documento e embeddings de forma sincronizada."""
        alvos_acervo = [d_id for d_id, d in self.acervo_documental.items() if d.titular_id == titular_id]
        alvos_vetores = [
            d_id for d_id, e in self.indice_vetorial.items() if e["titular_id"] == titular_id
        ]
        for d_id in alvos_acervo:
            del self.acervo_documental[d_id]
        for d_id in alvos_vetores:
            del self.indice_vetorial[d_id]
        self.log_auditoria.append(
            f"EXPURGO_SINCRONIZADO titular={titular_id} acervo={len(alvos_acervo)} vetores={len(alvos_vetores)}"
        )
        return {
            "documentos_removidos": len(alvos_acervo),
            "embeddings_removidos": len(alvos_vetores),
        }
