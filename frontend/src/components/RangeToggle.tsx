import { RANGES, type TimeRange } from "../lib/timeRange";

interface RangeToggleProps {
  value: TimeRange;
  onChange: (range: TimeRange) => void;
}

export function RangeToggle({ value, onChange }: RangeToggleProps) {
  return (
    <div className="mb-3 flex gap-2">
      {RANGES.map((r) => (
        <button
          key={r.key}
          type="button"
          onClick={() => onChange(r.key)}
          className={`cursor-pointer rounded-md border px-3 py-1.5 text-sm font-medium transition-colors ${
            value === r.key
              ? "border-gray-900 bg-gray-900 text-white"
              : "border-gray-300 bg-white text-gray-700 hover:bg-gray-50"
          }`}
        >
          {r.label}
        </button>
      ))}
    </div>
  );
}
