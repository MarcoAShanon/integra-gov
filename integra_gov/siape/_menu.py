"""Menu principal / linha de comando do SIAPE 3270 (lógica compartilhada).

Tanto a troca de habilitação (:mod:`integra_gov.siape.habilitacao`) quanto o acesso a
transações (:meth:`integra_gov.siape.conexao.ConexaoTerminal3270.acessar_transacao`)
precisam garantir que o terminal está no **menu principal** — com a linha de
comando ``COMANDO.....`` disponível — antes de digitar. Esta lógica vive aqui
para ser reutilizada pelos dois (sem duplicação).
"""

from __future__ import annotations

import logging
import time

from .controle import ControleTerminal3270
from .exceptions import TerminalError

_log = logging.getLogger(__name__)

# Âncora e posição da linha de comando na tela do SIAPE.
TEXTO_LINHA_COMANDO = "COMANDO....."
POSICAO_LINHA_COMANDO = (22, 2, 22, 13)

MAX_TENTATIVAS_MENU = 3
#: Leva o cursor ao COMANDO e o limpa. Ver :func:`posicionar_na_linha_comando`.
TECLAS_CURSOR_COMANDO = ("{HOME}", "+{TAB}", "{END}")
DELAY_MENU = 0.5


def linha_comando_disponivel(controle: ControleTerminal3270) -> bool:
    """``True`` se a linha de comando (``COMANDO.....``) está visível na tela."""
    try:
        tela = controle.copiar_tela()
    except TerminalError:
        return False
    trecho = controle.extrair_texto(tela, *POSICAO_LINHA_COMANDO)
    return bool(trecho) and trecho.strip() == TEXTO_LINHA_COMANDO


def posicionar_na_linha_comando(controle: ControleTerminal3270) -> None:
    """Põe o cursor no início do ``COMANDO.....`` e apaga o que houver nele.

    Ver a linha de comando não basta: ao sair de uma transação com ``F3``, o
    menu volta com o cursor nos campos de opção, e o que se digita se espalha
    (validado ao vivo em 30/11/2026: ``TROCAHAB`` virou ``TRO`` nas opções e
    ``CAHAB`` no COMANDO). ``HOME`` leva à primeira opção, ``Shift+TAB`` volta
    ao último campo da tela, que é o COMANDO, e ``END`` (Erase EOF do HOD)
    apaga o resto do campo.
    """
    for tecla in TECLAS_CURSOR_COMANDO:
        controle.enviar_teclas(tecla)
    time.sleep(DELAY_MENU)


def garantir_menu_principal(controle: ControleTerminal3270) -> None:
    """Garante que o terminal está no menu principal (linha de comando pronta).

    "Pronta" inclui o cursor: ao achar o menu, posiciona o cursor no COMANDO,
    já limpo (:func:`posicionar_na_linha_comando`).

    Se não estiver, sai da tela atual com ``F3`` → ``F2`` e tenta de novo.

    Raises:
        TerminalError: se o menu não for alcançado após as tentativas.
    """
    for _ in range(MAX_TENTATIVAS_MENU):
        if linha_comando_disponivel(controle):
            posicionar_na_linha_comando(controle)
            return
        controle.enviar_teclas("{F3}")  # sai da tela atual
        time.sleep(DELAY_MENU)
        controle.enviar_teclas("{F2}")  # confirma/entra
        time.sleep(DELAY_MENU)
    raise TerminalError("não foi possível retornar ao menu principal do SIAPE")
