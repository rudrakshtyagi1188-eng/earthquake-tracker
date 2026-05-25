-- ============================================================
--  EARTHQUAKE TRACKER - COMPLETE DATABASE SETUP
-- ============================================================

CREATE DATABASE IF NOT EXISTS earthquake_db;
USE earthquake_db;

-- ─────────────────────────────────────────────
--  DROP ORDER (respect foreign keys)
-- ─────────────────────────────────────────────
DROP TABLE IF EXISTS Auto_Alerts;
DROP TABLE IF EXISTS User_Activity_Log;
DROP TABLE IF EXISTS Alert_Filters;
DROP TABLE IF EXISTS Saved_Earthquakes;
DROP TABLE IF EXISTS earthquakes;
DROP TABLE IF EXISTS Users;
DROP TABLE IF EXISTS Fault_Lines;

-- ─────────────────────────────────────────────
--  1. USERS TABLE
-- ─────────────────────────────────────────────
CREATE TABLE Users (
    user_id    INT AUTO_INCREMENT PRIMARY KEY,
    username   VARCHAR(80)  NOT NULL UNIQUE,
    email      VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(256) NOT NULL,
    role       ENUM('admin','user') DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────────
--  2. EARTHQUAKES TABLE
-- ─────────────────────────────────────────────
CREATE TABLE earthquakes (
    id          VARCHAR(50) PRIMARY KEY,
    place       VARCHAR(255),
    magnitude   FLOAT,
    depth       FLOAT,
    latitude    FLOAT,
    longitude   FLOAT,
    occurred_at DATETIME,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────────
--  3. SAVED EARTHQUAKES (Many-to-Many junction)
-- ─────────────────────────────────────────────
CREATE TABLE Saved_Earthquakes (
    save_id    INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT         NOT NULL,
    eq_id      VARCHAR(50) NOT NULL,
    saved_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_eq (user_id, eq_id),
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (eq_id)   REFERENCES earthquakes(id) ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
--  4. ALERT FILTERS (One-to-Many: user → filters)
-- ─────────────────────────────────────────────
CREATE TABLE Alert_Filters (
    filter_id        INT AUTO_INCREMENT PRIMARY KEY,
    user_id          INT          NOT NULL,
    min_magnitude    FLOAT        NOT NULL DEFAULT 4.0,
    location_keyword VARCHAR(100) DEFAULT NULL,
    is_active        TINYINT(1)   DEFAULT 1,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
--  5. USER ACTIVITY LOG (One-to-Many: user → logs)
-- ─────────────────────────────────────────────
CREATE TABLE User_Activity_Log (
    log_id     INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT          NOT NULL,
    action     VARCHAR(255) NOT NULL,
    ip_address VARCHAR(45)  DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
--  6. AUTO ALERTS TABLE
-- ─────────────────────────────────────────────
CREATE TABLE Auto_Alerts (
    alert_id   INT AUTO_INCREMENT PRIMARY KEY,
    eq_id      VARCHAR(50) NOT NULL,
    magnitude  FLOAT       NOT NULL,
    place      VARCHAR(255),
    triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (eq_id) REFERENCES earthquakes(id) ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
--  7. FAULT LINES TABLE (for spatial queries)
-- ─────────────────────────────────────────────
CREATE TABLE Fault_Lines (
    fault_id  INT AUTO_INCREMENT PRIMARY KEY,
    name      VARCHAR(100) NOT NULL,
    latitude  FLOAT        NOT NULL,
    longitude FLOAT        NOT NULL,
    region    VARCHAR(100)
);

-- Seed fault line data
INSERT INTO Fault_Lines (name, latitude, longitude, region) VALUES
('San Andreas Fault',      36.9859, -121.5005, 'California, USA'),
('Himalayan Frontal Thrust',28.0000,  84.0000,  'Nepal/India'),
('Anatolian Fault',         40.7500,  33.0000,  'Turkey'),
('Cascadia Subduction Zone',46.2000, -123.0000, 'Pacific Northwest, USA'),
('New Madrid Seismic Zone', 36.5637,  -89.5901, 'Missouri, USA'),
('Alpine Fault',           -44.0000, 170.0000,  'New Zealand'),
('Dead Sea Transform',      31.5000,  35.5000,  'Middle East'),
('Sumatra-Andaman Zone',     3.3167,  95.8500,  'Indonesia');

-- ─────────────────────────────────────────────
--  8. TRIGGER: Auto-alert on magnitude > 6.5
-- ─────────────────────────────────────────────
DELIMITER $$

CREATE TRIGGER trg_auto_alert_high_magnitude
AFTER INSERT ON earthquakes
FOR EACH ROW
BEGIN
    IF NEW.magnitude > 6.5 THEN
        INSERT INTO Auto_Alerts (eq_id, magnitude, place)
        VALUES (NEW.id, NEW.magnitude, NEW.place);
    END IF;
END$$

DELIMITER ;

-- ─────────────────────────────────────────────
--  Verify setup
-- ─────────────────────────────────────────────
SELECT 'Database setup complete!' AS status;
SHOW TABLES;
