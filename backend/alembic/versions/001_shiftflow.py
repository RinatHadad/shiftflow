"""Initial schema. Runtime roles never own the tables."""

import os

from alembic import op

revision = "001"
down_revision = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE users (
        id uuid PRIMARY KEY, full_name varchar(120) NOT NULL CHECK(btrim(full_name)<>''),
        email varchar(254) NOT NULL CONSTRAINT uq_users_email UNIQUE CHECK(email=lower(btrim(email))),
        password_hash varchar(255) NOT NULL, system_role varchar(16) NOT NULL CHECK(system_role IN ('EMPLOYEE','HR_ADMIN','SHIFT_MANAGER')),
        is_active boolean NOT NULL DEFAULT true, locked_until timestamptz);
    CREATE TABLE failed_logins (id uuid PRIMARY KEY, user_id uuid NOT NULL REFERENCES users, attempted_at timestamptz NOT NULL);
    CREATE INDEX ix_failed_logins_user_id_attempted_at ON failed_logins(user_id, attempted_at);
    CREATE TABLE job_roles(id uuid PRIMARY KEY, name varchar(80) NOT NULL CHECK(btrim(name)<>''), is_active boolean NOT NULL DEFAULT true);
    CREATE UNIQUE INDEX uq_job_roles_name_lower ON job_roles(lower(name));
    CREATE TABLE user_job_roles(user_id uuid REFERENCES users, job_role_id uuid REFERENCES job_roles, PRIMARY KEY(user_id,job_role_id));
    CREATE INDEX ix_user_job_roles_job_role_id ON user_job_roles(job_role_id);
    CREATE TABLE scheduling_policy(id uuid PRIMARY KEY,
      min_rest_hours smallint NOT NULL CHECK(min_rest_hours BETWEEN 0 AND 24),
      weekly_hour_cap smallint NOT NULL CHECK(weekly_hour_cap BETWEEN 1 AND 80),
      lock_offset_hours smallint NOT NULL CHECK(lock_offset_hours BETWEEN 0 AND 168),
      updated_at timestamptz NOT NULL, updated_by uuid REFERENCES users);
    CREATE UNIQUE INDEX uq_scheduling_policy_singleton ON scheduling_policy ((true));
    CREATE TABLE weekly_schedules(id uuid PRIMARY KEY, week_start_date date NOT NULL CONSTRAINT uq_weekly_schedules_week_start_date UNIQUE CHECK(extract(dow FROM week_start_date)=0),
      status varchar(24) NOT NULL CHECK(status IN ('DRAFT','OPEN_FOR_AVAILABILITY','PUBLISHED','LOCKED','COMPLETED')),
      published_at timestamptz, weekly_hour_cap_at_publish smallint,
      CHECK((status IN ('DRAFT','OPEN_FOR_AVAILABILITY'))=(published_at IS NULL)),
      CHECK((published_at IS NULL)=(weekly_hour_cap_at_publish IS NULL)));
    CREATE INDEX ix_weekly_schedules_status ON weekly_schedules(status);
    CREATE TABLE shift_slots(id uuid PRIMARY KEY, weekly_schedule_id uuid NOT NULL REFERENCES weekly_schedules,
      start_time timestamptz NOT NULL, end_time timestamptz NOT NULL,
      required_job_role_id uuid NOT NULL REFERENCES job_roles, assigned_employee_id uuid REFERENCES users,
      assigned_via_override boolean NOT NULL DEFAULT false,
      CHECK(end_time>start_time AND end_time-start_time<=interval '24 hours'),
      CHECK(NOT assigned_via_override OR assigned_employee_id IS NOT NULL));
    CREATE INDEX ix_shift_slots_weekly_schedule_id_start_time ON shift_slots(weekly_schedule_id,start_time);
    CREATE INDEX ix_shift_slots_assigned_employee_id_start_time ON shift_slots(assigned_employee_id,start_time);
    CREATE INDEX ix_shift_slots_required_job_role_id_start_time ON shift_slots(required_job_role_id,start_time);
    CREATE TABLE availability_submissions(id uuid PRIMARY KEY, shift_slot_id uuid NOT NULL REFERENCES shift_slots ON DELETE CASCADE, employee_id uuid NOT NULL REFERENCES users,
      is_available boolean NOT NULL, submitted_at timestamptz NOT NULL, CONSTRAINT uq_availability_submissions_employee_slot UNIQUE(employee_id, shift_slot_id));
    CREATE INDEX ix_availability_submissions_shift_slot_id ON availability_submissions(shift_slot_id);
    CREATE TABLE handoff_offers(id uuid PRIMARY KEY,shift_slot_id uuid NOT NULL REFERENCES shift_slots,offering_employee_id uuid NOT NULL REFERENCES users,
      claimant_id uuid REFERENCES users, reviewed_by_id uuid REFERENCES users, status varchar(10) NOT NULL CHECK(status IN ('OPEN','CLAIMED','APPROVED','REJECTED','CANCELLED','EXPIRED')),
      created_at timestamptz NOT NULL,resolved_at timestamptz,rejection_reason varchar(500),cancellation_source varchar(8) CHECK(cancellation_source IN ('EMPLOYEE','SYSTEM')),
      CHECK(claimant_id IS NULL OR claimant_id<>offering_employee_id),CHECK(status<>'OPEN' OR claimant_id IS NULL),
      CHECK(status NOT IN ('CLAIMED','APPROVED','REJECTED') OR claimant_id IS NOT NULL),
      CHECK(rejection_reason IS NULL OR status='REJECTED'),CHECK((status='CANCELLED')=(cancellation_source IS NOT NULL)));
    CREATE UNIQUE INDEX uq_handoff_offers_active_slot ON handoff_offers(shift_slot_id) WHERE status IN ('OPEN','CLAIMED');
    CREATE TABLE public_holidays(id uuid PRIMARY KEY, holiday_date date NOT NULL CONSTRAINT uq_public_holidays_date UNIQUE,name varchar(200) NOT NULL,fetched_at timestamptz NOT NULL);
    CREATE TABLE holiday_retrievals(calendar_year smallint PRIMARY KEY CHECK(calendar_year BETWEEN 2000 AND 2100),last_attempt_at timestamptz NOT NULL,last_attempt_succeeded boolean NOT NULL,last_success_at timestamptz);
    CREATE TABLE publication_override_employees(weekly_schedule_id uuid REFERENCES weekly_schedules,employee_id uuid REFERENCES users,PRIMARY KEY(weekly_schedule_id,employee_id));
    CREATE TABLE audit_log_entries(id uuid PRIMARY KEY,seq bigint GENERATED ALWAYS AS IDENTITY UNIQUE, timestamp_utc timestamptz NOT NULL, actor_type varchar(6) NOT NULL CHECK(actor_type IN ('USER','SYSTEM')),actor_user_id uuid REFERENCES users,
     action varchar(32) NOT NULL CHECK(action IN ('SCHEDULE_PUBLISHED','SCHEDULE_LOCKED','SCHEDULE_COMPLETED','HANDOFF_APPROVED','HANDOFF_REJECTED','HANDOFF_CANCELLED','HANDOFF_EXPIRED','EMERGENCY_OVERRIDE','SCHEDULING_POLICY_UPDATED')),
     entity_type varchar(20) NOT NULL CHECK(entity_type IN ('WEEKLY_SCHEDULE','SHIFT_SLOT','HANDOFF_OFFER','SCHEDULING_POLICY')),entity_id uuid NOT NULL,details jsonb NOT NULL,CHECK((actor_type='USER')=(actor_user_id IS NOT NULL)));
    CREATE UNIQUE INDEX uq_audit_once_per_entity ON audit_log_entries(entity_type, entity_id,action) WHERE action IN ('SCHEDULE_PUBLISHED','SCHEDULE_LOCKED','SCHEDULE_COMPLETED','HANDOFF_EXPIRED');
    CREATE INDEX ix_audit_log_entries_timestamp_utc_seq ON audit_log_entries(timestamp_utc DESC,seq DESC);
    """)
    quote = op.get_bind().dialect.identifier_preparer.quote_identifier
    app, reader = quote(os.environ["POSTGRES_USER"]), quote(os.environ["MCP_DB_USER"])
    op.execute(f"""
        GRANT SELECT, INSERT, UPDATE ON users, job_roles, scheduling_policy, weekly_schedules, availability_submissions, handoff_offers, holiday_retrievals TO {app};
        GRANT SELECT, INSERT, DELETE ON failed_logins, user_job_roles TO {app};
        GRANT SELECT, INSERT, UPDATE, DELETE ON shift_slots, public_holidays TO {app};
        GRANT SELECT, INSERT ON audit_log_entries, publication_override_employees TO {app};
        GRANT SELECT ON job_roles,user_job_roles,scheduling_policy,weekly_schedules,shift_slots TO {reader};
    """)


def downgrade() -> None:
    op.execute(
        """DROP TABLE audit_log_entries, publication_override_employees, holiday_retrievals, public_holidays, handoff_offers, availability_submissions, shift_slots, weekly_schedules, scheduling_policy, user_job_roles, job_roles, failed_logins, users"""
    )
