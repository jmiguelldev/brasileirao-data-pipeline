"""
Etapa de Transform do pipeline: le o JSON bruto salvo pelo Extract e
utiliza Pandas para limpar, padronizar e estruturar os dados em
DataFrames prontos para serem inseridos no MySQL.
"""

import glob
import json
import os
from typing import Any

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger(__name__)

RAW_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "raw"
)
PROCESSED_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "processed"
)


def _encontrar_arquivo_mais_recente() -> str:
    """
    Localiza o arquivo JSON mais recente dentro de data/raw/.

    Returns:
        str: caminho completo do arquivo mais recente.

    Raises:
        FileNotFoundError: se nenhum arquivo for encontrado.
    """
    padrao_busca = os.path.join(RAW_DATA_DIR, "partidas_brasileirao_*.json")
    arquivos = glob.glob(padrao_busca)

    if not arquivos:
        raise FileNotFoundError(
            "Nenhum arquivo de partidas encontrado em data/raw/. "
            "Rode o Extract antes do Transform."
        )

    arquivo_mais_recente = max(arquivos, key=os.path.getmtime)
    return arquivo_mais_recente


def _carregar_json_bruto(caminho_arquivo: str) -> dict[str, Any]:
    """Le e retorna o conteudo de um arquivo JSON."""
    with open(caminho_arquivo, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def _extrair_competicao(dados: dict[str, Any]) -> pd.DataFrame:
    """
    Extrai os dados da competicao a partir do primeiro jogo disponivel.

    Como todos os jogos pertencem a mesma competicao, basta olhar o
    primeiro registro da lista de partidas.
    """
    primeiro_jogo = dados["matches"][0]
    competicao = primeiro_jogo["competition"]
    temporada = primeiro_jogo["season"]["startDate"][:4]  # extrai o ano (ex: "2026")

    df_competicao = pd.DataFrame([{
        "id_api": competicao["id"],
        "nome": competicao["name"],
        "temporada": int(temporada),
    }])

    return df_competicao


def _extrair_times(partidas: list[dict[str, Any]]) -> pd.DataFrame:
    """
    Extrai a lista de times unicos (mandantes + visitantes) das partidas.
    """
    times = []

    for jogo in partidas:
        for lado in ("homeTeam", "awayTeam"):
            time = jogo[lado]
            times.append({
                "id_api": time["id"],
                "nome": time["name"],
                "sigla": time.get("tla"),
            })

    df_times = pd.DataFrame(times)
    df_times = df_times.drop_duplicates(subset="id_api").reset_index(drop=True)

    return df_times


def _extrair_rodadas(partidas: list[dict[str, Any]], id_api_competicao: int) -> pd.DataFrame:
    """
    Extrai a lista de rodadas (numeros de matchday) unicas das partidas.
    """
    numeros_rodada = sorted({jogo["matchday"] for jogo in partidas})

    df_rodadas = pd.DataFrame([{
        "competicao_id_api": id_api_competicao,
        "numero": numero,
    } for numero in numeros_rodada])

    return df_rodadas


def _extrair_jogos(partidas: list[dict[str, Any]]) -> pd.DataFrame:
    """
    Extrai os dados de cada partida: placar, data, status e times envolvidos.

    Jogos que ainda nao aconteceram (status 'SCHEDULED') terao
    gols_casa/gols_visitante como None (nulo).
    """
    jogos = []

    for jogo in partidas:
        placar = jogo.get("score", {}).get("fullTime", {})

        jogos.append({
            "id_api": jogo["id"],
            "rodada_numero": jogo["matchday"],
            "time_casa_id_api": jogo["homeTeam"]["id"],
            "time_visitante_id_api": jogo["awayTeam"]["id"],
            "gols_casa": placar.get("home"),
            "gols_visitante": placar.get("away"),
            "data_jogo": jogo["utcDate"],
            "status": jogo["status"],
        })

    df_jogos = pd.DataFrame(jogos)

    # Converte a data de string ISO para datetime real
    df_jogos["data_jogo"] = pd.to_datetime(df_jogos["data_jogo"])

    # Usa Int64 (com "I" maiusculo) para permitir valores nulos em colunas inteiras
    df_jogos["gols_casa"] = df_jogos["gols_casa"].astype("Int64")
    df_jogos["gols_visitante"] = df_jogos["gols_visitante"].astype("Int64")

    # Remove duplicatas, caso a API retorne o mesmo jogo mais de uma vez
    df_jogos = df_jogos.drop_duplicates(subset="id_api").reset_index(drop=True)

    return df_jogos


def transformar_dados(caminho_arquivo_raw: str | None = None) -> dict[str, pd.DataFrame]:
    """
    Executa a etapa de Transform completa.

    Args:
        caminho_arquivo_raw: Caminho do JSON bruto a processar. Se None,
            usa automaticamente o arquivo mais recente em data/raw/.

    Returns:
        dict: dicionario com 4 DataFrames, nas chaves
              'competicoes', 'times', 'rodadas' e 'jogos'.
    """
    logger.info("=== INICIO DA ETAPA DE TRANSFORM ===")

    if caminho_arquivo_raw is None:
        caminho_arquivo_raw = _encontrar_arquivo_mais_recente()

    logger.info(f"Lendo arquivo bruto: {caminho_arquivo_raw}")
    dados_brutos = _carregar_json_bruto(caminho_arquivo_raw)

    partidas = dados_brutos["matches"]
    logger.info(f"{len(partidas)} partidas carregadas do arquivo bruto.")

    df_competicao = _extrair_competicao(dados_brutos)
    id_api_competicao = df_competicao.iloc[0]["id_api"]

    df_times = _extrair_times(partidas)
    df_rodadas = _extrair_rodadas(partidas, id_api_competicao)
    df_jogos = _extrair_jogos(partidas)

    logger.info(
        f"Transform concluido: "
        f"{len(df_times)} times, "
        f"{len(df_rodadas)} rodadas, "
        f"{len(df_jogos)} jogos."
    )

    os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)
    df_jogos.to_csv(
        os.path.join(PROCESSED_DATA_DIR, "jogos_processados.csv"), index=False
    )

    logger.info("=== FIM DA ETAPA DE TRANSFORM ===")

    return {
        "competicoes": df_competicao,
        "times": df_times,
        "rodadas": df_rodadas,
        "jogos": df_jogos,
    }


if __name__ == "__main__":
    # Permite rodar este arquivo diretamente para testar o Transform:
    # python -m src.etl.transform
    resultado = transformar_dados()

    print("\nResumo do Transform:")
    for nome_tabela, df in resultado.items():
        print(f"  {nome_tabela}: {len(df)} registros")

    print("\nAmostra de jogos (5 primeiros):")
    print(resultado["jogos"].head())