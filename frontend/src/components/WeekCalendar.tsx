import { useSearchParams } from "react-router-dom";
import type { ReactNode } from "react";
import type { Schedule, Slot } from "../api/client";
import { dateLabel, addDays, localDay, timeLabel } from "../lib/dates";
export function WeekCalendar({
  week,
  children,
}: {
  week: Schedule;
  children: (s: Slot) => ReactNode;
}) {
  const [params, update] = useSearchParams();
  const calendar = params.get("view") === "calendar";
  const days = Array.from({ length: 7 }, (_, i) =>
    addDays(week.week_start_date, i),
  );
  const z = week.business_timezone;
  const switchTo = (value: boolean) => {
    const next = new URLSearchParams(params);
    if (value) next.set("view", "calendar");
    else next.delete("view");
    update(next);
  };
  return (
    <section>
      <div className="row view-switch">
        <button
          aria-pressed={!calendar}
          className={calendar ? "secondary" : ""}
          onClick={() => switchTo(false)}
        >
          Table
        </button>
        <button
          aria-pressed={calendar}
          className={calendar ? "" : "secondary"}
          onClick={() => switchTo(true)}
        >
          Week calendar
        </button>
      </div>
      {calendar ? (
        <div className="scroll panel flush">
          <table className="calendar">
            <caption>Week of {dateLabel(week.week_start_date)}</caption>
            <thead>
              <tr>
                {days.map((day) => (
                  <th key={day} scope="col">
                    {dateLabel(day, true)}
                    {week.holiday_dates?.includes(day) && " · Holiday"}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr>
                {days.map((day) => (
                  <td key={day}>
                    {week.shift_slots
                      .filter((s) => s.start_date === day)
                      .map((s) => {
                        const end = localDay(new Date(s.end_time), z);
                        return (
                          <div className="card" key={s.id}>
                            {children(s)}
                            {end !== day && (
                              <small>
                                Ends{" "}
                                {new Date(end + "T12:00Z").toLocaleDateString(
                                  "en-GB",
                                  { weekday: "long", timeZone: "UTC" },
                                )}{" "}
                                {timeLabel(s.end_time, z)}
                              </small>
                            )}
                          </div>
                        );
                      })}
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      ) : (
        <article className="panel flush">
          {week.shift_slots.map(children)}
        </article>
      )}
    </section>
  );
}
