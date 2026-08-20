"""Template de configuração de acesso ao banco.

Copie este arquivo para `db_config.py` e preencha as credenciais, OU
(preferível) defina MONGODB_URI como variável de ambiente. O `db_config.py`
real NÃO é versionado (está no .gitignore) por conter credenciais.
"""
import os

MONGODB_URI = os.environ.get(
    "MONGODB_URI",
    "mongodb+srv://USUARIO:SENHA@HOST/legalbot_platform?retryWrites=true&w=majority",
)
DB_NORMAS = "normas"
COLLECTIONS = ["raw", "rawEduc"]
