import { useMemo, useState } from "react";
import { PriceChart } from "./components/PriceChart";
import { ProductHeader } from "./components/ProductHeader";
import { ProductSelect } from "./components/ProductSelect";
import { RangeToggle } from "./components/RangeToggle";
import { usePriceHistory } from "./hooks/usePriceHistory";
import { useProducts } from "./hooks/useProducts";
import { buildChartData } from "./lib/chartData";
import type { TimeRange } from "./lib/timeRange";

export default function App() {
  const { products, loading: loadingProducts, error: productsError } = useProducts();
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [range, setRange] = useState<TimeRange>("30d");

  const activeId = selectedId ?? products[0]?.id ?? null;

  const {
    listings,
    historyByListing,
    loading: loadingChart,
    error: chartError,
  } = usePriceHistory(activeId, range);

  const selectedProduct = useMemo(
    () => products.find((p) => p.id === activeId) ?? null,
    [products, activeId],
  );

  const chartData = useMemo(
    () => buildChartData(listings, historyByListing),
    [listings, historyByListing],
  );

  if (loadingProducts) {
    return (
      <main className="mx-auto max-w-4xl p-6 text-gray-600">
        Loading products...
      </main>
    );
  }

  if (productsError) {
    return (
      <main className="mx-auto max-w-4xl p-6 text-red-600">
        Error: {productsError}
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-4xl p-6 text-gray-900">
      <ProductSelect
        products={products}
        selectedId={activeId}
        onChange={setSelectedId}
      />

      {selectedProduct && (
        <ProductHeader product={selectedProduct} listings={listings} />
      )}

      <RangeToggle value={range} onChange={setRange} />

      {chartError && (
        <div className="mb-3 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
          Error loading price history: {chartError}
        </div>
      )}

      <PriceChart
        key={activeId ?? "none"}
        data={chartData}
        listings={listings}
        loading={loadingChart}
        range={range}
      />
    </main>
  );
}
