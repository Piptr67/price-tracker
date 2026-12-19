import { useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ListingRead } from "../api/types";
import type { ChartRow } from "../lib/chartData";
import { RANGES, type TimeRange } from "../lib/timeRange";

const COLORS = [
  "#2563eb",
  "#16a34a",
  "#dc2626",
  "#9333ea",
  "#ea580c",
  "#0891b2",
];

function formatDate(ts: number): string {
  return new Date(ts).toISOString().slice(0, 10);
}

interface PriceChartProps {
  data: ChartRow[];
  listings: ListingRead[];
  loading: boolean;
  range: TimeRange;
}

export function PriceChart({ data, listings, loading, range }: PriceChartProps) {
  const [hiddenStores, setHiddenStores] = useState<Set<string>>(new Set());

  const xDomain = useMemo<[number | "dataMin", number | "dataMax"]>(() => {
    const days = RANGES.find((r) => r.key === range)?.days;
    if (!days) return ["dataMin", "dataMax"];

    const end = Date.now();
    const start = end - days * 86_400_000;
    return [start, end];
  }, [range]);

  const pointCountByStore = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const l of listings) {
      counts[l.store] = 0;
    }
    for (const row of data) {
      for (const l of listings) {
        if (typeof row[l.store] === "number") {
          counts[l.store] += 1;
        }
      }
    }
    return counts;
  }, [data, listings]);

  const toggleStore = (store: string) => {
    setHiddenStores((prev) => {
      const next = new Set(prev);
      if (next.has(store)) next.delete(store);
      else next.add(store);
      return next;
    });
  };

  return (
    <div className="h-96 w-full rounded-lg border border-gray-200 bg-white p-4 shadow-xs">
      {loading ? (
        <div className="flex h-full items-center justify-center text-sm text-gray-500">
          Loading price history...
        </div>
      ) : data.length === 0 ? (
        <div className="flex h-full items-center justify-center text-sm text-gray-500">
          No price history available for this range.
        </div>
      ) : (
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis
              dataKey="timestamp"
              type="number"
              scale="time"
              domain={xDomain}
              tickFormatter={formatDate}
              tick={{ fontSize: 12 }}
            />
            <YAxis unit=" zł" tick={{ fontSize: 12 }} />
            <Tooltip
              labelFormatter={(label) => formatDate(Number(label))}
              formatter={(value) => `${Number(value).toFixed(2)} PLN`}
            />
            <Legend
              onClick={(entry) => {
                if (typeof entry.value === "string") toggleStore(entry.value);
              }}
              wrapperStyle={{ cursor: "pointer", fontSize: 13 }}
            />
            {listings.map((l, idx) => (
              <Line
                key={l.id}
                type="monotone"
                dataKey={l.store}
                stroke={COLORS[idx % COLORS.length]}
                strokeWidth={2}
                dot={pointCountByStore[l.store] === 1 ? { r: 3 } : false}
                connectNulls
                hide={hiddenStores.has(l.store)}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
