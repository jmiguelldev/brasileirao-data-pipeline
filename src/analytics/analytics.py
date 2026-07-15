"""
Modulo de Analytics: executa consultas SQL analiticas no banco e
exibe os resultados de forma organizada no terminal, usando Pandas
para formatacao das tabelas.
"""

import pandas as pd

from src.database.connection import get_connection
from src.utils.logger import get_logger

logger = get_logger(__name__)


QUERY_CLASSIFICACAO = """
SELECT
    t.nome AS time,
    COUNT(*) AS jogos,
    SUM(r.pontos) AS pontos,
    SUM(CASE WHEN r.resultado = 'VITORIA' THEN 1 ELSE 0 END) AS vitorias,
    SUM(CASE WHEN r.resultado = 'EMPATE' THEN 1 ELSE 0 END) AS empates,
    SUM(CASE WHEN r.resultado = 'DERROTA' THEN 1 ELSE 0 END) AS derrotas,
    SUM(r.gols_marcados) AS gols_marcados,
    SUM(r.gols_sofridos) AS gols_sofridos,
    SUM(r.gols_marcados) - SUM(r.gols_sofridos) AS saldo_gols
FROM (
    SELECT
        time_casa_id AS time_id,
        gols_casa AS gols_marcados,
        gols_visitante AS gols_sofridos,
        CASE WHEN gols_casa > gols_visitante THEN 'VITORIA'
             WHEN gols_casa = gols_visitante THEN 'EMPATE'
             ELSE 'DERROTA' END AS resultado,
        CASE WHEN gols_casa > gols_visitante THEN 3
             WHEN gols_casa = gols_visitante THEN 1
             ELSE 0 END AS pontos
    FROM jogos WHERE status = 'FINISHED'
    UNION ALL
    SELECT
        time_visitante_id AS time_id,
        gols_visitante AS gols_marcados,
        gols_casa AS gols_sofridos,
        CASE WHEN gols_visitante > gols_casa THEN 'VITORIA'
             WHEN gols_visitante = gols_casa THEN 'EMPATE'
             ELSE 'DERROTA' END AS resultado,
        CASE WHEN gols_visitante > gols_casa THEN 3
             WHEN gols_visitante = gols_casa THEN 1
             ELSE 0 END AS pontos
    FROM jogos WHERE status = 'FINISHED'
) AS r
JOIN times t ON t.id = r.time_id
GROUP BY t.nome
ORDER BY pontos DESC, saldo_gols DESC, gols_marcados DESC;
"""

QUERY_MELHOR_ATAQUE = """
SELECT t.nome AS time, SUM(gols) AS gols_marcados
FROM (
    SELECT time_casa_id AS time_id, gols_casa AS gols
    FROM jogos WHERE status = 'FINISHED'
    UNION ALL
    SELECT time_visitante_id AS time_id, gols_visitante AS gols
    FROM jogos WHERE status = 'FINISHED'
) AS gols_por_time
JOIN times t ON t.id = gols_por_time.time_id
GROUP BY t.nome
ORDER BY gols_marcados DESC
LIMIT 5;
"""

QUERY_MELHOR_DEFESA = """
SELECT t.nome AS time, SUM(gols_sofridos) AS gols_sofridos
FROM (
    SELECT time_casa_id AS time_id, gols_visitante AS gols_sofridos
    FROM jogos WHERE status = 'FINISHED'
    UNION ALL
    SELECT time_visitante_id AS time_id, gols_casa AS gols_sofridos
    FROM jogos WHERE status = 'FINISHED'
) AS sofridos_por_time
JOIN times t ON t.id = sofridos_por_time.time_id
GROUP BY t.nome
ORDER BY gols_sofridos ASC
LIMIT 5;
"""

QUERY_MEDIA_GOLS_POR_RODADA = """
SELECT
    rod.numero AS rodada,
    COUNT(j.id) AS jogos_finalizados,
    ROUND(AVG(j.gols_casa + j.gols_visitante), 2) AS media_gols_por_jogo
FROM jogos j
JOIN rodadas rod ON rod.id = j.rodada_id
WHERE j.status = 'FINISHED'
GROUP BY rod.numero
ORDER BY rod.numero ASC;
"""


def _executar_query(query: str) -> pd.DataFrame:
    """
    Executa uma query SQL e retorna o resultado como DataFrame.

    Args:
        query: comando SQL a ser executado.

    Returns:
        pd.DataFrame: resultado da consulta.
    """
    with get_connection() as conn:
        return pd.read_sql(query, conn)


def obter_classificacao() -> pd.DataFrame:
    """Retorna a tabela de classificacao do campeonato."""
    return _executar_query(QUERY_CLASSIFICACAO)


def obter_melhor_ataque() -> pd.DataFrame:
    """Retorna o top 5 de times com mais gols marcados."""
    return _executar_query(QUERY_MELHOR_ATAQUE)


def obter_melhor_defesa() -> pd.DataFrame:
    """Retorna o top 5 de times com menos gols sofridos."""
    return _executar_query(QUERY_MELHOR_DEFESA)


def obter_media_gols_por_rodada() -> pd.DataFrame:
    """Retorna a media de gols por jogo, agrupada por rodada."""
    return _executar_query(QUERY_MEDIA_GOLS_POR_RODADA)


def exibir_relatorio_completo() -> None:
    """Executa todas as consultas analiticas e exibe no terminal."""
    logger.info("Gerando relatorio de analytics...")

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 120)

    print("\n" + "=" * 60)
    print("CLASSIFICACAO - CAMPEONATO BRASILEIRO SERIE A")
    print("=" * 60)
    print(obter_classificacao().to_string(index=False))

    print("\n" + "=" * 60)
    print("TOP 5 - MELHOR ATAQUE")
    print("=" * 60)
    print(obter_melhor_ataque().to_string(index=False))

    print("\n" + "=" * 60)
    print("TOP 5 - MELHOR DEFESA")
    print("=" * 60)
    print(obter_melhor_defesa().to_string(index=False))

    print("\n" + "=" * 60)
    print("MEDIA DE GOLS POR RODADA")
    print("=" * 60)
    print(obter_media_gols_por_rodada().to_string(index=False))

    logger.info("Relatorio de analytics gerado com sucesso.")


if __name__ == "__main__":
    # python -m src.analytics.analytics
    exibir_relatorio_completo()