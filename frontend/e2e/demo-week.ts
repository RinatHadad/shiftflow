import { addDays, dateLabel } from "../src/lib/dates";

// The first available Sunday may already be locked. Even a 168-hour lock
// offset and a clock change leave ample margin two weeks beyond that Sunday.
export function demoWeek(firstAvailable: string, scheduledLabels: string[]) {
  const used = new Set(scheduledLabels);
  let target = addDays(firstAvailable, 14);
  while (used.has("Week of " + dateLabel(target))) target = addDays(target, 7);
  return target;
}
