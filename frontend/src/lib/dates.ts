export function dateLabel(iso: string, weekday = false) {
  return new Date(iso + "T12:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    weekday: weekday ? "short" : undefined,
    year: weekday ? undefined : "numeric",
    timeZone: "UTC",
  });
}
export function addDays(iso: string, n: number) {
  const d = new Date(iso + "T12:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
export function timeLabel(iso: string, zone: string) {
  return new Date(iso).toLocaleTimeString("en-GB", {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: zone,
  });
}
export function localDay(d: Date, zone: string) {
  return d.toLocaleDateString("sv-SE", { timeZone: zone });
}
export function nextSunday(taken: string[], zone: string) {
  const day = localDay(new Date(), zone);
  let first = addDays(day, 7 - new Date(day + "T12:00Z").getUTCDay());
  while (taken.includes(first)) first = addDays(first, 7);
  return first;
}
// Find UTC candidates using the offsets on both sides of a possible clock change.
export function utc(day: string, time: string, zone: string) {
  const wall = Date.parse(day + "T" + time + ":00Z");
  const options = new Set<number>();
  for (const delta of [-86400000, 86400000]) {
    const probe = new Date(wall + delta);
    const at = Date.parse(
      localDay(probe, zone) +
        "T" +
        timeLabel(probe.toISOString(), zone) +
        ":00Z",
    );
    const d = new Date(wall + probe.getTime() - at);
    if (localDay(d, zone) === day && timeLabel(d.toISOString(), zone) === time)
      options.add(d.getTime());
  }
  if (options.size !== 1)
    throw new Error(
      "This time is skipped or repeated by a clock change. Choose another time.",
    );
  return new Date([...options][0]).toISOString();
}
export function label(s: string) {
  return s
    .toLowerCase()
    .replaceAll("_", " ")
    .replace(/^./, (letter) => letter.toUpperCase());
}
