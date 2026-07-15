"""
Modulo utilitario para configuracao padronizada de logging do projeto.

Registra logs tanto no console quanto em arquivo (logs/pipeline.log),
para que seja possivel acompanhar a execucao em tempo real e tambem
consultar o historico depois.
"""

import logging
import os

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "pipeline.log")

os.makedirs(LOG_DIR, exist_ok=True)


def get_logger(nome_modulo: str) -> logging.Logger:
    """
    Cria (ou reaproveita) um logger configurado para o modulo informado.

    Args:
        nome_modulo: Normalmente __name__ do modulo que esta chamando.

    Returns:
        logging.Logger: logger pronto para uso, com saida em console e arquivo.
    """
    logger = logging.getLogger(nome_modulo)

    # Evita duplicar handlers se o logger ja foi configurado antes
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)

    formato = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Handler de console (exibe no terminal)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formato)
    logger.addHandler(console_handler)

    # Handler de arquivo (grava em logs/pipeline.log)
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formato)
    logger.addHandler(file_handler)

    return logger