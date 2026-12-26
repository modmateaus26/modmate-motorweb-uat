-- Run as a database owner in the approved production database.
-- No ownership of the database, public schema, or other applications is granted.
BEGIN;
CREATE SCHEMA IF NOT EXISTS stb_builds;
REVOKE ALL ON SCHEMA stb_builds FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA stb_builds TO stb_builds;
COMMIT;
