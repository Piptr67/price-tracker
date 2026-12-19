export interface ProductRead {
  id: number;
  brand: string;
  name: string;
  size_amount: string | null;
  size_unit: string | null;
}

export interface ListingRead {
  id: number;
  product_id: number;
  store: string;
  url: string;
  active: boolean;
  created_at: string;
}

export interface PriceSnapshotRead {
  id: number;
  listing_id: number;
  price: string;
  currency: string;
  in_stock: boolean;
  import_fee_due: boolean | null;
  price_includes_vat: boolean | null;
  price_pln: string | null;
  checked_at: string;
}
