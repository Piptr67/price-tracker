export const RANGES = [
  { key: "7d", label: "7D", days: 7 },
  { key: "30d", label: "30D", days: 30 },
  { key: "90d", label: "90D", days: 90 },
  { key: "all", label: "All", days: null },
] as const;

export type TimeRange = (typeof RANGES)[number]["key"];

export function getSinceIso(range: TimeRange): string | undefined {
  const days = RANGES.find((r) => r.key === range)?.days;
  if (!days) return undefined;
  return new Date(Date.now() - days * 86_400_000).toISOString();
}
