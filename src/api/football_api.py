"""
Cliente responsavel por consumir a API Football-Data.org.

Encapsula autenticacao, chamadas HTTP e tratamento de erros para os
endpoints do Campeonato Brasileiro Serie A (codigo 'BSA' na API).
"""

from typing import Any

import requests
from requests.exceptions import RequestException, Timeout

from src.config import FOOTBALL_API_TOKEN, FOOTBALL_API_BASE_URL
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Codigo da competicao na API Football-Data.org
CODIGO_BRASILEIRAO = "BSA"

# Tempo maximo (em segundos) de espera por uma resposta da API
TIMEOUT_PADRAO = 10


class FootballAPIError(Exception):
    """Excecao especifica para erros na comunicacao com a Football-Data.org."""


class FootballAPIClient:
    """Cliente HTTP para consumir dados da API Football-Data.org."""

    def __init__(self) -> None:
        self.base_url = FOOTBALL_API_BASE_URL
        self.headers = {"X-Auth-Token": FOOTBALL_API_TOKEN}

    def _get(self, endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """
        Executa uma requisicao GET generica para a API.

        Args:
            endpoint: Caminho do endpoint (ex: '/competitions/BSA/matches').
            params: Parametros de query string opcionais.

        Returns:
            dict: corpo da resposta em JSON.

        Raises:
            FootballAPIError: se a requisicao falhar ou retornar erro HTTP.
        """
        url = f"{self.base_url}{endpoint}"

        try:
            resposta = requests.get(
                url, headers=self.headers, params=params, timeout=TIMEOUT_PADRAO
            )

        except Timeout:
            logger.error(f"Timeout ao acessar a API: {url}")
            raise FootballAPIError(f"A requisicao para {url} excedeu o tempo limite.")

        except RequestException as erro:
            logger.error(f"Erro de conexao com a API: {erro}")
            raise FootballAPIError(f"Falha ao conectar com a API: {erro}")

        if resposta.status_code == 200:
            return resposta.json()

        if resposta.status_code == 429:
            logger.error("Limite de requisicoes da API excedido (rate limit).")
            raise FootballAPIError(
                "Limite de requisicoes da API atingido. Aguarde antes de tentar novamente."
            )

        if resposta.status_code == 403:
            logger.error("Token da API invalido ou sem permissao para este recurso.")
            raise FootballAPIError(
                "Acesso negado pela API. Verifique se o FOOTBALL_API_TOKEN esta correto."
            )

        if resposta.status_code == 404:
            logger.error(f"Recurso nao encontrado na API: {url}")
            raise FootballAPIError(f"Endpoint nao encontrado: {url}")

        logger.error(f"Erro inesperado da API. Status: {resposta.status_code}")
        raise FootballAPIError(
            f"Erro inesperado da API (status {resposta.status_code}): {resposta.text}"
        )

    def buscar_partidas_brasileirao(self) -> dict[str, Any]:
        """
        Busca todas as partidas do Campeonato Brasileiro Serie A.

        Returns:
            dict: JSON bruto retornado pela API, contendo times, rodadas
                  e resultados das partidas.
        """
        logger.info("Iniciando busca de partidas do Brasileirao na API...")

        endpoint = f"/competitions/{CODIGO_BRASILEIRAO}/matches"
        dados = self._get(endpoint)

        quantidade = len(dados.get("matches", []))
        logger.info(f"{quantidade} partidas encontradas na API.")

        return dados


if __name__ == "__main__":
    # Permite testar rapidamente este arquivo isoladamente:
    # python -m src.api.football_api
    cliente = FootballAPIClient()

    try:
        resultado = cliente.buscar_partidas_brasileirao()
        print(f"Sucesso! {len(resultado.get('matches', []))} partidas recebidas.")
    except FootballAPIError as erro:
        print(f"Erro ao consultar a API: {erro}")
