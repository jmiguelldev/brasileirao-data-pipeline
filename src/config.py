"""
Modulo de configuracao central do projeto.

Le as variaveis de ambiente do arquivo .env e expoe como constantes
para o restante da aplicacao. Falha imediatamente (fail fast) caso
alguma variavel obrigatoria esteja ausente.
"""

import os
from dotenv import load_dotenv

# Carrega o arquivo .env para as variaveis de ambiente do processo
load_dotenv()


def _get_env(nome_variavel: str, obrigatoria: bool = True, default: str | None = None) -> str:
    """
    Busca uma variavel de ambiente, com validacao opcional.

    Args:
        nome_variavel: Nome da variavel de ambiente (ex: 'DB_HOST').
        obrigatoria: Se True, lanca erro caso a variavel nao exista.
        default: Valor padrao caso a variavel nao seja obrigatoria.

    Returns:
        O valor da variavel de ambiente como string.

    Raises:
        RuntimeError: Se a variavel for obrigatoria e nao estiver definida.
    """
    valor = os.getenv(nome_variavel, default)

    if obrigatoria and not valor:
        raise RuntimeError(
            f"Variavel de ambiente obrigatoria ausente: '{nome_variavel}'. "
            f"Verifique se o arquivo .env existe e esta preenchido "
            f"(veja .env.example como modelo)."
        )

    return valor


# --- Configuracoes do Banco de Dados ---
DB_HOST: str = _get_env("DB_HOST")
DB_PORT: int = int(_get_env("DB_PORT", default="3306"))
DB_NAME: str = _get_env("DB_NAME")
DB_USER: str = _get_env("DB_USER")
DB_PASSWORD: str = _get_env("DB_PASSWORD", obrigatoria=False, default="")

# --- Configuracoes da API Football-Data.org ---
FOOTBALL_API_TOKEN: str = _get_env("FOOTBALL_API_TOKEN")
FOOTBALL_API_BASE_URL: str = _get_env(
    "FOOTBALL_API_BASE_URL",
    obrigatoria=False,
    default="https://api.football-data.org/v4",
)
