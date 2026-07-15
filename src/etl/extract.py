"""
Etapa de Extract do pipeline: busca os dados na API Football-Data.org
e salva o JSON bruto em disco (data/raw/), sem nenhum tipo de tratamento.
"""

import json
import os
from datetime import datetime, timezone
from typing import Any

from src.api.football_api import FootballAPIClient, FootballAPIError
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Pasta onde os dados brutos serao salvos
RAW_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "raw"
)


def _gerar_nome_arquivo() -> str:
    """
    Gera um nome de arquivo unico baseado na data/hora atual (UTC).

    Returns:
        str: nome do arquivo, ex: 'partidas_brasileirao_20260714_010800.json'
    """
    agora = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"partidas_brasileirao_{agora}.json"


def _salvar_json(dados: dict[str, Any], caminho_arquivo: str) -> None:
    """
    Salva um dicionario Python como arquivo JSON formatado em disco.

    Args:
        dados: Dicionario a ser salvo (JSON bruto da API).
        caminho_arquivo: Caminho completo do arquivo de destino.
    """
    with open(caminho_arquivo, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, indent=2, ensure_ascii=False)


def extrair_partidas_brasileirao() -> str:
    """
    Executa a etapa de Extract: busca as partidas na API e salva o
    JSON bruto em data/raw/.

    Returns:
        str: caminho completo do arquivo JSON salvo.

    Raises:
        FootballAPIError: se a busca na API falhar.
    """
    logger.info("=== INICIO DA ETAPA DE EXTRACT ===")

    os.makedirs(RAW_DATA_DIR, exist_ok=True)

    cliente = FootballAPIClient()

    try:
        dados = cliente.buscar_partidas_brasileirao()

    except FootballAPIError as erro:
        logger.error(f"Extract interrompido devido a erro na API: {erro}")
        raise

    quantidade_partidas = len(dados.get("matches", []))

    nome_arquivo = _gerar_nome_arquivo()
    caminho_arquivo = os.path.join(RAW_DATA_DIR, nome_arquivo)

    _salvar_json(dados, caminho_arquivo)

    logger.info(f"{quantidade_partidas} partidas salvas em: {caminho_arquivo}")
    logger.info("=== FIM DA ETAPA DE EXTRACT ===")

    return caminho_arquivo


if __name__ == "__main__":
    # Permite rodar este arquivo diretamente para testar o Extract:
    # python -m src.etl.extract
    try:
        caminho = extrair_partidas_brasileirao()
        print(f"Extract concluido com sucesso! Arquivo salvo em: {caminho}")
    except FootballAPIError as erro:
        print(f"Falha no Extract: {erro}")