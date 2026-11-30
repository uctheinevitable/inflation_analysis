-- =============================================================================
-- 01_views.sql - run this in SSMS after importing the CSV files from
-- data/processed/ into the "inflation" database.
--
-- Expected tables (imported by you from CSV, exact names):
--   cpi_long, cpi_combined, fx_daily, fx_monthly,
--   survey_households, survey_rounds_index
--
-- This script creates all analysis VIEWS. All heavy lifting (alignment JOINs,
-- PERCENTILE_CONT medians, group aggregations) happens in SQL Server here.
-- The notebooks (02-06) only SELECT from these views.
--
-- Every column is wrapped in TRY_CAST so the views work no matter how the
-- Import Wizard typed the CSV columns (nvchar or numeric).
-- Safe to re-run: CREATE OR ALTER replaces each view.
-- =============================================================================

-- Enriched households: every household joined to CPI and FX at its survey month.
GO
CREATE OR ALTER VIEW dbo.v_households_enriched AS
SELECT
    TRY_CAST(h.sr_no AS INT)                AS sr_no,
    h.round_no,
    h.round_label,
    TRY_CAST(h.survey_date AS DATE)         AS survey_date,
    h.city_name,
    h.gender,
    h.age_group,
    h.occupation,
    TRY_CAST(h.view_current_num AS FLOAT)   AS view_current_num,
    TRY_CAST(h.high_expectation AS INT)     AS high_expectation,
    TRY_CAST(c.[general] AS FLOAT)          AS cpi_yoy_at_survey,
    TRY_CAST(c.food_bev AS FLOAT)           AS food_bev_at_survey,
    TRY_CAST(c.fuel_light AS FLOAT)         AS fuel_light_at_survey,
    TRY_CAST(c.housing AS FLOAT)            AS housing_at_survey,
    TRY_CAST(c.health AS FLOAT)             AS health_at_survey,
    TRY_CAST(c.education AS FLOAT)          AS education_at_survey,
    TRY_CAST(c.transport_comm AS FLOAT)     AS transport_comm_at_survey,
    TRY_CAST(c.clothing_footwear AS FLOAT)  AS clothing_footwear_at_survey,
    TRY_CAST(c.pan_tobacco AS FLOAT)        AS pan_tobacco_at_survey,
    TRY_CAST(c.misc AS FLOAT)               AS misc_at_survey,
    TRY_CAST(f.usd AS FLOAT)               AS usd_inr_at_survey,
    TRY_CAST(f.usd_yoy_dep AS FLOAT)        AS usd_yoy_dep_at_survey,
    TRY_CAST(h.view_current_num AS FLOAT) - TRY_CAST(c.[general] AS FLOAT) AS gap_vs_actual
FROM dbo.survey_households h
INNER JOIN dbo.cpi_combined c
        ON TRY_CAST(c.[date] AS DATE) = TRY_CAST(h.survey_date AS DATE)
LEFT JOIN dbo.fx_monthly f
        ON TRY_CAST(f.month_end AS DATE) = TRY_CAST(h.survey_date AS DATE)
WHERE TRY_CAST(h.view_current_num AS FLOAT) IS NOT NULL
  AND TRY_CAST(c.[general] AS FLOAT) IS NOT NULL;
GO

-- One row per survey round: medians via PERCENTILE_CONT + macro context.
CREATE OR ALTER VIEW dbo.v_rounds_macro AS
SELECT DISTINCT
    e.survey_date,
    e.round_no,
    e.round_label,
    COUNT(*) OVER (PARTITION BY e.survey_date, e.round_no, e.round_label)          AS n_households,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.view_current_num)
        OVER (PARTITION BY e.survey_date, e.round_no, e.round_label)               AS median_expectation,
    AVG(e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_no, e.round_label) AS mean_expectation,
    MAX(e.cpi_yoy_at_survey) OVER (PARTITION BY e.survey_date, e.round_no, e.round_label) AS cpi_yoy_at_survey,
    MAX(e.food_bev_at_survey) OVER (PARTITION BY e.survey_date, e.round_no, e.round_label) AS food_bev_at_survey,
    MAX(e.usd_inr_at_survey) OVER (PARTITION BY e.survey_date, e.round_no, e.round_label) AS usd_inr_at_survey,
    MAX(e.usd_yoy_dep_at_survey) OVER (PARTITION BY e.survey_date, e.round_no, e.round_label) AS usd_yoy_dep_at_survey,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.gap_vs_actual)
        OVER (PARTITION BY e.survey_date, e.round_no, e.round_label)               AS median_gap,
    AVG(e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_no, e.round_label) AS mean_gap,
    AVG(CAST(e.high_expectation AS FLOAT)) OVER (PARTITION BY e.survey_date, e.round_no, e.round_label) * 100.0 AS share_high_expectation
FROM dbo.v_households_enriched e;
GO

-- Q3 panel: bimonthly expectations alongside macro variables.
CREATE OR ALTER VIEW dbo.v_bimonthly_timeseries AS
SELECT DISTINCT
    e.survey_date,
    e.round_no,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_no) AS median_expectation,
    AVG(e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_no)          AS mean_expectation,
    AVG(CAST(e.high_expectation AS FLOAT)) OVER (PARTITION BY e.survey_date, e.round_no) * 100.0 AS share_high_expectation,
    MAX(e.cpi_yoy_at_survey) OVER (PARTITION BY e.survey_date, e.round_no)        AS cpi_yoy,
    MAX(e.food_bev_at_survey) OVER (PARTITION BY e.survey_date, e.round_no)       AS food_bev,
    MAX(e.fuel_light_at_survey) OVER (PARTITION BY e.survey_date, e.round_no)     AS fuel_light,
    MAX(e.housing_at_survey) OVER (PARTITION BY e.survey_date, e.round_no)        AS housing,
    MAX(e.health_at_survey) OVER (PARTITION BY e.survey_date, e.round_no)         AS health,
    MAX(e.education_at_survey) OVER (PARTITION BY e.survey_date, e.round_no)      AS education,
    MAX(e.usd_yoy_dep_at_survey) OVER (PARTITION BY e.survey_date, e.round_no)   AS usd_yoy_dep,
    MAX(e.usd_inr_at_survey) OVER (PARTITION BY e.survey_date, e.round_no)        AS usd_inr
FROM dbo.v_households_enriched e;
GO

-- Monthly macro table for forecasting (CPI joined to FX).
CREATE OR ALTER VIEW dbo.v_monthly_macro AS
SELECT
    TRY_CAST(c.[date] AS DATE)      AS [date],
    TRY_CAST(c.[general] AS FLOAT)  AS [general],
    TRY_CAST(c.food_bev AS FLOAT)   AS food_bev,
    TRY_CAST(c.pan_tobacco AS FLOAT) AS pan_tobacco,
    TRY_CAST(c.clothing_footwear AS FLOAT) AS clothing_footwear,
    TRY_CAST(c.housing AS FLOAT)    AS housing,
    TRY_CAST(c.fuel_light AS FLOAT) AS fuel_light,
    TRY_CAST(c.health AS FLOAT)     AS health,
    TRY_CAST(c.education AS FLOAT)  AS education,
    TRY_CAST(c.transport_comm AS FLOAT) AS transport_comm,
    TRY_CAST(c.misc AS FLOAT)       AS misc,
    TRY_CAST(f.usd AS FLOAT)        AS usd,
    TRY_CAST(f.usd_yoy_dep AS FLOAT) AS usd_yoy_dep
FROM dbo.cpi_combined c
LEFT JOIN dbo.fx_monthly f
       ON TRY_CAST(f.month_end AS DATE) = TRY_CAST(c.[date] AS DATE)
WHERE TRY_CAST(c.[general] AS FLOAT) IS NOT NULL;
GO

-- Q1 gap per round.
CREATE OR ALTER VIEW dbo.v_q1_by_round AS
SELECT DISTINCT
    e.survey_date,
    e.round_label,
    COUNT(*) OVER (PARTITION BY e.survey_date, e.round_label) AS n_households,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label) AS median_expectation,
    AVG(e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label)  AS mean_expectation,
    MAX(e.cpi_yoy_at_survey) OVER (PARTITION BY e.survey_date, e.round_label) AS cpi_yoy_at_survey,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label) AS median_gap,
    AVG(e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label)     AS mean_gap,
    AVG(CAST(e.high_expectation AS FLOAT)) OVER (PARTITION BY e.survey_date, e.round_label) * 100.0 AS share_high_expectation
FROM dbo.v_households_enriched e;
GO

-- Q1 gap by age group (one row per round x age group).
CREATE OR ALTER VIEW dbo.v_q1_by_age AS
SELECT DISTINCT
    e.survey_date, e.round_label, e.age_group,
    COUNT(*) OVER (PARTITION BY e.survey_date, e.round_label, e.age_group) AS n,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label, e.age_group) AS median_expectation,
    AVG(e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label, e.age_group) AS mean_expectation,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label, e.age_group) AS median_gap,
    AVG(e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label, e.age_group) AS mean_gap,
    AVG(CAST(e.high_expectation AS FLOAT)) OVER (PARTITION BY e.survey_date, e.round_label, e.age_group) * 100.0 AS share_high_expectation,
    MAX(e.cpi_yoy_at_survey) OVER (PARTITION BY e.survey_date, e.round_label, e.age_group) AS cpi_yoy_at_survey
FROM dbo.v_households_enriched e
WHERE e.age_group IS NOT NULL;
GO

-- Q1 gap by gender.
CREATE OR ALTER VIEW dbo.v_q1_by_gender AS
SELECT DISTINCT
    e.survey_date, e.round_label, e.gender,
    COUNT(*) OVER (PARTITION BY e.survey_date, e.round_label, e.gender) AS n,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label, e.gender) AS median_expectation,
    AVG(e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label, e.gender) AS mean_expectation,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label, e.gender) AS median_gap,
    AVG(e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label, e.gender) AS mean_gap,
    AVG(CAST(e.high_expectation AS FLOAT)) OVER (PARTITION BY e.survey_date, e.round_label, e.gender) * 100.0 AS share_high_expectation,
    MAX(e.cpi_yoy_at_survey) OVER (PARTITION BY e.survey_date, e.round_label, e.gender) AS cpi_yoy_at_survey
FROM dbo.v_households_enriched e
WHERE e.gender IS NOT NULL;
GO

-- Q1 gap by occupation.
CREATE OR ALTER VIEW dbo.v_q1_by_occupation AS
SELECT DISTINCT
    e.survey_date, e.round_label, e.occupation,
    COUNT(*) OVER (PARTITION BY e.survey_date, e.round_label, e.occupation) AS n,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label, e.occupation) AS median_expectation,
    AVG(e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label, e.occupation) AS mean_expectation,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label, e.occupation) AS median_gap,
    AVG(e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label, e.occupation) AS mean_gap,
    AVG(CAST(e.high_expectation AS FLOAT)) OVER (PARTITION BY e.survey_date, e.round_label, e.occupation) * 100.0 AS share_high_expectation,
    MAX(e.cpi_yoy_at_survey) OVER (PARTITION BY e.survey_date, e.round_label, e.occupation) AS cpi_yoy_at_survey
FROM dbo.v_households_enriched e
WHERE e.occupation IS NOT NULL;
GO

-- Q1 gap by city.
CREATE OR ALTER VIEW dbo.v_q1_by_city AS
SELECT DISTINCT
    e.survey_date, e.round_label, e.city_name,
    COUNT(*) OVER (PARTITION BY e.survey_date, e.round_label, e.city_name) AS n,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label, e.city_name) AS median_expectation,
    AVG(e.view_current_num) OVER (PARTITION BY e.survey_date, e.round_label, e.city_name) AS mean_expectation,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label, e.city_name) AS median_gap,
    AVG(e.gap_vs_actual) OVER (PARTITION BY e.survey_date, e.round_label, e.city_name) AS mean_gap,
    AVG(CAST(e.high_expectation AS FLOAT)) OVER (PARTITION BY e.survey_date, e.round_label, e.city_name) * 100.0 AS share_high_expectation,
    MAX(e.cpi_yoy_at_survey) OVER (PARTITION BY e.survey_date, e.round_label, e.city_name) AS cpi_yoy_at_survey
FROM dbo.v_households_enriched e
WHERE e.city_name IS NOT NULL;
GO

PRINT 'All views created: v_households_enriched, v_rounds_macro, v_bimonthly_timeseries,';
PRINT 'v_monthly_macro, v_q1_by_round, v_q1_by_age, v_q1_by_gender, v_q1_by_occupation, v_q1_by_city.';
GO

-- Quick smoke test: each row count should be > 0.
SELECT 'v_households_enriched' AS view_name, COUNT(*) AS n FROM dbo.v_households_enriched
UNION ALL SELECT 'v_rounds_macro', COUNT(*) FROM dbo.v_rounds_macro
UNION ALL SELECT 'v_bimonthly_timeseries', COUNT(*) FROM dbo.v_bimonthly_timeseries
UNION ALL SELECT 'v_monthly_macro', COUNT(*) FROM dbo.v_monthly_macro
UNION ALL SELECT 'v_q1_by_round', COUNT(*) FROM dbo.v_q1_by_round
UNION ALL SELECT 'v_q1_by_age', COUNT(*) FROM dbo.v_q1_by_age
UNION ALL SELECT 'v_q1_by_gender', COUNT(*) FROM dbo.v_q1_by_gender
UNION ALL SELECT 'v_q1_by_occupation', COUNT(*) FROM dbo.v_q1_by_occupation
UNION ALL SELECT 'v_q1_by_city', COUNT(*) FROM dbo.v_q1_by_city;
GO
