import { WeekCalendar } from "../components/WeekCalendar";
import { useState, type FormEvent } from "react";
import { routeId } from "../lib/routeId";
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import {
  type Actor,
  type Employee,
  type Finding,
  type Items,
  type Role,
  type Schedule,
  type Slot,
  type Weeks,
  type Week,
  useGet,
  useChange,
} from "../api/client";
import {
  SlotInfo,
  State,
  Icon,
  Empty,
  Feedback,
  Findings,
  Problem,
} from "../components/Common";
import {
  addDays,
  dateLabel,
  nextSunday,
  timeLabel,
  utc,
  localDay,
} from "../lib/dates";

const root = "/weekly-schedules";
export function WeekPicker({
  weeks,
  id,
  choose,
}: {
  weeks: Weeks;
  id: string;
  choose: (id: string) => void;
}) {
  return (
    <label>
      Selected week
      <select
        aria-label="Selected week"
        value={id}
        onChange={(e) => choose(e.target.value)}
      >
        {!id && (
          <option value="" disabled>
            Choose a week
          </option>
        )}
        {weeks.items.map((w) => (
          <option key={w.id} value={w.id}>
            Week of {dateLabel(w.week_start_date)}
          </option>
        ))}
      </select>
    </label>
  );
}
function Editor({
  week,
  roles,
  edit,
  finish,
  change,
}: {
  week: Schedule;
  roles: Role[];
  edit?: Slot;
  finish: () => void;
  change: ReturnType<typeof useChange>;
}) {
  const [error, setError] = useState<Error | null>(null);
  const z = week.business_timezone;
  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const [day, start, end, role] = ["date", "start", "end", "role"].map((k) =>
      String(form.get(k)),
    );
    try {
      const body = {
        start_time: utc(day, start, z),
        end_time: utc(end <= start ? addDays(day, 1) : day, end, z),
        required_job_role_id: role,
      };
      setError(null);
      change.mutate({
        path:
          root + "/" + week.id + "/shift-slots" + (edit ? "/" + edit.id : ""),
        method: edit ? "PATCH" : "POST",
        body,
        done: finish,
      });
    } catch (err) {
      setError(err as Error);
    }
  }
  return (
    <article className="panel recessed">
      <h2>{edit ? "Edit shift" : "New shift"}</h2>
      <form className="row bottom" onSubmit={save}>
        <label>
          Day
          <select name="date" defaultValue={edit?.start_date}>
            {Array.from({ length: 7 }, (_, i) =>
              addDays(week.week_start_date, i),
            ).map((d) => (
              <option key={d} value={d}>
                {dateLabel(d, true)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Start
          <input
            type="time"
            name="start"
            required
            defaultValue={edit ? timeLabel(edit.start_time, z) : "08:00"}
          />
        </label>
        <label>
          End
          <input
            type="time"
            name="end"
            required
            defaultValue={edit ? timeLabel(edit.end_time, z) : "16:00"}
          />
        </label>
        <label>
          Job role
          <select
            required
            name="role"
            defaultValue={edit?.required_job_role.id}
          >
            {roles
              .filter((r) => r.is_active)
              .map((r) => (
                <option value={r.id} key={r.id}>
                  {r.name}
                </option>
              ))}
          </select>
        </label>
        <button disabled={change.isPending}>Save shift</button>
        <button type="button" className="plain" onClick={finish}>
          Cancel
        </button>
      </form>
      <small>
        Times use {z}. An end time at or before the start falls on the following
        day.
      </small>
      <Problem error={error} />
    </article>
  );
}
function Board({ week: w, actor }: { week: Schedule; actor: Actor }) {
  const manager = actor.system_role === "SHIFT_MANAGER",
    employee = actor.system_role === "EMPLOYEE";
  const draft = w.status === "DRAFT",
    open = w.status === "OPEN_FOR_AVAILABILITY",
    complete = w.status === "COMPLETED";
  const path = root + "/" + w.id;
  const change = useChange();
  const [editor, setEditor] = useState<Slot | null | undefined>(undefined);
  const [offered, setOffered] = useState<string[]>([]);
  const staff = useGet<Items<Employee>>("/employees", !employee);
  const roles = useGet<Items<Role>>("/job-roles", !employee);
  const [params] = useSearchParams();
  const rules = useGet<{ validation_findings: Finding[] }>(
    path + "/validation",
    !employee,
  );
  const active = !employee && ["PUBLISHED", "LOCKED"].includes(w.status);
  const staffing = useGet<Items<Slot>>(path + "/staffing-gaps", active);
  const slots = w.shift_slots;
  const gaps = slots.filter((s) => !s.assigned_employee).length;
  const canEdit = manager && draft;
  const z = w.business_timezone;
  function renderSlot(s: Slot) {
    const slotPath = path + "/shift-slots/" + s.id;
    const future = Date.parse(s.start_time) > Date.now();
    return (
      <div className="row line" key={s.id}>
        <div className="day">
          <small>{dateLabel(s.start_date, true).slice(0, 3)}</small>
          {Number(s.start_date.slice(-2))}
        </div>
        <SlotInfo slot={s} zone={z} />
        {s.assigned_via_override && <State value="OVERRIDE" />}
        {manager && !complete && future ? (
          <label className="assign-field">
            Assign {s.required_job_role.name} · {dateLabel(s.start_date, true)}{" "}
            {timeLabel(s.start_time, z)}
            <select
              aria-label={
                "Assign " +
                s.required_job_role.name +
                " " +
                dateLabel(s.start_date, true) +
                " " +
                timeLabel(s.start_time, z)
              }
              value={s.assigned_employee?.id ?? ""}
              disabled={change.isPending}
              onChange={(e) =>
                change.mutate({
                  path: slotPath + "/assignment",
                  method: "PUT",
                  body: { employee_id: e.target.value || null },
                })
              }
            >
              <option value="">Unassigned</option>
              {staff.data?.items.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.full_name}
                  {p.job_role_ids.includes(s.required_job_role.id)
                    ? ""
                    : " · unqualified"}
                </option>
              ))}
            </select>
          </label>
        ) : !employee ? (
          <strong>{s.assigned_employee?.full_name ?? "Unassigned"}</strong>
        ) : null}
        {canEdit && (
          <>
            <button className="plain" onClick={() => setEditor(s)}>
              Edit
            </button>
            <button
              className="plain danger"
              onClick={() => {
                if (window.confirm("Remove this shift from the draft?"))
                  change.mutate({
                    path: slotPath,
                    method: "DELETE",
                    done: () => setEditor(undefined),
                  });
              }}
            >
              Remove
            </button>
          </>
        )}
        {!employee && !draft && (
          <Link
            to={
              "/staff/schedules/" +
              w.id +
              "/slots/" +
              s.id +
              "/availability" +
              (params.get("view") === "calendar" ? "?view=calendar" : "")
            }
          >
            Responses
          </Link>
        )}
        {employee && !open && !complete && future && (
          <button
            className="secondary"
            disabled={offered.includes(s.id) || change.isPending}
            onClick={() =>
              change.mutate({
                path: "/handoff-offers",
                body: { shift_slot_id: s.id },
                done: () => setOffered([...offered, s.id]),
              })
            }
          >
            {offered.includes(s.id) ? "Offered" : "Offer shift"}
          </button>
        )}
      </div>
    );
  }
  return (
    <>
      <div className="row spread">
        <div>
          <div className="row">
            <h2>
              {dateLabel(w.week_start_date, true)} –{" "}
              {dateLabel(addDays(w.week_start_date, 6))}
            </h2>
            <State value={w.status} />
          </div>
          <small>
            {slots.length} shift
            {slots.length === 1 ? "" : "s"}
            {!employee ? " · " + gaps + " unassigned" : ""} · {z}
            {w.weekly_hour_cap_at_publish != null &&
              " · Weekly cap at publication " +
                w.weekly_hour_cap_at_publish +
                " h"}
          </small>
        </div>
        <div className="row">
          {canEdit && (
            <button
              className={slots.length ? "secondary" : ""}
              onClick={() => setEditor(null)}
            >
              <Icon name="plus" />
              Add shift
            </button>
          )}
          {canEdit && (
            <button
              disabled={!slots.length || change.isPending}
              onClick={() =>
                change.mutate({
                  path: path + "/open-availability",
                  done: () => setEditor(undefined),
                })
              }
            >
              Open availability window
            </button>
          )}
          {manager && open && (
            <button
              disabled={change.isPending}
              onClick={() => change.mutate({ path: path + "/publish" })}
            >
              Publish schedule
            </button>
          )}
        </div>
      </div>
      {!employee && w.status === "LOCKED" && (
        <p className="notice">Locked: changes need an Emergency Override</p>
      )}
      <Problem
        error={staff.error || rules.error || roles.error || staffing.error}
      />
      {w.holiday_status?.map(
        (h) =>
          h.status !== "FRESH" && (
            <div className="notice row spread" key={h.calendar_year}>
              Holiday data for {h.calendar_year}{" "}
              {h.status === "STALE" ? "may be outdated." : "is unavailable."}{" "}
              {manager && (
                <button
                  className="plain"
                  disabled={change.isPending}
                  onClick={() =>
                    change.mutate({
                      path: "/public-holidays/refresh",
                      body: { calendar_year: h.calendar_year },
                    })
                  }
                >
                  Refresh holidays
                </button>
              )}
            </div>
          ),
      )}
      {canEdit && editor !== undefined && (
        <Editor
          key={editor?.id || "create"}
          week={w}
          roles={roles.data?.items ?? []}
          edit={editor ?? undefined}
          finish={() => setEditor(undefined)}
          change={change}
        />
      )}
      {!change.error && (
        <Findings
          items={rules.data?.validation_findings ?? []}
          people={staff.data?.items ?? []}
          slots={slots}
          zone={z}
        />
      )}
      <Feedback
        change={change}
        allow={manager}
        people={staff.data?.items}
        slots={slots}
        zone={z}
      />
      {!slots.length && (
        <Empty>
          {canEdit
            ? "Add the first shift to this draft."
            : open
              ? "No eligible shifts this week."
              : employee
                ? "You have no shifts in this week."
                : "No shifts in this week."}
        </Empty>
      )}
      {employee
        ? slots.length > 0 && (
            <article className="panel flush">{slots.map(renderSlot)}</article>
          )
        : slots.length > 0 && (
            <WeekCalendar week={w}>{renderSlot}</WeekCalendar>
          )}
      {active && staffing.data && (
        <section>
          <h2>Staffing gaps</h2>
          {staffing.data.items.length === 0 ? (
            <p>All shifts are assigned.</p>
          ) : (
            staffing.data.items.map((s) => (
              <SlotInfo key={s.id} slot={s} zone={z} />
            ))
          )}
        </section>
      )}
      {w.holiday_status && (
        <small>
          Holiday dates from <a href="https://www.hebcal.com/">Hebcal</a> ·{" "}
          <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>
        </small>
      )}
    </>
  );
}
function WeekList({ data }: { data: Weeks }) {
  return (
    <div className="panel flush scroll">
      <table>
        <caption>Weekly Schedules</caption>
        <thead>
          <tr>
            {[
              "Week start",
              "Status",
              "Shifts",
              "Published",
              "Cap at publication",
            ].map((name) => (
              <th scope="col" key={name}>
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.items.map((w) => (
            <tr key={w.id}>
              <td>
                <Link to={"/staff/schedules/" + w.id}>
                  Week of {dateLabel(w.week_start_date)}
                </Link>
              </td>
              <td>
                <State value={w.status} />
              </td>
              <td>{w.shift_slot_count}</td>
              <td>
                {w.published_at
                  ? dateLabel(
                      localDay(
                        new Date(w.published_at),
                        data.business_timezone,
                      ),
                    )
                  : "—"}
              </td>
              <td>
                {w.weekly_hour_cap_at_publish != null
                  ? w.weekly_hour_cap_at_publish + " h"
                  : "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SelectedWeek({ actor, week }: { actor: Actor; week: Schedule }) {
  if (
    actor.system_role === "EMPLOYEE" &&
    week.status === "OPEN_FOR_AVAILABILITY"
  )
    return (
      <article className="panel row spread">
        <div>
          <h2>Week of {dateLabel(week.week_start_date)}</h2>
          <State value={week.status} />
        </div>
        <Link to={"/employee/availability/" + week.id}>
          Submit availability
        </Link>
      </article>
    );
  return <Board key={week.id} week={week} actor={actor} />;
}

export function SchedulePage({ actor }: { actor: Actor }) {
  const manager = actor.system_role === "SHIFT_MANAGER";
  const employee = actor.system_role === "EMPLOYEE";
  const [params, setParams] = useSearchParams();
  const { scheduleId } = useParams();
  const navigate = useNavigate();
  const [creating, setCreating] = useState(false);
  const page = Number(params.get("page")) || 1;
  const weeks = useGet<Weeks>(
    root + (Number.isSafeInteger(page) && page > 1 ? "?page=" + page : ""),
  );
  const data = weeks.data;
  const requested = scheduleId ?? params.get("week");
  const id =
    requested === null
      ? employee
        ? data?.items[0]?.id
        : undefined
      : routeId(requested);
  const week = useGet<Schedule>(root + "/" + id, !!id);
  const create = useChange();
  if (requested !== null && !id)
    return (
      <>
        <Link to={employee ? "/employee/schedule" : "/staff/schedules"}>
          Back to schedules
        </Link>
        <Empty>Invalid schedule link.</Empty>
      </>
    );
  if (!data)
    return weeks.error ? (
      <Problem error={weeks.error} />
    ) : (
      <p>Loading schedules…</p>
    );
  const pick = (value: string) => {
    if (employee) {
      const next = new URLSearchParams(params);
      next.set("week", value);
      setParams(next);
    } else {
      void navigate(
        "/staff/schedules/" +
          value +
          (params.get("view") === "calendar" ? "?view=calendar" : ""),
      );
    }
    setCreating(false);
    create.reset();
  };
  const options: Week[] =
    week.data && !data.items.some((w) => w.id === id)
      ? [week.data, ...data.items]
      : data.items;
  const pages = Math.ceil(data.total / data.page_size);
  return (
    <>
      <div className="row spread">
        <h1>
          {actor.system_role === "EMPLOYEE"
            ? "My schedule"
            : "Weekly schedules"}
        </h1>
        <div className="row">
          {!!options.length && (
            <WeekPicker
              weeks={{ ...data, items: options }}
              id={id ?? ""}
              choose={pick}
            />
          )}
          {manager && !id && data.total > 0 && (
            <button
              className="secondary"
              onClick={() => setCreating(!creating)}
            >
              {creating ? "Cancel" : "New week"}
            </button>
          )}
        </div>
      </div>
      {!employee && id && <Link to="/staff/schedules">All schedules</Link>}
      {manager && !id && (creating || data.total === 0) && (
        <article className="panel">
          <h2>Create a week</h2>
          <p>
            Start with a future Sunday. Add shifts, collect availability and
            publish the schedule.
          </p>
          <form
            className="row bottom"
            onSubmit={(e) => {
              e.preventDefault();
              create.mutate({
                path: root,
                body: {
                  week_start_date: new FormData(e.currentTarget).get("week"),
                },
                done: (r) => {
                  if (r.id) pick(r.id);
                },
              });
            }}
          >
            <label>
              Week start (Sunday)
              <input
                name="week"
                type="date"
                required
                defaultValue={nextSunday(
                  data.items.map((w) => w.week_start_date),
                  data.business_timezone,
                )}
              />
            </label>
            <button disabled={create.isPending}>
              <Icon name="plus" />
              Create schedule
            </button>
          </form>
          <Problem error={create.error} />
          {create.isPending && (
            <p role="status">Creating the week and checking holiday dates…</p>
          )}
        </article>
      )}
      {!employee && !id && data.items.length > 0 && <WeekList data={data} />}
      {(employee || !id) && (pages > 1 || data.page > 1) && (
        <div className="row">
          <button
            className="secondary"
            disabled={data.page <= 1}
            onClick={() => setParams({ page: String(data.page - 1) })}
          >
            Previous weeks
          </button>
          <span>
            Page {data.page} of {pages}
          </span>
          <button
            className="secondary"
            disabled={data.page >= pages}
            onClick={() => setParams({ page: String(data.page + 1) })}
          >
            Next weeks
          </button>
        </div>
      )}
      {week.isLoading && <p>Loading week…</p>}
      {week.data && <SelectedWeek week={week.data} actor={actor} />}
      <Problem error={week.error} />
      {!manager && !id && !data.items.length && (
        <Empty>No schedules are available yet.</Empty>
      )}
    </>
  );
}
