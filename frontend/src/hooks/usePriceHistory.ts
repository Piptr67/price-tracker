import { useEffect, useState } from "react";
import { getListingPrices, getProductListings } from "../api/client";
import type { ListingRead, PriceSnapshotRead } from "../api/types";
import { getSinceIso, type TimeRange } from "../lib/timeRange";

interface PriceHistoryState {
  productId: number | null;
  listings: ListingRead[];
  historyByListing: Record<number, PriceSnapshotRead[]>;
}

const EMPTY_LISTINGS: ListingRead[] = [];
const EMPTY_HISTORY: Record<number, PriceSnapshotRead[]> = {};

export function usePriceHistory(productId: number | null, range: TimeRange) {
  const [state, setState] = useState<PriceHistoryState>({
    productId: null,
    listings: EMPTY_LISTINGS,
    historyByListing: EMPTY_HISTORY,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (productId === null) return;
    let cancelled = false;
    setLoading(true);
    setError(null);

    const since = getSinceIso(range);

    getProductListings(productId)
      .then(async (fetchedListings) => {
        const entries = await Promise.all(
          fetchedListings.map(async (l) => {
            const prices = await getListingPrices(l.id, since);
            return [l.id, prices] as const;
          }),
        );
        if (cancelled) return;
        setState({
          productId,
          listings: fetchedListings,
          historyByListing: Object.fromEntries(entries),
        });
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [productId, range]);

  const isStale = state.productId !== productId;

  return {
    listings: isStale ? EMPTY_LISTINGS : state.listings,
    historyByListing: isStale ? EMPTY_HISTORY : state.historyByListing,
    loading: loading || (productId !== null && isStale && !error),
    error,
  };
}
