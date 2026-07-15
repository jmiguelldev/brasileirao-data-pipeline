"""
Orquestrador principal do pipeline Brasileirao Data Pipeline.

Executa as etapas de Extract, Transform e Load em sequencia. Opcionalmente,
tambem executa a etapa de Analytics ao final, exibindo o relatorio no terminal.

Uso:
    python -m src.main                  # roda apenas o ETL
    python -m src.main --com-analytics  # roda o ETL e exibe o relatorio
"""

import sys
import time
import argparse

from src.etl.extract import extrair_partidas_brasileirao
from src.etl.transform import transformar_dados
from src.etl.load import carregar_dados
from src.utils.logger import get_logger

logger = get_logger(__name__)


def executar_pipeline(exibir_analytics: bool = False) -> None:
    """
    Executa o pipeline completo: Extract -> Transform -> Load, e
    opcionalmente Analytics ao final.

    Args:
        exibir_analytics: Se True, exibe o relatorio de estatisticas
            apos o carregamento dos dados no banco.
    """
    inicio = time.time()
    logger.info("############################################")
    logger.info("###  INICIO DO PIPELINE BRASILEIRAO DATA  ###")
    logger.info("############################################")

    try:
        caminho_raw = extrair_partidas_brasileirao()
        dados_transformados = transformar_dados(caminho_raw)
        carregar_dados(dados_transformados)

    except Exception as erro:
        logger.error(f"Pipeline interrompido devido a um erro: {erro}")
        logger.error("############################################")
        logger.error("###  PIPELINE FINALIZADO COM FALHA        ###")
        logger.error("############################################")
        sys.exit(1)

    if exibir_analytics:
        from src.analytics.analytics import exibir_relatorio_completo
        exibir_relatorio_completo()

    duracao = round(time.time() - inicio, 2)
    logger.info(f"Pipeline concluido com sucesso em {duracao} segundos.")
    logger.info("############################################")
    logger.info("###  FIM DO PIPELINE BRASILEIRAO DATA     ###")
    logger.info("############################################")


def _parse_argumentos() -> argparse.Namespace:
    """Interpreta os argumentos de linha de comando."""
    parser = argparse.ArgumentParser(
        description="Pipeline ETL do Campeonato Brasileiro Serie A."
    )
    parser.add_argument(
        "--com-analytics",
        action="store_true",
        help="Exibe o relatorio de estatisticas apos o ETL.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    argumentos = _parse_argumentos()
    executar_pipeline(exibir_analytics=argumentos.com_analytics)