# Relatório de impeditivos

Registro de tudo que travou ou atrasou o projeto, como foi resolvido e o que aprendemos.

| # | Data | Impeditivo | Impacto | Responsável | Como foi resolvido | Status |
|---|---|---|---|---|---|---|
| 1 | 27/11/2026 | Máquina com Python 3.9; sintaxe `str \| None` só existe a partir do 3.10. | Servidor não iniciava. | | Código escrito com `Optional[str]` (compatível com 3.9+). | ✅ Resolvido |
| 2 | | | | | | 🔄 Em andamento |

**Status:** ✅ Resolvido · 🔄 Em andamento · ⛔ Bloqueado

## Lições aprendidas

- Definir a versão mínima do Python no início (`requires-python` no `pyproject.toml`).
- 
