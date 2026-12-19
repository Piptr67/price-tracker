import type { ListingRead, ProductRead } from "../api/types";
import { StoreLinks } from "./StoreLinks";

interface ProductHeaderProps {
  product: ProductRead;
  listings: ListingRead[];
}

export function ProductHeader({ product, listings }: ProductHeaderProps) {
  return (
    <section className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-gray-200 bg-white p-4 shadow-xs">
      <div>
        <div className="text-xs font-medium tracking-wide text-gray-500 uppercase">
          {product.brand}
        </div>
        <h1 className="text-xl font-semibold text-gray-900">{product.name}</h1>
        {product.size_amount && product.size_unit && (
          <div className="text-sm text-gray-600">
            Size: {Number(product.size_amount)} {product.size_unit}
          </div>
        )}
      </div>

      <StoreLinks key={product.id} listings={listings} />
    </section>
  );
}
