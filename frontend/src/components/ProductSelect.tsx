import type { ProductRead } from "../api/types";

interface ProductSelectProps {
  products: ProductRead[];
  selectedId: number | null;
  onChange: (id: number) => void;
}

export function ProductSelect({
  products,
  selectedId,
  onChange,
}: ProductSelectProps) {
  return (
    <div className="mb-4 flex items-center gap-3">
      <label htmlFor="product-select" className="text-sm font-semibold">
        Product
      </label>
      <select
        id="product-select"
        value={selectedId ?? ""}
        onChange={(e) => onChange(Number(e.target.value))}
        className="min-w-72 rounded-md border border-gray-300 bg-white px-3 py-2 text-sm shadow-xs focus:border-gray-500 focus:outline-none"
      >
        {products.map((p) => (
          <option key={p.id} value={p.id}>
            {p.brand} - {p.name}
          </option>
        ))}
      </select>
    </div>
  );
}
