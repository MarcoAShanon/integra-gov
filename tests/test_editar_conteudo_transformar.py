"""``EditarConteudo`` com ``transformar``: edição que não cabe em placeholders.

Caso real (Termo de Encerramento do SEI, 01/12/2026): marcar "(X)" numa linha
específica de uma tabela cujas células são todas iguais ("( )") e escrever o
cargo no parágrafo vazio abaixo do nome. Não há placeholder único para isso;
o chamador recebe o HTML de cada seção editável e devolve o HTML novo (ou
``None`` para deixá-la como está). Tudo o mais (editor, escrita, releitura,
salvamento confirmado) continua do ``EditarConteudo``.
"""

from __future__ import annotations

import json

import pytest

from integra_gov.sei.editar_conteudo import EditarConteudo
from integra_gov.sei.exceptions import EditarConteudoError


class _FakeDriver:
    def __init__(self, instancias: dict, *, escrita_pega: bool = True):
        self._instancias = instancias
        self.escrita_pega = escrita_pega
        self.escritas: dict[str, str] = {}

    def execute_script(self, script, *args):
        if script == EditarConteudo.JS_LER_INSTANCIAS:
            atual = {
                nome: dict(dados, conteudo=self.escritas.get(nome, dados["conteudo"])
                           if self.escrita_pega else dados["conteudo"])
                for nome, dados in self._instancias.items()
            }
            return json.dumps(atual)
        if script == EditarConteudo.JS_ESCREVER_INSTANCIA:
            nome, conteudo = args
            self.escritas[nome] = conteudo
        return None


TABELA = "<table><tr><td>( )</td><td>Deferimento</td></tr><tr><td>( )</td><td>Outros motivos</td></tr></table>"


def _marcar_outros(html: str) -> str | None:
    if "Outros motivos" not in html:
        return None
    return html.replace("<td>( )</td><td>Outros", "<td>(X)</td><td>Outros")


def test_transformar_grava_so_as_secoes_que_mudaram():
    inst = {
        "cabecalho": {"conteudo": "<p>MINISTÉRIO</p>", "somenteLeitura": False},
        "corpo": {"conteudo": TABELA, "somenteLeitura": False},
        "rodape": {"conteudo": TABELA, "somenteLeitura": True},
    }
    drv = _FakeDriver(inst)

    contagens = EditarConteudo(drv, transformar=_marcar_outros)._substituir()

    assert set(drv.escritas) == {"corpo"}  # cabeçalho sem mudança; rodapé é somente-leitura
    assert drv.escritas["corpo"].count("(X)") == 1
    assert contagens == {}  # sem placeholders, nada a contar


def test_transformar_que_nao_altera_nenhuma_secao_levanta_sem_gravar():
    inst = {"corpo": {"conteudo": "<p>sem a tabela</p>", "somenteLeitura": False}}
    drv = _FakeDriver(inst)
    with pytest.raises(EditarConteudoError, match="nenhuma seção"):
        EditarConteudo(drv, transformar=_marcar_outros)._substituir()
    assert drv.escritas == {}


def test_transformar_com_escrita_que_nao_pegou_aborta_sem_salvar():
    inst = {"corpo": {"conteudo": TABELA, "somenteLeitura": False}}
    drv = _FakeDriver(inst, escrita_pega=False)
    with pytest.raises(EditarConteudoError, match="não ficou no editor"):
        EditarConteudo(drv, transformar=_marcar_outros)._substituir()


def test_transformar_recebe_o_html_ja_com_os_placeholders_substituidos():
    inst = {"corpo": {"conteudo": "<p>{{NOME}}</p>" + TABELA, "somenteLeitura": False}}
    drv = _FakeDriver(inst)
    vistos = []

    def transformar(html):
        vistos.append(html)
        return _marcar_outros(html)

    contagens = EditarConteudo(drv, {"{{NOME}}": "Maria"}, transformar=transformar)._substituir()

    assert vistos == ["<p>Maria</p>" + TABELA]
    assert "Maria" in drv.escritas["corpo"] and "(X)" in drv.escritas["corpo"]
    assert contagens == {"{{NOME}}": 1}


def test_transformar_deve_devolver_str_ou_none():
    inst = {"corpo": {"conteudo": TABELA, "somenteLeitura": False}}
    with pytest.raises(EditarConteudoError, match="transformar"):
        EditarConteudo(_FakeDriver(inst), transformar=lambda html: 42)._substituir()


def test_sem_substituicoes_nem_transformar_e_erro_de_uso():
    with pytest.raises(ValueError):
        EditarConteudo(None)
    with pytest.raises(ValueError):
        EditarConteudo(None, {})
    with pytest.raises(ValueError):
        EditarConteudo(None, transformar="nao e' chamavel")


def test_substituicoes_continuam_obrigatorias_sem_transformar():
    # comportamento antigo preservado: dict vazio sem transformar levanta
    with pytest.raises(ValueError):
        EditarConteudo(None, {}, exigir_todas=False)
