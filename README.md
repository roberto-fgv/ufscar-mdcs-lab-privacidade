# Laboratório Prático em Python: Privacidade, Proteção de Dados e Vigilância em Ambientes Digitais

[![Abrir Caderno do Estudante no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/roberto-fgv/ufscar-mdcs-lab-privacidade/blob/main/notebooks/01_Lab_Estudante_Tema7_Privacidade_UFSCar.ipynb)
**Caderno do Estudante (1 clique no Google Colab)**

[![Abrir Gabarito Docente no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/roberto-fgv/ufscar-mdcs-lab-privacidade/blob/main/notebooks/02_Lab_Gabarito_Docente_Tema7_UFSCar.ipynb)
**Gabarito do Docente (1 clique no Google Colab)**

**Universidade Federal de São Carlos (UFSCar), Campus Sorocaba**  
**Departamento de Ciências Humanas e Educação (DCHE-So)**  
**Curso:** Bacharelado em Mídias Digitais, Cultura e Sociedade (MDCS)  
**Disciplina-Âncora:** *Big Data, Cultura e Sociedade* (5º semestre, PPC MDCS, p. 105)  
**Espaço Pedagógico:** *Laboratório de Algoritmos e Modelos de Governança* (PPC MDCS, pp. 76-77)  
**Tema 7 (Prova Didática, Edital Único nº 004/26, Subedital 004/26.40):** Privacidade, proteção de dados e vigilância em ambientes digitais  
**Autor:** Roberto dos Santos Rocha | **Materiais da aula:** https://robertorocha.tech/ufscar-2026

---

## 1. Propósito Pedagógico

Este pacote operacionaliza integralmente a atividade prática proposta no **Slide 17** e nas **Seções 5 e 7 do Plano de Aula** da disciplina. Ele foi desenhado para superar dois reducionismos simétricos: o tecnicismo instrumental (tratar privacidade apenas como criptografia ou remoção de nomes) e o ensaísmo desarmado (criticar a vigilância sem compreender os mecanismos computacionais de reidentificação e governança informacional).

Os estudantes trabalham em **duplas** (entrega via AVA/Moodle UFSCar) em duas partes articuladas:
1. **Parte 1 (Código e Diagnóstico Técnico em Python):** diagnóstico de risco de reidentificação (*k*-anonimato e *l*-diversidade), mitigação por generalização e supressão controlada, teste da fragilidade do *hashing* SHA-256 de CPF, simulação do Mecanismo de Laplace (*ε*-Privacidade Diferencial) e auditoria de controle de acesso e expurgo sincronizado (Art. 18 da LGPD) em um mini-repositório RAG governado. A prática prioriza a **construção autônoma de competência em código**, sem delegação acrítica à IA generativa.
2. **Parte 2 (Governança Informacional e Ciência da Informação):** elaboração de parecer crítico-técnico articulando LGPD (Arts. 5º, 6º, 12, 13 §4º, 18 e 46 §2º), Integridade Contextual (Nissenbaum, 2004), documentação de metadados e proveniência (*Datasheets for Datasets*, Gebru et al., 2021) e complementaridade **FAIR + CARE** (Wilkinson et al., 2016; Carroll et al., 2020).

---

## 2. Bases de Dados Utilizadas

1. **`dados/microtabela_sorocaba_sintetica.csv`** (10 registros sintéticos, contexto Sorocaba/SP): espelho direto da Tabela 4 do Guia Docente e do Slide 9, incluindo uma classe homogênea (`HIV+`, *k* = 3, *l* = 1) e um registro único (*k* = 1) para ilustrar ataques de homogeneidade e supressão.
2. **`dados/tic_domicilios_2025_recorte_lab.csv`** (24.535 respondentes reais, 20 colunas selecionadas por minimização de dados): recorte autêntico dos microdados públicos de indivíduos da pesquisa **TIC Domicílios 2025 (CETIC.br / NIC.br)**, contendo *quasi-identifiers* demográficos (`uf`, `area`, `sexo`, `idade`, `raca_cor`, `escolaridade_detalhada_cod`) e atributos sensíveis ou ligados à privacidade digital (`religiao`, `nao_usou_ia_por_privacidade`, `mudou_config_privacidade`, `nao_usou_egov_por_privacidade`, `usou_saude_publica_online`, `apostou_cassino_online`).
3. **`dados/dicionario_recorte_lab.csv`**: mapeamento completo das 20 variáveis, códigos originais do CETIC.br/NIC.br e enquadramento na LGPD.

---

## 3. Estrutura do Pacote

```text
lab_python_tema7/
├── README.md
├── pyproject.toml
├── requirements.txt
├── dados/
│   ├── microtabela_sorocaba_sintetica.csv
│   ├── tic_domicilios_2025_recorte_lab.csv
│   └── dicionario_recorte_lab.csv
├── src/privacidade_lab/
│   ├── __init__.py
│   ├── anonimizacao.py             # k-anonimato, l-diversidade, generalização, supressão, hash CPF
│   ├── privacidade_diferencial.py  # Mecanismo de Laplace, orçamento cumulativo, curva de trade-off
│   └── rag_governado.py            # Controle de acesso por metadados e expurgo sincronizado (Art. 18 LGPD)
├── tests/
│   └── test_privacidade_lab.py     # Suíte pytest verificando todas as funções sobre dados reais e sintéticos
├── notebooks/
│   ├── 01_Lab_Estudante_Tema7_Privacidade_UFSCar.ipynb  # Caderno do estudante (bootstrap Colab + TODOs + autoverificação)
│   ├── 02_Lab_Gabarito_Docente_Tema7_UFSCar.ipynb       # Gabarito docente 100% executado com gráficos
│   └── 02_Lab_Gabarito_Docente_Tema7_UFSCar.html        # Versão HTML pronta para visualização em navegador
├── graficos_slides/
│   ├── grafico1_reidentificacao_tic2025.png             # Gráfico 300 DPI para o Slide 12
│   └── grafico2_laplace_tic2025.png                     # Gráfico 300 DPI para o Slide 18
└── governanca/
    ├── Guia_Execucao_Estudante_Lab_Tema7.docx           # Guia passo a passo (iniciantes em Google Colab + local + cola rápida)
    ├── Datasheet_TIC_Domicilios_2025_Recorte_Lab.docx
    ├── Template_Parecer_Governanca_Informacional.docx
    └── Rubrica_Avaliacao_Lab_Tema7_MDCS.docx
```

---

## 4. Como Executar (Google Colab ou Local)

### Caminho 1 (Recomendado, zero instalação): Google Colab
1. Baixe `lab_python_tema7_UFSCar_MDCS.zip` do AVA/Moodle e consulte `governanca/Guia_Execucao_Estudante_Lab_Tema7.docx`.
2. Acesse `https://colab.research.google.com` e carregue `notebooks/01_Lab_Estudante_Tema7_Privacidade_UFSCar.ipynb`.
3. Execute a **Célula 0** (`Shift + Enter`) e selecione o arquivo `lab_python_tema7_UFSCar_MDCS.zip` quando o botão de upload aparecer: o próprio caderno descompacta os dados e carrega `privacidade_lab` automaticamente.

### Caminho 2: Execução Local (Laboratório UFSCar ou PC Pessoal)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
jupyter notebook notebooks/01_Lab_Estudante_Tema7_Privacidade_UFSCar.ipynb
```
