import { useEffect, useState } from "react";
import { getListingPrices, getProductListings } from "../api/client";
import type { ListingRead, PriceSnapshotRead } from "../api/types";
import { getSinceIso, type TimeRange } from "../lib/timeRange";

interface PriceHistoryState {
  key: string | null;
  listings: ListingRead[];
  historyByListing: Record<number, PriceSnapshotRead[]>;
  error: string | null;
}

export function usePriceHistory(productId: number | null, range: TimeRange) {
  const requestKey = productId === null ? null : `${productId}:${range}`;

  const [state, setState] = useState<PriceHistoryState>({
    key: null,
    listings: [],
    historyByListing: {},
    error: null,
  });

  useEffect(() => {
    if (productId === null || requestKey === null) return;
    let cancelled = false;
    const since = getSinceIso(range);

    getProductListings(productId)
      .then(async (listings) => {
        const entries = await Promise.all(
          listings.map(
            async (l) => [l.id, await getListingPrices(l.id, since)] as const,
          ),
        );
        if (cancelled) return;
        setState({
          key: requestKey,
          listings,
          historyByListing: Object.fromEntries(entries),
          error: null,
        });
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setState({
          key: requestKey,
          listings: [],
          historyByListing: {},
          error:
            err instanceof Error ? err.message : "Failed to load price history",
        });
      });

    return () => {
      cancelled = true;
    };
  }, [productId, range, requestKey]);

  const isStale = requestKey !== null && state.key !== requestKey;

  return {
    listings: isStale || requestKey === null ? [] : state.listings,
    historyByListing:
      isStale || requestKey === null ? {} : state.historyByListing,
    loading: isStale,
    error: isStale || requestKey === null ? null : state.error,
  };
}
