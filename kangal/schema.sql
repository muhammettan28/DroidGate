-- PostgreSQL schema of the DroidGate prediction log.
-- Create the database first, e.g.  createdb kangal  then  psql -d kangal -f schema.sql

CREATE TABLE IF NOT EXISTS scanned (
    id                    SERIAL PRIMARY KEY,
    file_name             TEXT NOT NULL,
    path                  TEXT,
    sha_value             VARCHAR(64) NOT NULL,
    file_size_mb          NUMERIC,
    vis_prob              NUMERIC,          -- p_v, visualization branch
    static_prob           NUMERIC,          -- p_s, static branch (1 = fail-closed)
    hybrid_prob           NUMERIC,          -- p_e = 0.5 p_s + 0.5 p_v
    predicted_label       BOOLEAN NOT NULL, -- p_e >= 0.5
    malicious_count       INTEGER,          -- VirusTotal engines flagging the APK
    vt_result             BOOLEAN,          -- malicious_count >= 1
    no_vt_result          BOOLEAN DEFAULT FALSE,
    is_added_dataset      BOOLEAN DEFAULT FALSE,  -- copied to the archive
    notified              BOOLEAN DEFAULT FALSE,
    detection_date        TIMESTAMP,        -- APK found in the intake directory
    start_prediction_date TIMESTAMP,        -- processing started
    end_prediction_date   TIMESTAMP,        -- VirusTotal lookup and archiving done
    scan_date             TIMESTAMP DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_scanned_sha ON scanned (sha_value);
CREATE INDEX IF NOT EXISTS idx_scanned_file ON scanned (file_name);

CREATE TABLE IF NOT EXISTS antivirus_results (
    id             SERIAL PRIMARY KEY,
    scanned_id     INTEGER REFERENCES scanned (id) ON DELETE CASCADE,
    sha_hash       VARCHAR(64) NOT NULL,
    antivirus_name TEXT NOT NULL,
    av_result      TEXT                     -- malicious, undetected, ...
);
CREATE INDEX IF NOT EXISTS idx_av_sha ON antivirus_results (sha_hash);
