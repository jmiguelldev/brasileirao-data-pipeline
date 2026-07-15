-- =============================================================
-- Brasileirao Data Pipeline - Schema do Banco de Dados
-- =============================================================
-- Banco: MySQL 8+
-- Engine: InnoDB (necessario para FKs e transacoes)
-- =============================================================

CREATE DATABASE IF NOT EXISTS brasileirao_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE brasileirao_db;

-- -------------------------------------------------------------
-- Tabela: competicoes
-- Representa o campeonato (ex: Brasileirao Serie A - temporada 2026)
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS competicoes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_api INT NOT NULL UNIQUE,          -- ID da competicao na API Football-Data.org
    nome VARCHAR(100) NOT NULL,
    temporada INT NOT NULL,
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -------------------------------------------------------------
-- Tabela: times
-- Cada time participante da competicao
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS times (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_api INT NOT NULL UNIQUE,          -- ID do time na API Football-Data.org
    nome VARCHAR(100) NOT NULL,
    sigla VARCHAR(10),
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -------------------------------------------------------------
-- Tabela: rodadas
-- Cada rodada pertence a uma competicao
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS rodadas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    competicao_id INT NOT NULL,
    numero INT NOT NULL,
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_rodadas_competicao
        FOREIGN KEY (competicao_id) REFERENCES competicoes(id)
        ON DELETE CASCADE,

    -- Evita duplicar a mesma rodada da mesma competicao
    CONSTRAINT uq_rodada_competicao UNIQUE (competicao_id, numero)
) ENGINE=InnoDB;

-- -------------------------------------------------------------
-- Tabela: jogos
-- Cada partida entre dois times, dentro de uma rodada
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS jogos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_api INT NOT NULL UNIQUE,          -- ID do jogo na API (evita duplicar no reprocessamento)
    rodada_id INT NOT NULL,
    time_casa_id INT NOT NULL,
    time_visitante_id INT NOT NULL,
    gols_casa INT DEFAULT NULL,          -- NULL = jogo ainda nao aconteceu
    gols_visitante INT DEFAULT NULL,
    data_jogo DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL,         -- ex: 'FINALIZADO', 'AGENDADO'
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_jogos_rodada
        FOREIGN KEY (rodada_id) REFERENCES rodadas(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_jogos_time_casa
        FOREIGN KEY (time_casa_id) REFERENCES times(id)
        ON DELETE RESTRICT,

    CONSTRAINT fk_jogos_time_visitante
        FOREIGN KEY (time_visitante_id) REFERENCES times(id)
        ON DELETE RESTRICT,

    -- Um time nao pode jogar contra si mesmo
    CONSTRAINT chk_times_diferentes
        CHECK (time_casa_id != time_visitante_id),

    -- Evita o mesmo confronto duplicado na mesma rodada
    CONSTRAINT uq_jogo_rodada UNIQUE (rodada_id, time_casa_id, time_visitante_id)
) ENGINE=InnoDB;

-- -------------------------------------------------------------
-- Indices auxiliares para acelerar as consultas analiticas
-- -------------------------------------------------------------
CREATE INDEX idx_jogos_status ON jogos(status);
CREATE INDEX idx_jogos_time_casa ON jogos(time_casa_id);
CREATE INDEX idx_jogos_time_visitante ON jogos(time_visitante_id);
