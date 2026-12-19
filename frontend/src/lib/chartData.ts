import type { ListingRead, PriceSnapshotRead } from "../api/types";

export interface ChartRow {
  date: string;
  timestamp: number;
  [store: string]: string | number;
}

export function buildChartData(
  listings: ListingRead[],
  historyByListing: Record<number, PriceSnapshotRead[]>,
): ChartRow[] {
  const byDate = new Map<string, ChartRow>();

  for (const listing of listings) {
    const snapshots = [...(historyByListing[listing.id] ?? [])].sort((a, b) =>
      a.checked_at.localeCompare(b.checked_at),
    );

    for (const snap of snapshots) {
      if (snap.price_pln === null) continue;
      const date = snap.checked_at.slice(0, 10);
      const row = byDate.get(date) ?? {
        date,
        timestamp: Date.parse(`${date}T00:00:00Z`),
      };
      row[listing.store] = Number(snap.price_pln);
      byDate.set(date, row);
    }
  }

  return Array.from(byDate.values()).sort((a, b) => a.timestamp - b.timestamp);
}
