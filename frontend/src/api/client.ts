import type { ListingRead, PriceSnapshotRead, ProductRead } from "./types";

const rawBaseUrl = import.meta.env.VITE_API_BASE_URL;

if (!rawBaseUrl) {
  throw new Error(
    "Missing VITE_API_BASE_URL environment variable. Set it in .env.local or your Vercel project settings.",
  );
}

const BASE_URL = rawBaseUrl.replace(/\/+$/, "");

async function request<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`);
  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

export function getProducts(): Promise<ProductRead[]> {
  return request<ProductRead[]>("/products");
}

export function getProductListings(productId: number): Promise<ListingRead[]> {
  return request<ListingRead[]>(`/products/${productId}/listings`);
}

export function getListingPrices(
  listingId: number,
  since?: string,
): Promise<PriceSnapshotRead[]> {
  const query = since ? `?since=${encodeURIComponent(since)}` : "";
  return request<PriceSnapshotRead[]>(`/listings/${listingId}/prices${query}`);
}
