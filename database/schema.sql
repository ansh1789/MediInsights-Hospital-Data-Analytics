-- ============================================================================
-- MediInsights: Normalized MySQL 8.0 Analytical Database Schema
-- Database: mediinsights_db
--
-- IMPORTANT:
--   Designed strictly for synthetic / de-identified healthcare analytics.
--   Do not store real patient PII or protected health information without
--   appropriate institutional security and compliance controls.
--
-- How to run (MySQL CLI):
--   mysql -u root -p < database/schema.sql
--
-- How to run (MySQL Workbench):
--   Open this file in MySQL Workbench and click the Execute (lightning) icon.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS mediinsights_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE mediinsights_db;

-- Drop view and tables in dependency-safe order if re-initializing
DROP VIEW IF EXISTS vw_hospital_admissions;
DROP TABLE IF EXISTS admissions;
DROP TABLE IF EXISTS medical_conditions;
DROP TABLE IF EXISTS departments;
DROP TABLE IF EXISTS patients;

-- 1. Dimension Table: Patients (unique fictional patient records)
CREATE TABLE patients (
    patient_id          VARCHAR(40)  NOT NULL,
    age                 SMALLINT     NULL,
    gender              VARCHAR(30)  NULL,
    insurance_provider  VARCHAR(100) NULL,
    created_at          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (patient_id),
    CONSTRAINT chk_patient_age CHECK (age IS NULL OR (age > 0 AND age <= 120))
) ENGINE=InnoDB;

-- 2. Dimension Table: Hospital Departments
CREATE TABLE departments (
    department_id       INT          NOT NULL AUTO_INCREMENT,
    department_name     VARCHAR(100) NOT NULL,
    PRIMARY KEY (department_id),
    UNIQUE KEY uq_department_name (department_name)
) ENGINE=InnoDB;

-- 3. Dimension Table: Medical Conditions
CREATE TABLE medical_conditions (
    condition_id        INT          NOT NULL AUTO_INCREMENT,
    condition_name      VARCHAR(120) NOT NULL,
    PRIMARY KEY (condition_id),
    UNIQUE KEY uq_condition_name (condition_name)
) ENGINE=InnoDB;

-- 4. Fact Table: Hospital Admissions
CREATE TABLE admissions (
    admission_id            VARCHAR(40)    NOT NULL,
    patient_id              VARCHAR(40)    NOT NULL,
    condition_id            INT            NULL,
    department_id           INT            NULL,
    admission_date          DATE           NULL,
    discharge_date          DATE           NULL,
    admission_type          VARCHAR(40)    NULL,
    length_of_stay_days     DECIMAL(6, 2)  NULL,
    billing_amount          DECIMAL(12, 2) NULL,
    blood_pressure_systolic DECIMAL(6, 2)  NULL,
    readmission_30_day      VARCHAR(10)    NULL,
    data_source             VARCHAR(50)    NOT NULL DEFAULT 'UPLOADED_OR_SYNTHETIC',
    PRIMARY KEY (admission_id),
    KEY idx_adm_patient (patient_id),
    KEY idx_adm_condition (condition_id),
    KEY idx_adm_department (department_id),
    KEY idx_adm_date (admission_date),
    KEY idx_adm_type (admission_type),
    CONSTRAINT fk_adm_patient
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_adm_condition
        FOREIGN KEY (condition_id) REFERENCES medical_conditions(condition_id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_adm_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

-- 5. Analyst-Friendly Joined View
CREATE VIEW vw_hospital_admissions AS
SELECT
    a.admission_id,
    a.patient_id,
    p.age,
    p.gender,
    p.insurance_provider,
    mc.condition_name       AS medical_condition,
    d.department_name       AS hospital_department,
    a.admission_date,
    a.discharge_date,
    a.admission_type,
    a.length_of_stay_days,
    a.billing_amount,
    a.blood_pressure_systolic,
    a.readmission_30_day,
    a.data_source
FROM admissions a
INNER JOIN patients p
    ON a.patient_id = p.patient_id
LEFT JOIN medical_conditions mc
    ON a.condition_id = mc.condition_id
LEFT JOIN departments d
    ON a.department_id = d.department_id;
