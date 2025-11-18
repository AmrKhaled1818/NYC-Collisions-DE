-- Performance indexes for fast filtering and queries
CREATE INDEX
IF NOT EXISTS idx_borough ON collisions
(borough);
CREATE INDEX
IF NOT EXISTS idx_crash_datetime_brin ON collisions USING BRIN
(crash_datetime);
CREATE INDEX
IF NOT EXISTS idx_injury ON collisions
(person_injury);
CREATE INDEX
IF NOT EXISTS idx_person_sex ON collisions
(person_sex);
CREATE INDEX
IF NOT EXISTS idx_vehicle_type_code1 ON collisions
(vehicle_type_code1);
CREATE INDEX
IF NOT EXISTS idx_contributing_factor_v1 ON collisions
(contributing_factor_v1);
CREATE INDEX
IF NOT EXISTS idx_crash_date ON collisions
(crash_date);
CREATE INDEX
IF NOT EXISTS idx_hour_of_day ON collisions
(hour_of_day);
CREATE INDEX
IF NOT EXISTS idx_day_of_week ON collisions
(day_of_week);
CREATE INDEX
IF NOT EXISTS idx_zip_code ON collisions
(zip_code);
