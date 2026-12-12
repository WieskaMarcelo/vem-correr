"""Backend do Vem Correr.

Monólito modular (ADR-0001): cada módulo da constituição vive em ``vem_correr.modules``
e só conversa com os outros por interfaces públicas.
"""

from importlib.metadata import version

__version__ = version("vem-correr")
