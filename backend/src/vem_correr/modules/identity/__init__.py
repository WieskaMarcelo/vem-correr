"""Módulo A: Identidade e autenticação.

Requisitos: docs/requirements/identity.md (RF-01 a RF-16).

Camadas (Clean Architecture), da mais interna para a mais externa:

- ``domain``: entidades e regras puras. Não importa nenhuma outra camada.
- ``application``: casos de uso e portas (interfaces). Importa só ``domain``.
- ``infrastructure``: adaptadores (banco, e-mail, hash de senha). Implementa as portas.
- ``interface``: entrada HTTP (rotas, esquemas).

O contrato do import-linter em ``pyproject.toml`` verifica essa regra no CI.
"""
