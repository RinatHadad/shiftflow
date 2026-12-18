import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ApiError,
  type Actor,
  type Employee,
  type Items,
  type Offer,
  type Role,
  type Weeks,
  useChange,
  useGet,
} from "../api/client";
import {
  State,
  SlotInfo,
  Feedback,
  Empty,
  Problem,
} from "../components/Common";
import { label, dateLabel, timeLabel } from "../lib/dates";
import { WeekPicker } from "./Schedule";

export function OpenOffers() {
  const offers = useGet<Items<Pick<Offer, "id" | "shift_slot">>>(
    "/handoff-offers/open",
  );
  const weeks = useGet<Weeks>("/weekly-schedules");
  const change = useChange();
  const zone = weeks.data?.business_timezone;
  return (
    <>
      <h1>Open offers</h1>
      <p>
        A Shift Manager checks the scheduling rules before approving a transfer.
      </p>
      <div role="status">
        {change.isSuccess &&
          "You claimed this shift. A Shift Manager decides next. "}
        <Link to="/employee/handoffs">My offers and claims</Link>
      </div>
      <Problem error={offers.error || weeks.error || change.error} />
      {zone && offers.data && (
        <div className="panel flush scroll">
          <table>
            <caption>Open shift offers</caption>
            <thead>
              <tr>
                <th scope="col">Shift ({zone})</th>
                <th scope="col">Job Role</th>
                <th scope="col">Holiday</th>
                <th scope="col">Action</th>
              </tr>
            </thead>
            <tbody>
              {offers.data.items.map(({ id, shift_slot: slot }) => {
                const start = timeLabel(slot.start_time, zone);
                const end = timeLabel(slot.end_time, zone);
                const when =
                  dateLabel(slot.start_date, true) +
                  " · " +
                  start +
                  " – " +
                  end +
                  (end <= start ? " +1d" : "");
                return (
                  <tr key={id}>
                    <td>{when}</td>
                    <td>{slot.required_job_role.name}</td>
                    <td>{slot.is_holiday_shift ? "Yes" : "No"}</td>
                    <td>
                      <button
                        aria-label={
                          "Claim " + slot.required_job_role.name + " " + when
                        }
                        disabled={change.isPending}
                        onClick={() =>
                          change.mutate(
                            { path: "/handoff-offers/" + id + "/claim" },
                            {
                              onError: (error) => {
                                if (
                                  error instanceof ApiError &&
                                  error.status === 409
                                )
                                  void offers.refetch();
                              },
                            },
                          )
                        }
                      >
                        Claim
                      </button>
                    </td>
                  </tr>
                );
              })}
              {!offers.data.items.length && (
                <tr>
                  <td colSpan={4}>No open offers for your Job Roles.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

export function Handoffs({ actor }: { actor: Actor }) {
  const employee = actor.system_role === "EMPLOYEE",
    manager = actor.system_role === "SHIFT_MANAGER";
  const root = "/handoff-offers";
  const active = useGet<Items<Offer>>(root, !employee);
  const mine = useGet<Items<Offer>>(root + "/mine", employee),
    claims = useGet<Items<Offer>>(root + "/claims", employee);
  const staff = useGet<Items<Employee>>("/employees", manager);
  const weeks = useGet<Weeks>("/weekly-schedules");
  const change = useChange();
  const groups = employee
    ? ([
        ["My offers", mine],
        ["My claims", claims],
      ] as const)
    : ([["All offers", active]] as const);
  return (
    <>
      <div className="row spread">
        <h1>Handoffs</h1>
        {employee && <Link to="/employee/handoffs/open">Open offers</Link>}
      </div>
      <p className="muted">
        The original assignment stays in place until a manager approves the
        transfer.
      </p>
      <Feedback change={change} people={staff.data?.items} allow={manager} />
      {groups.map(([name, q]) => (
        <section key={name}>
          <h2>{name}</h2>
          <Problem error={q.error} />
          {q.data?.items.length === 0 && <Empty>No offers here yet.</Empty>}
          {q.data && q.data.items.length > 0 && (
            <article className="panel flush">
              {q.data.items.map((o) => {
                const path = root + "/" + o.id + "/";
                return (
                  <div className="row line" key={o.id}>
                    <SlotInfo
                      slot={o.shift_slot}
                      zone={weeks.data?.business_timezone ?? "Asia/Jerusalem"}
                    />
                    <div>
                      {o.offering_employee?.full_name}
                      {o.claimant && " → " + o.claimant.full_name}
                      {o.other_party_display_name}
                      {o.rejection_reason && <p>{o.rejection_reason}</p>}
                    </div>
                    <State value={o.status} />
                    {employee &&
                      o.my_role === "OFFERING" &&
                      ["OPEN", "CLAIMED"].includes(o.status) && (
                        <button
                          className="secondary"
                          disabled={change.isPending}
                          onClick={() =>
                            change.mutate({ path: path + "cancel" })
                          }
                        >
                          Cancel offer
                        </button>
                      )}
                    {manager && o.status === "CLAIMED" && (
                      <>
                        <button
                          disabled={change.isPending}
                          onClick={() =>
                            change.mutate({ path: path + "approve" })
                          }
                        >
                          Approve
                        </button>
                        <button
                          className="plain danger"
                          disabled={change.isPending}
                          onClick={() => {
                            const reason = window.prompt(
                              "Reason for rejecting this claim (optional)",
                            );
                            if (reason !== null)
                              change.mutate({
                                path: path + "reject",
                                body: { reason },
                              });
                          }}
                        >
                          Reject
                        </button>
                      </>
                    )}
                  </div>
                );
              })}
            </article>
          )}
        </section>
      ))}
    </>
  );
}

type HoursRow = {
  user_id: string;
  display_name: string;
  total_assigned_hours: number;
  stored_weekly_cap: number | null;
  hours_remaining: number | null;
  hours_exceeded: number | null;
  override_indicator: boolean;
  holiday_shift_count: number;
};
export function Hours({ actor }: { actor: Actor }) {
  const weeks = useGet<Weeks>("/weekly-schedules");
  const [id, setId] = useState("");
  const w = weeks.data?.items.find((w) => w.id === id) ?? weeks.data?.items[0];
  const mine = actor.system_role === "EMPLOYEE";
  const data = useGet<{ items?: HoursRow[]; row?: HoursRow }>(
    "/hours-summaries" +
      (mine ? "/me" : "") +
      "?week_start=" +
      w?.week_start_date,
    !!w,
  );
  const rows = data.data?.items ?? (data.data?.row ? [data.data.row] : []);
  return (
    <>
      <div className="row spread">
        <h1>{mine ? "My hours" : "Weekly hours"}</h1>
        {weeks.data && w && (
          <WeekPicker id={w.id} weeks={weeks.data} choose={setId} />
        )}
      </div>
      <Problem error={weeks.error || data.error} />
      {!w && weeks.data && <Empty>No schedules yet.</Empty>}
      {w && (
        <>
          <p className="muted">
            Week of {dateLabel(w.week_start_date)} · Totals use published
            assignments and the cap saved at publication.
          </p>
          <div className="panel flush scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "Employee",
                    "Hours",
                    "Cap",
                    "Remaining",
                    "Excess",
                    "Holiday shifts",
                  ].map((s) => (
                    <th key={s}>{s}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.user_id}>
                    <td>
                      {r.display_name}
                      {r.override_indicator && <State value="OVERRIDE" />}
                    </td>
                    <td>
                      <strong>
                        {Number(r.total_assigned_hours).toFixed(2)}
                      </strong>
                    </td>
                    <td>{r.stored_weekly_cap ?? "—"}</td>
                    <td>{r.hours_remaining ?? "—"}</td>
                    <td>{r.hours_exceeded ?? "—"}</td>
                    <td>{r.holiday_shift_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}

type Audit = {
  id: string;
  timestamp_utc: string;
  action: string;
  actor_type: string;
  actor_user_id: string | null;
  entity_id: string;
  details: Record<string, unknown>;
};
export function AuditLog() {
  const q = useGet<Items<Audit>>("/audit-log-entries");
  const [filter, setFilter] = useState("");
  const rows = q.data?.items.filter((r) => !filter || r.action === filter);
  return (
    <>
      <div className="row spread">
        <h1>Audit log</h1>
        <label>
          Action
          <select
            aria-label="Action"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          >
            <option value="">All actions</option>
            {[...new Set(q.data?.items.map((r) => r.action))].map((a) => (
              <option value={a} key={a}>
                {label(a)}
              </option>
            ))}
          </select>
        </label>
      </div>
      <p className="muted">Latest 100 visible events · Times in UTC</p>
      <Problem error={q.error} />
      {rows?.length === 0 && <Empty>No matching events.</Empty>}
      <article className="panel flush">
        {rows?.map((r) => (
          <details key={r.id} className="line">
            <summary>
              {label(r.action)}{" "}
              <small>
                {" "}
                ·{" "}
                {new Date(r.timestamp_utc)
                  .toISOString()
                  .slice(0, 19)
                  .replace("T", " ")}{" "}
                · {label(r.actor_type)}
              </small>
            </summary>
            <p>Actor {r.actor_user_id ?? "System"}</p>
            <p>Record {r.entity_id}</p>
            <pre>{JSON.stringify(r.details, null, 2)}</pre>
          </details>
        ))}
      </article>
    </>
  );
}

type PolicyRow = {
  min_rest_hours: number;
  weekly_hour_cap: number;
  lock_offset_hours: number;
};
export function Policy({ actor }: { actor: Actor }) {
  const q = useGet<PolicyRow>("/scheduling-policy");
  const change = useChange();
  const hr = actor.system_role === "HR_ADMIN";
  return (
    <>
      <h1>Scheduling policy</h1>
      <p className="muted">
        Rules apply to future decisions. Published hours retain the cap in
        effect at publication.
      </p>
      <Problem error={q.error} />
      <Feedback change={change} />
      {q.data && (
        <form
          className="panel"
          key={JSON.stringify(q.data)}
          onSubmit={(e) => {
            e.preventDefault();
            change.mutate({
              path: "/scheduling-policy",
              method: "PUT",
              body: Object.fromEntries(
                Array.from(new FormData(e.currentTarget), ([k, v]) => [
                  k,
                  Number(v),
                ]),
              ),
            });
          }}
        >
          <div className="row">
            {(
              [
                ["min_rest_hours", "Minimum rest", 0, 24],
                ["weekly_hour_cap", "Weekly cap", 1, 80],
                ["lock_offset_hours", "Lock before Sunday", 0, 168],
              ] as const
            ).map(([key, title, min, max]) => (
              <label key={key}>
                {title} (h)
                <input
                  type="number"
                  name={key}
                  min={min}
                  max={max}
                  defaultValue={q.data?.[key]}
                  disabled={!hr}
                  required
                />
              </label>
            ))}
          </div>
          {hr && <button disabled={change.isPending}>Save policy</button>}
          {change.isSuccess && <p role="status">Policy saved.</p>}
        </form>
      )}
    </>
  );
}
export function People({ actor }: { actor: Actor }) {
  const roles = useGet<Items<Role>>("/job-roles"),
    people = useGet<Items<Employee>>("/employees");
  const change = useChange();
  const hr = actor.system_role === "HR_ADMIN";
  return (
    <>
      <h1>Team</h1>
      <Problem error={roles.error || people.error} />
      <Feedback change={change} />
      <h2>Qualifications</h2>
      <article className="panel flush">
        {people.data?.items.map((p) => (
          <div key={p.id} className="line row">
            <b className="grow">{p.full_name}</b>
            {roles.data?.items.map((r) => {
              const path = "/users/" + p.id + "/qualifications",
                has = p.job_role_ids.includes(r.id);
              return (
                <label className="qualification" key={r.id}>
                  <input
                    type="checkbox"
                    checked={has}
                    disabled={!hr || change.isPending || (!has && !r.is_active)}
                    onChange={() =>
                      change.mutate(
                        has
                          ? { path: path + "/" + r.id, method: "DELETE" }
                          : { path, body: { job_role_id: r.id } },
                      )
                    }
                  />
                  {r.name}
                </label>
              );
            })}
          </div>
        ))}
      </article>
    </>
  );
}
