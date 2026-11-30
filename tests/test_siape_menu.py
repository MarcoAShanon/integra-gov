"""Testes de ``integra_gov.siape._menu`` — terminal mockado."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from integra_gov.siape import _menu
from integra_gov.siape.controle import ControleTerminal3270
from integra_gov.siape.exceptions import TerminalError


@pytest.fixture(autouse=True)
def _sem_espera(monkeypatch):
    monkeypatch.setattr(_menu.time, "sleep", lambda *_a, **_k: None)


def _controle(telas):
    c = MagicMock(spec=ControleTerminal3270)
    c.extrair_texto.side_effect = telas
    return c


def _enviados(c):
    return [ch.args[0] for ch in c.enviar_teclas.call_args_list if ch.args]


def test_menu_ja_visivel_leva_o_cursor_ao_comando_e_limpa():
    # Validado ao vivo (30/11/2026): ao sair de uma transação com F3, o menu
    # volta com o cursor nos campos de opção. Digitar ali espalhava o comando
    # ("TRO" nas opções, "CAHAB" no COMANDO). HOME vai à 1ª opção, Shift+TAB
    # volta ao último campo (o COMANDO) e END (Erase EOF) apaga o resto.
    c = _controle([_menu.TEXTO_LINHA_COMANDO])

    _menu.garantir_menu_principal(c)

    assert _enviados(c) == ["{HOME}", "+{TAB}", "{END}"]


def test_menu_alcancado_apos_f3_f2_tambem_posiciona_o_cursor():
    c = _controle(["OUTRA TELA", _menu.TEXTO_LINHA_COMANDO])

    _menu.garantir_menu_principal(c)

    assert _enviados(c) == ["{F3}", "{F2}", "{HOME}", "+{TAB}", "{END}"]


def test_menu_inalcancavel_levanta_sem_mexer_no_cursor():
    c = _controle(["OUTRA TELA"] * _menu.MAX_TENTATIVAS_MENU)

    with pytest.raises(TerminalError):
        _menu.garantir_menu_principal(c)

    assert "{HOME}" not in _enviados(c)
