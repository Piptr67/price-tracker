import { useEffect, useRef, useState } from "react";
import type { ListingRead } from "../api/types";

interface StoreLinksProps {
  listings: ListingRead[];
}

export function StoreLinks({ listings }: StoreLinksProps) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    const onPointerDown = (e: MouseEvent) => {
      if (!containerRef.current?.contains(e.target as Node)) {
        setOpen(false);
      }
    };

    document.addEventListener("keydown", onKeyDown);
    document.addEventListener("mousedown", onPointerDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("mousedown", onPointerDown);
    };
  }, [open]);

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        disabled={listings.length === 0}
        aria-expanded={open}
        className="cursor-pointer rounded-md border border-gray-300 bg-white px-3.5 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
      >
        Store Links ({listings.length}) ▾
      </button>

      {open && (
        <ul className="absolute left-0 top-full z-10 mt-1.5 min-w-56 max-w-[calc(100vw-2rem)] rounded-lg border border-gray-200 bg-white p-1.5 shadow-lg sm:left-auto sm:right-0">
          {listings.map((l) => (
            <li key={l.id}>
              <a
                href={l.url}
                target="_blank"
                rel="noreferrer"
                className="block rounded px-2.5 py-2 text-sm font-medium text-blue-600 hover:bg-gray-50 hover:underline sm:py-1.5"
              >
                {l.store}
              </a>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
