-- Enable extensions
CREATE EXTENSION
IF NOT EXISTS postgis;

-- Create the table
CREATE TABLE collisions
(
    collision_id BIGINT,
    person_id TEXT,
    crash_datetime TIMESTAMP,
    crash_date DATE,
    crash_time TIME,
    crash_month_year TEXT,
    hour_of_day SMALLINT,
    borough TEXT,
    zip_code TEXT,
    on_street_name TEXT,
    cross_street_name TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    person_age SMALLINT,
    person_sex TEXT,
    person_injury TEXT,
    ped_role TEXT,
    bodily_injury TEXT,
    safety_equipment TEXT,
    emotional_status TEXT,
    ejection TEXT,
    position_in_vehicle TEXT,
    person_type TEXT,
    contributing_factor_v1 TEXT,
    contributing_factor_v2 TEXT,
    vehicle_type_code1 TEXT,
    vehicle_type_code2 TEXT,
    vehicle_id BIGINT,
    number_persons_injured SMALLINT,
    number_persons_killed SMALLINT,
    number_ped_injured SMALLINT,
    number_ped_killed SMALLINT,
    number_cyclist_injured SMALLINT,
    number_cyclist_killed SMALLINT,
    number_motorist_injured SMALLINT,
    number_motorist_killed SMALLINT,
    day_of_week TEXT,
    time_bucket TEXT,
    location TEXT,
    complaint TEXT
);

