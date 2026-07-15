"""
Etapa de Load do pipeline: insere os DataFrames gerados pelo Transform
no banco MySQL, respeitando a ordem de dependencia das chaves
estrangeiras e evitando registros duplicados (upsert).

Toda a operacao acontece dentro de uma unica transacao: se qualquer
etapa falhar, todas as alteracoes sao desfeitas (rollback).
"""

import pandas as pd
from mysql.connector import MySQLConnection
from mysql.connector.errors import Error as MySQLError

from src.database.connection import get_connection
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _inserir_competicao(conn: MySQLConnection, df_competicao: pd.DataFrame) -> int:
    """
    Insere (ou atualiza) a competicao no banco e retorna seu id interno.

    Returns:
        int: id (chave primaria do banco) da competicao inserida.
    """
    cursor = conn.cursor()
    linha = df_competicao.iloc[0]

    cursor.execute(
        """
        INSERT INTO competicoes (id_api, nome, temporada)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE
            nome = VALUES(nome),
            temporada = VALUES(temporada)
        """,
        (int(linha["id_api"]), linha["nome"], int(linha["temporada"])),
    )

    cursor.execute(
        "SELECT id FROM competicoes WHERE id_api = %s", (int(linha["id_api"]),)
    )
    competicao_id = cursor.fetchone()[0]
    cursor.close()

    logger.info(f"Competicao inserida/atualizada (id={competicao_id}).")
    return competicao_id


def _inserir_times(conn: MySQLConnection, df_times: pd.DataFrame) -> dict[int, int]:
    """
    Insere (ou atualiza) os times no banco e retorna o mapa id_api -> id.

    Returns:
        dict: mapeamento {id_api: id_do_banco} para todos os times.
    """
    cursor = conn.cursor()

    for _, time in df_times.iterrows():
        cursor.execute(
            """
            INSERT INTO times (id_api, nome, sigla)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                nome = VALUES(nome),
                sigla = VALUES(sigla)
            """,
            (int(time["id_api"]), time["nome"], time["sigla"]),
        )

    cursor.execute("SELECT id_api, id FROM times")
    mapa_times = {id_api: id_banco for id_api, id_banco in cursor.fetchall()}
    cursor.close()

    logger.info(f"{len(df_times)} times inseridos/atualizados.")
    return mapa_times


def _inserir_rodadas(
    conn: MySQLConnection, df_rodadas: pd.DataFrame, competicao_id: int
) -> dict[int, int]:
    """
    Insere (ou atualiza) as rodadas no banco e retorna o mapa numero -> id.

    Returns:
        dict: mapeamento {numero_da_rodada: id_do_banco}.
    """
    cursor = conn.cursor()

    for _, rodada in df_rodadas.iterrows():
        cursor.execute(
            """
            INSERT INTO rodadas (competicao_id, numero)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE
                numero = VALUES(numero)
            """,
            (competicao_id, int(rodada["numero"])),
        )

    cursor.execute(
        "SELECT numero, id FROM rodadas WHERE competicao_id = %s", (competicao_id,)
    )
    mapa_rodadas = {numero: id_banco for numero, id_banco in cursor.fetchall()}
    cursor.close()

    logger.info(f"{len(df_rodadas)} rodadas inseridas/atualizadas.")
    return mapa_rodadas


def _inserir_jogos(
    conn: MySQLConnection,
    df_jogos: pd.DataFrame,
    mapa_times: dict[int, int],
    mapa_rodadas: dict[int, int],
) -> None:
    """
    Insere (ou atualiza) os jogos no banco, traduzindo os ids da API
    para os ids internos do banco usando os mapas fornecidos.
    """
    cursor = conn.cursor()
    inseridos = 0

    for _, jogo in df_jogos.iterrows():
        rodada_id = mapa_rodadas[int(jogo["rodada_numero"])]
        time_casa_id = mapa_times[int(jogo["time_casa_id_api"])]
        time_visitante_id = mapa_times[int(jogo["time_visitante_id_api"])]

        gols_casa = None if pd.isna(jogo["gols_casa"]) else int(jogo["gols_casa"])
        gols_visitante = (
            None if pd.isna(jogo["gols_visitante"]) else int(jogo["gols_visitante"])
        )

        cursor.execute(
            """
            INSERT INTO jogos (
                id_api, rodada_id, time_casa_id, time_visitante_id,
                gols_casa, gols_visitante, data_jogo, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                gols_casa = VALUES(gols_casa),
                gols_visitante = VALUES(gols_visitante),
                status = VALUES(status)
            """,
            (
                int(jogo["id_api"]),
                rodada_id,
                time_casa_id,
                time_visitante_id,
                gols_casa,
                gols_visitante,
                jogo["data_jogo"].to_pydatetime(),
                jogo["status"],
            ),
        )
        inseridos += 1

    cursor.close()
    logger.info(f"{inseridos} jogos inseridos/atualizados.")


def carregar_dados(dados_transformados: dict[str, pd.DataFrame]) -> None:
    """
    Executa a etapa de Load completa, dentro de uma unica transacao.

    Args:
        dados_transformados: dicionario retornado pelo Transform, com as
            chaves 'competicoes', 'times', 'rodadas' e 'jogos'.

    Raises:
        MySQLError: se qualquer etapa falhar (a transacao e desfeita).
    """
    logger.info("=== INICIO DA ETAPA DE LOAD ===")

    with get_connection() as conn:
        try:
            conn.start_transaction()

            competicao_id = _inserir_competicao(conn, dados_transformados["competicoes"])
            mapa_times = _inserir_times(conn, dados_transformados["times"])
            mapa_rodadas = _inserir_rodadas(
                conn, dados_transformados["rodadas"], competicao_id
            )
            _inserir_jogos(
                conn, dados_transformados["jogos"], mapa_times, mapa_rodadas
            )

            conn.commit()
            logger.info("Transacao confirmada (commit) com sucesso.")

        except MySQLError as erro:
            conn.rollback()
            logger.error(f"Erro durante o Load. Transacao desfeita (rollback): {erro}")
            raise

    logger.info("=== FIM DA ETAPA DE LOAD ===")


if __name__ == "__main__":
    # Permite rodar o Load isoladamente, usando o Transform mais recente:
    # python -m src.etl.load
    from src.etl.transform import transformar_dados

    dados = transformar_dados()
    carregar_dados(dados)
    print("Load concluido com sucesso!")