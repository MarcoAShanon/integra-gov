"""Ficha do SIAPE com linhas de continuação, de ponta a ponta.

A fixture ``ficha_siape_continuacao.txt`` é sintética (nenhum dado real),
na geometria do relatório ``L.A54120.DE``: rubricas de empréstimo com várias
sequências, impressas com o código só na primeira linha. Os totais impressos
só fecham se as continuações forem contadas.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from integra_gov.ficha_financeira import Natureza, ler_ficha_financeira
from integra_gov.ficha_financeira._layout_siape import parsear_paginas
from integra_gov.ficha_financeira.conciliacao import conciliar
from integra_gov.ficha_financeira.leitura import PaginaTexto

from tests._pdf_sintetico import pdf_bytes

FIXTURE = Path(__file__).parent / "fixtures" / "ficha_siape_continuacao.txt"


def _partes() -> list[str]:
    return FIXTURE.read_text(encoding="utf-8").split("\f")


@pytest.fixture()
def ficha():
    paginas = tuple(PaginaTexto(numero=indice, texto=parte)
                    for indice, parte in enumerate(_partes(), start=1))
    return conciliar(parsear_paginas(paginas)[0])


def test_todos_os_meses_fecham_contando_as_continuacoes(ficha):
    assert len(ficha.totais) == 12
    assert all(total.confere for total in ficha.totais)
    assert ficha.avisos == ()
    assert ficha.consistente is True


def test_cada_sequencia_da_rubrica_vira_lancamento(ficha):
    janeiro = {lanc.sequencia: lanc.valor
               for lanc in ficha.por_competencia(2024, 1)
               if lanc.rubrica == "34446"}
    assert janeiro == {1: Decimal("20.00"), 2: Decimal("300.00"),
                       3: Decimal("50.00")}

    junho = {lanc.sequencia for lanc in ficha.por_competencia(2024, 6)
             if lanc.rubrica == "34446"}
    assert junho == {1, 2, 5}


def test_continuacao_herda_a_natureza_da_rubrica(ficha):
    continuacoes = [lanc for lanc in ficha.por_rubrica("34094")
                    if lanc.sequencia == 4]
    assert len(continuacoes) == 6
    assert all(lanc.natureza is Natureza.DESCONTO for lanc in continuacoes)
    assert all(lanc.descricao == "CONTRIB ASSOCIATIVA FICTIC"
               for lanc in continuacoes)


def test_pela_api_publica_a_partir_do_pdf():
    pdf = pdf_bytes([parte.splitlines() for parte in _partes()])
    ficha = ler_ficha_financeira(pdf, strict=True)

    assert ficha.consistente is True
    # 6 meses × (5 linhas cheias + seq 2) + 3 (seq 3) + 1 (seq 5) no 1º
    # semestre; 6 meses × 6 linhas no 2º.
    assert len(ficha.lancamentos) == 6 * 6 + 3 + 1 + 6 * 6
