-- NYC 311 Big Data Project - PostgreSQL schema

CREATE TABLE IF NOT EXISTS raw_311_requests (
    request_id BIGINT PRIMARY KEY,
    payload JSONB NOT NULL,
    extracted_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS clean_311_requests (
    request_id BIGINT PRIMARY KEY,
    created_at TIMESTAMP NOT NULL,
    closed_at TIMESTAMP NOT NULL,
    agency VARCHAR(40) NOT NULL,
    complaint_type TEXT NOT NULL,
    descriptor TEXT NOT NULL,
    location_type TEXT NOT NULL,
    incident_zip VARCHAR(20) NOT NULL,
    city VARCHAR(100) NOT NULL,
    borough VARCHAR(30) NOT NULL,
    channel VARCHAR(40) NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    created_year SMALLINT NOT NULL,
    created_month SMALLINT NOT NULL CHECK (created_month BETWEEN 1 AND 12),
    month_name VARCHAR(3) NOT NULL,
    day_of_week VARCHAR(12) NOT NULL,
    created_hour SMALLINT NOT NULL CHECK (created_hour BETWEEN 0 AND 23),
    resolution_hours DOUBLE PRECISION NOT NULL CHECK (resolution_hours >= 0),
    is_map_valid BOOLEAN NOT NULL,
    modelling_eligible BOOLEAN NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS model_predictions (
    request_id BIGINT PRIMARY KEY REFERENCES clean_311_requests(request_id) ON DELETE CASCADE,
    actual_resolution_hours DOUBLE PRECISION NOT NULL,
    predicted_resolution_hours DOUBLE PRECISION NOT NULL,
    absolute_error_hours DOUBLE PRECISION NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    split_name VARCHAR(20) NOT NULL DEFAULT 'test',
    generated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_clean_311_created_at ON clean_311_requests(created_at);
CREATE INDEX IF NOT EXISTS idx_clean_311_borough ON clean_311_requests(borough);
CREATE INDEX IF NOT EXISTS idx_clean_311_agency ON clean_311_requests(agency);
CREATE INDEX IF NOT EXISTS idx_clean_311_complaint ON clean_311_requests(complaint_type);

CREATE OR REPLACE VIEW vw_311_analytics AS
SELECT
    c.request_id,
    c.created_at,
    c.closed_at,
    c.agency,
    c.complaint_type,
    c.descriptor,
    c.location_type,
    c.incident_zip,
    c.city,
    c.borough,
    c.channel,
    c.latitude,
    c.longitude,
    c.created_year,
    c.created_month,
    c.month_name,
    c.day_of_week,
    c.created_hour,
    c.resolution_hours,
    c.is_map_valid,
    c.modelling_eligible,
    p.actual_resolution_hours,
    p.predicted_resolution_hours,
    p.absolute_error_hours,
    p.model_name
FROM clean_311_requests c
LEFT JOIN model_predictions p USING (request_id);
