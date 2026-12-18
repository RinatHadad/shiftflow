// Only canonical UUIDs from a deep link may become API path segments.
export function routeId(value: string | null | undefined) {
  return value && /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(value)
    ? value.toLowerCase()
    : undefined;
}
