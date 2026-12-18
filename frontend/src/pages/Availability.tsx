import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  ApiError,
  type AvailabilityResponse,
  type Items,
  type Schedule,
  type Slot,
  useChange,
  useGet,
} from "../api/client";
import { Empty, Problem } from "../components/Common";
import { dateLabel, timeLabel, label } from "../lib/dates";
import { routeId } from "../lib/routeId";

function slotName(slot: Slot, zone: string) {
  const start = timeLabel(slot.start_time, zone);
  const end = timeLabel(slot.end_time, zone);
  return (
    dateLabel(slot.start_date, true) +
    " · " +
    start +
    " – " +
    end +
    (end <= start ? " +1d" : "") +
    " · " +
    slot.required_job_role.name +
    (slot.is_holiday_shift ? " · Holiday" : "")
  );
}

function conflict(error: Error | null) {
  return error instanceof ApiError && error.status === 409;
}

export function Availability() {
  const id = routeId(useParams().scheduleId);
  return (
    <>
      <Link to={id ? "/employee/schedule?week=" + id : "/employee/schedule"}>
        Back to my schedule
      </Link>
      <h1>Submit availability</h1>
      {id ? (
        <MyMarks key={id} scheduleId={id} />
      ) : (
        <Empty>Invalid schedule link.</Empty>
      )}
    </>
  );
}

function MyMarks({ scheduleId }: { scheduleId: string }) {
  const path = "/weekly-schedules/" + scheduleId;
  const marks = useGet<Items<Slot> & { business_timezone: string }>(
    path + "/availability",
  );
  const [closed, setClosed] = useState(false);
  if (conflict(marks.error) || closed)
    return <p role="status">The availability window is closed.</p>;
  if (marks.error) return <Problem error={marks.error} />;
  if (!marks.data) return <p>Loading eligible shifts…</p>;
  const { items, business_timezone: zone } = marks.data;
  if (!items.length) return <Empty>No eligible shifts this week.</Empty>;
  return (
    <>
      <p className="muted">
        Times use {zone}. Your choices save immediately. You can change them
        until publication.
      </p>
      {items.map((slot) => (
        <Choice
          key={slot.id}
          slot={slot}
          zone={zone}
          path={path}
          close={() => {
            setClosed(true);
            void marks.refetch();
          }}
        />
      ))}
    </>
  );
}

function Choice({
  slot,
  zone,
  path,
  close,
}: {
  slot: Slot;
  zone: string;
  path: string;
  close: () => void;
}) {
  const change = useChange();
  const [pending, setPending] = useState<string>();
  const current = pending ?? slot.my_mark;
  return (
    <fieldset className="panel">
      <legend>{slotName(slot, zone)}</legend>
      <div className="row">
        {["AVAILABLE", "UNAVAILABLE"].map((mark) => (
          <label className="qualification" key={mark}>
            <input
              type="radio"
              name={slot.id}
              value={mark}
              checked={current === mark}
              aria-disabled={pending !== undefined}
              onChange={() => {
                if (pending) return;
                setPending(mark);
                change.mutate(
                  {
                    path: path + "/shift-slots/" + slot.id + "/availability",
                    method: "PUT",
                    body: { mark },
                  },
                  {
                    onError: (e) => {
                      if (conflict(e)) close();
                    },
                    onSettled: () => setPending(undefined),
                  },
                );
              }}
            />
            {label(mark)}
          </label>
        ))}
        <span role="status">
          {pending ? "Saving…" : change.isSuccess ? "Saved" : ""}
        </span>
      </div>
      <Problem error={change.error} />
    </fieldset>
  );
}

export function Responses() {
  const { scheduleId, slotId } = useParams();
  const week = routeId(scheduleId);
  const slot = routeId(slotId);
  const [params] = useSearchParams();
  const back = week
    ? "/staff/schedules/" +
      week +
      (params.get("view") === "calendar" ? "?view=calendar" : "")
    : "/staff/schedules";
  return (
    <>
      <Link to={back}>Back to schedule</Link>
      <h1>Availability responses</h1>
      {week && slot ? (
        <Roster weekId={week} slotId={slot} />
      ) : (
        <Empty>Invalid shift link.</Empty>
      )}
    </>
  );
}

function Roster({ weekId, slotId }: { weekId: string; slotId: string }) {
  const path = "/weekly-schedules/" + weekId;
  const week = useGet<Schedule>(path);
  const slot = week.data?.shift_slots.find((s) => s.id === slotId);
  const marks = useGet<Items<AvailabilityResponse>>(
    path + "/shift-slots/" + slotId + "/availability-submissions",
    !!slot,
  );
  if (week.error) return <Problem error={week.error} />;
  if (week.data && !slot)
    return <Empty>Shift not found in this schedule.</Empty>;
  if (conflict(marks.error))
    return <p role="status">Availability is not open yet</p>;
  if (marks.error) return <Problem error={marks.error} />;
  if (!week.data || !slot || !marks.data) return <p>Loading responses…</p>;
  return (
    <div className="panel flush scroll">
      <table>
        <caption>
          Availability for {slotName(slot, week.data.business_timezone)}
        </caption>
        <thead>
          <tr>
            <th scope="col">Employee</th>
            <th scope="col">Response</th>
          </tr>
        </thead>
        <tbody>
          {marks.data.items.map((m) => (
            <tr key={m.employee_id}>
              <td>
                {m.full_name}
                {!m.is_active && " · Deactivated"}
              </td>
              <td>{m.mark ? label(m.mark) : "No answer"}</td>
            </tr>
          ))}
          {marks.data.items.length === 0 && (
            <tr>
              <td colSpan={2}>No qualified employees.</td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
