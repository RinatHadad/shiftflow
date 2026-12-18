import { useState, type ReactNode } from "react";
import {
  ApiError,
  type Finding,
  type Person,
  type Slot,
  useChange,
} from "../api/client";
import { label, dateLabel, timeLabel } from "../lib/dates";

export function Brand() {
  return (
    <div className="brand">
      <svg viewBox="0 0 40 40" fill="none" aria-hidden="true">
        <path
          fill="currentColor"
          d="M15 3h22L27 14H5zM13 16h22L25 27H3zM11 29h15l-7 8H4z"
        />
      </svg>
      ShiftFlow
    </div>
  );
}
const paths = {
  schedule: "M4 5h16v16H4z M4 10h16 M8 3v4M16 3v4M8 14h2M14 14h2M8 17h2",
  handoffs: "M3 7h17l-4-4M21 17H4l4 4M20 7l-4 4M4 17l4-4",
  hours: "M21 12a9 9 0 1 0-18 0 9 9 0 1 0 18 0M12 6v6l4 2",
  audit: "M6 3h12v18H6z M9 8h6 M9 12h6M9 16h4",
  policy:
    "M3 7h6m4 0h8M3 17h10m4 0h4M13 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0M17 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  roles: "M3 7h18v14H3z M8 7V4h8v3 M3 12h18 M10 12v2h4v-2",
  people:
    "M15 21v-3a6 5 0 0 0-12 0v3 M13 7a4 4 0 1 0-8 0 4 4 0 1 0 8 0M17 5a3 3 0 0 1 0 6M18 14q4 1 3 6",
  logout: "M10 4H4v16h6M9 12h12l-4-4M21 12l-4 4",
  plus: "M4 12h16M12 4v16",
  arrow: "M4 12h16l-6-6M20 12l-6 6",
};
export function Icon({ name }: { name: keyof typeof paths }) {
  return (
    <svg
      aria-hidden="true"
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[name]} />
    </svg>
  );
}
export function State({ value }: { value: string }) {
  return (
    <span className={"state " + value}>
      {value === "OPEN_FOR_AVAILABILITY" ? "Availability open" : label(value)}
    </span>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="empty">
      <Icon name="schedule" />
      <p>{children}</p>
    </div>
  );
}
export function Problem({ error }: { error: Error | null }) {
  return error ? (
    <p role="alert" className="notice bad">
      {error.message}
    </p>
  ) : null;
}
export function SlotInfo({ slot, zone }: { slot: Slot; zone: string }) {
  return (
    <div className="grow">
      <small>
        {dateLabel(slot.start_date, true)} · {slot.required_job_role.name}
        {slot.is_holiday_shift ? " · Holiday" : ""}
      </small>
      <h3>
        {timeLabel(slot.start_time, zone)} – {timeLabel(slot.end_time, zone)}
        {timeLabel(slot.end_time, zone) <= timeLabel(slot.start_time, zone)
          ? " +1d"
          : ""}
      </h3>
    </div>
  );
}
export function Findings({
  items,
  people,
  slots = [],
  zone = "Asia/Jerusalem",
}: {
  items: Finding[];
  people: Person[];
  slots?: Slot[];
  zone?: string;
}) {
  return items.length ? (
    <div className="notice warn">
      <b>Review before proceeding</b>
      {items.map((v, i) => (
        <p key={i}>
          {people.find((p) => p.id === v.employee_id)?.full_name} ·{" "}
          {v.rule_code}
          {v.limit_hours !== undefined
            ? " · " +
              v.measured_hours?.toFixed(2) +
              " h / " +
              v.limit_hours +
              " h"
            : ""}{" "}
          {v.shift_slot_ids
            .map((id) => slots.find((s) => s.id === id))
            .map(
              (s) =>
                s && (
                  <span key={s.id}>
                    {" "}
                    · {dateLabel(s.start_date, true)}{" "}
                    {timeLabel(s.start_time, zone)}
                  </span>
                ),
            )}
        </p>
      ))}
    </div>
  ) : null;
}
export function Feedback({
  change,
  people = [],
  slots = [],
  zone,
  allow = false,
}: {
  change: ReturnType<typeof useChange>;
  people?: Person[];
  slots?: Slot[];
  zone?: string;
  allow?: boolean;
}) {
  const [reason, setReason] = useState("");
  const error = change.error;
  const failed = error instanceof ApiError ? error : null;
  const codes = [...new Set(failed?.violations.map((v) => v.rule_code))];
  const retry = change.variables;
  const emergency =
    allow &&
    retry &&
    (codes.length > 0 || failed?.message.startsWith("Locked schedule"));
  return (
    <>
      <Problem error={error} />
      {failed && (
        <Findings
          items={failed.violations}
          people={people}
          slots={slots}
          zone={zone}
        />
      )}
      {emergency && (
        <details className="panel">
          <summary>Apply emergency override</summary>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              change.mutate({
                ...retry,
                body: {
                  ...retry.body,
                  override: {
                    confirmed: true,
                    justification: reason,
                    rule_codes: codes,
                  },
                },
              });
              setReason("");
            }}
          >
            <label>
              Operational justification
              <textarea
                required
                value={reason}
                maxLength={500}
                onChange={(e) => setReason(e.target.value)}
              />
              {reason.length} / 500
            </label>
            <label>
              <input type="checkbox" required /> I confirm this emergency action
              will be audited.
            </label>
            <button disabled={!reason.trim()}>Confirm override</button>
          </form>
        </details>
      )}
      {change.data?.availability_warnings?.length ? (
        <div className="notice warn" role="status">
          {change.data.availability_warnings.map((warning) => (
            <p key={warning.employee_id}>
              {people.find((person) => person.id === warning.employee_id)
                ?.full_name ?? "This employee"}{" "}
              marked this shift as unavailable.
            </p>
          ))}
        </div>
      ) : null}
      {change.isPending && <p role="status">Saving…</p>}
    </>
  );
}
