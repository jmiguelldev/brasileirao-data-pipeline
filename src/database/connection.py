"""
Modulo responsavel por gerenciar a conexao com o banco de dados MySQL.

Fornece um context manager que abre e fecha a conexao automaticamente,
garantindo que nenhuma conexao fique aberta em caso de erro.
"""

from contextlib import contextmanager
from typing import Generator

import mysql.connector
from mysql.connector import MySQLConnection
from mysql.connector.errors import Error as MySQLError
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from src.config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
from src.utils.logger import get_logger

logger = get_logger(__name__)

_engine: Engine | None = None


@contextmanager
def get_connection() -> Generator[MySQLConnection, None, None]:
    """
    Context manager que abre uma conexao com o MySQL e garante seu fechamento.

    Uso:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")

    Yields:
        MySQLConnection: conexao ativa com o banco de dados.

    Raises:
        MySQLError: se a conexao com o banco falhar.
    """
    connection = None

    try:
        connection = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
        )
        logger.info(f"Conexao com o banco '{DB_NAME}' estabelecida com sucesso.")

        yield connection

    except MySQLError as erro:
        logger.error(f"Erro ao conectar no banco de dados: {erro}")
        raise

    finally:
        if connection is not None and connection.is_connected():
            connection.close()
            logger.info("Conexao com o banco encerrada.")


def get_engine() -> Engine:
    """
    Retorna uma engine SQLAlchemy (criada uma unica vez e reaproveitada),
    usada para leituras com Pandas (ex: pd.read_sql), que exige uma
    conexao compativel com SQLAlchemy para evitar o UserWarning emitido
    quando se passa uma conexao mysql.connector "crua".

    Returns:
        Engine: engine SQLAlchemy conectada ao banco configurado no .env.
    """
    global _engine

    if _engine is None:
        url = (
            f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}"
            f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        )
        _engine = create_engine(url)
        logger.info("Engine SQLAlchemy criada para leituras com Pandas.")

    return _engine


def testar_conexao() -> bool:
    """
    Testa se a conexao com o banco esta funcionando corretamente.

    Returns:
        bool: True se a conexao foi bem-sucedida, False caso contrario.
    """
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
        return True

    except MySQLError:
        return False


if __name__ == "__main__":
    
    if testar_conexao():
        print("Conexao com o MySQL funcionando corretamente!")
    else:
        print("Falha ao conectar com o MySQL. Verifique o arquivo .env.")