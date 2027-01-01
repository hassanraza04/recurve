"use client";

import { usePathname, useSearchParams } from "next/navigation";

/** Read a value from the address, and change it without leaving the page. */
export function useUrlState() {
  const params = useSearchParams();
  const pathname = usePathname();

  function set(changes: Record<string, string | null>, mode: "push" | "replace" = "replace") {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(changes)) {
      if (value === null) next.delete(key);
      else next.set(key, value);
    }
    const query = next.toString();
    const url = `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}${pathname}${query ? `?${query}` : ""}`;
    window.history[mode === "push" ? "pushState" : "replaceState"](null, "", url);
  }

  return { params, set };
}
