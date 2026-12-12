"""Testes de fumaça: garantem que o pacote instala e importa.

Eles existem para que o pipeline de CI tenha algo real para executar antes da
primeira funcionalidade. Serão mantidos como verificação de empacotamento.
"""

import importlib

import vem_correr


def test_versao_exposta_corresponde_ao_pyproject() -> None:
    assert vem_correr.__version__ == "0.1.0"


def test_camadas_do_modulo_identity_sao_importaveis() -> None:
    for camada in ("domain", "application", "infrastructure", "interface"):
        modulo = importlib.import_module(f"vem_correr.modules.identity.{camada}")
        assert modulo.__doc__
