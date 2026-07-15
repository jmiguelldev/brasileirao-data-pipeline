-- =============================================================
-- Brasileirao Data Pipeline - Consultas Analiticas
-- =============================================================

USE brasileirao_db;

-- -------------------------------------------------------------
-- 1) CLASSIFICACAO (Tabela do Campeonato)
-- -------------------------------------------------------------
-- Estrategia: cada jogo gera 2 "linhas de resultado" (uma para o
-- time da casa, outra para o visitante), unidas com UNION ALL.
-- Depois, agregamos por time somando pontos, vitorias, saldo, etc.
-- -------------------------------------------------------------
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
    -- Resultados como time da casa
    SELECT
        time_casa_id AS time_id,
        gols_casa AS gols_marcados,
        gols_visitante AS gols_sofridos,
        CASE
            WHEN gols_casa > gols_visitante THEN 'VITORIA'
            WHEN gols_casa = gols_visitante THEN 'EMPATE'
            ELSE 'DERROTA'
        END AS resultado,
        CASE
            WHEN gols_casa > gols_visitante THEN 3
            WHEN gols_casa = gols_visitante THEN 1
            ELSE 0
        END AS pontos
    FROM jogos
    WHERE status = 'FINISHED'

    UNION ALL

    -- Resultados como time visitante
    SELECT
        time_visitante_id AS time_id,
        gols_visitante AS gols_marcados,
        gols_casa AS gols_sofridos,
        CASE
            WHEN gols_visitante > gols_casa THEN 'VITORIA'
            WHEN gols_visitante = gols_casa THEN 'EMPATE'
            ELSE 'DERROTA'
        END AS resultado,
        CASE
            WHEN gols_visitante > gols_casa THEN 3
            WHEN gols_visitante = gols_casa THEN 1
            ELSE 0
        END AS pontos
    FROM jogos
    WHERE status = 'FINISHED'
) AS r
JOIN times t ON t.id = r.time_id
GROUP BY t.nome
ORDER BY pontos DESC, saldo_gols DESC, gols_marcados DESC;


-- -------------------------------------------------------------
-- 2) MELHOR ATAQUE (Ranking Ofensivo)
-- -------------------------------------------------------------
SELECT
    t.nome AS time,
    SUM(gols) AS gols_marcados
FROM (
    SELECT time_casa_id AS time_id, gols_casa AS gols
    FROM jogos WHERE status = 'FINISHED'
    UNION ALL
    SELECT time_visitante_id AS time_id, gols_visitante AS gols
    FROM jogos WHERE status = 'FINISHED'
) AS gols_por_time
JOIN times t ON t.id = gols_por_time.time_id
GROUP BY t.nome
ORDER BY gols_marcados DESC;


-- -------------------------------------------------------------
-- 3) MELHOR DEFESA (Ranking Defensivo)
-- -------------------------------------------------------------
SELECT
    t.nome AS time,
    SUM(gols_sofridos) AS gols_sofridos
FROM (
    SELECT time_casa_id AS time_id, gols_visitante AS gols_sofridos
    FROM jogos WHERE status = 'FINISHED'
    UNION ALL
    SELECT time_visitante_id AS time_id, gols_casa AS gols_sofridos
    FROM jogos WHERE status = 'FINISHED'
) AS sofridos_por_time
JOIN times t ON t.id = sofridos_por_time.time_id
GROUP BY t.nome
ORDER BY gols_sofridos ASC;


-- -------------------------------------------------------------
-- 4) SALDO DE GOLS (isolado, ordenado do melhor para o pior)
-- -------------------------------------------------------------
SELECT
    t.nome AS time,
    SUM(r.gols_marcados) AS gols_marcados,
    SUM(r.gols_sofridos) AS gols_sofridos,
    SUM(r.gols_marcados) - SUM(r.gols_sofridos) AS saldo_gols
FROM (
    SELECT time_casa_id AS time_id, gols_casa AS gols_marcados, gols_visitante AS gols_sofridos
    FROM jogos WHERE status = 'FINISHED'
    UNION ALL
    SELECT time_visitante_id AS time_id, gols_visitante AS gols_marcados, gols_casa AS gols_sofridos
    FROM jogos WHERE status = 'FINISHED'
) AS r
JOIN times t ON t.id = r.time_id
GROUP BY t.nome
ORDER BY saldo_gols DESC;


-- -------------------------------------------------------------
-- 5) MEDIA DE GOLS POR RODADA
-- -------------------------------------------------------------
SELECT
    rod.numero AS rodada,
    COUNT(j.id) AS jogos_finalizados,
    SUM(j.gols_casa + j.gols_visitante) AS total_gols,
    ROUND(AVG(j.gols_casa + j.gols_visitante), 2) AS media_gols_por_jogo
FROM jogos j
JOIN rodadas rod ON rod.id = j.rodada_id
WHERE j.status = 'FINISHED'
GROUP BY rod.numero
ORDER BY rod.numero ASC;


-- -------------------------------------------------------------
-- 6) TIME COM MAIS VITORIAS
-- -------------------------------------------------------------
SELECT
    t.nome AS time,
    COUNT(*) AS total_vitorias
FROM (
    SELECT time_casa_id AS time_id
    FROM jogos WHERE status = 'FINISHED' AND gols_casa > gols_visitante
    UNION ALL
    SELECT time_visitante_id AS time_id
    FROM jogos WHERE status = 'FINISHED' AND gols_visitante > gols_casa
) AS vitorias
JOIN times t ON t.id = vitorias.time_id
GROUP BY t.nome
ORDER BY total_vitorias DESC
LIMIT 1;


-- -------------------------------------------------------------
-- 7) TIME COM MAIS DERROTAS
-- -------------------------------------------------------------
SELECT
    t.nome AS time,
    COUNT(*) AS total_derrotas
FROM (
    SELECT time_casa_id AS time_id
    FROM jogos WHERE status = 'FINISHED' AND gols_casa < gols_visitante
    UNION ALL
    SELECT time_visitante_id AS time_id
    FROM jogos WHERE status = 'FINISHED' AND gols_visitante < gols_casa
) AS derrotas
JOIN times t ON t.id = derrotas.time_id
GROUP BY t.nome
ORDER BY total_derrotas DESC
LIMIT 1;


-- -------------------------------------------------------------
-- 8) TIMES COM APROVEITAMENTO ACIMA DE 50% (exemplo de uso do HAVING)
-- -------------------------------------------------------------
SELECT
    t.nome AS time,
    SUM(r.pontos) AS pontos,
    COUNT(*) AS jogos,
    ROUND(SUM(r.pontos) / (COUNT(*) * 3) * 100, 1) AS aproveitamento_percentual
FROM (
    SELECT
        time_casa_id AS time_id,
        CASE
            WHEN gols_casa > gols_visitante THEN 3
            WHEN gols_casa = gols_visitante THEN 1
            ELSE 0
        END AS pontos
    FROM jogos WHERE status = 'FINISHED'

    UNION ALL

    SELECT
        time_visitante_id AS time_id,
        CASE
            WHEN gols_visitante > gols_casa THEN 3
            WHEN gols_visitante = gols_casa THEN 1
            ELSE 0
        END AS pontos
    FROM jogos WHERE status = 'FINISHED'
) AS r
JOIN times t ON t.id = r.time_id
GROUP BY t.nome
HAVING aproveitamento_percentual > 50
ORDER BY aproveitamento_percentual DESC;