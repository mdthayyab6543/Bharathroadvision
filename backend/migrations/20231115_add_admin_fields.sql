-- Migration to add admin review/maintenance fields and activity log table
-- Idempotent: each ALTER is guarded by checking column existence via PRAGMA in the Python runner.
-- No direct DDL here; the Python script performs conditional ALTERs.

-- Placeholder file to keep migration versioning; actual logic in run_admin_migration.py
