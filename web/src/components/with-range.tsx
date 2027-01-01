"use client";

import { Suspense, type ComponentType } from "react";

import { DEFAULT_RANGE, parseRange, type Range } from "@/lib/revenue";
import { useUrlState } from "@/lib/use-url-state";

export type RangeProps = { range: Range; onRange?: (range: Range) => void };

/**
 * Gives a view the time range from the address. The static page shows the default
 * range, and the browser switches to the one in the address.
 */
export function withRange<P extends object>(View: ComponentType<P & RangeProps>) {
  function FromUrl(props: P) {
    const { params, set } = useUrlState();
    const onRange = (range: Range) =>
      set({ months: range === DEFAULT_RANGE ? null : range === 0 ? "all" : String(range) });
    return <View {...props} onRange={onRange} range={parseRange(params.get("months"))} />;
  }

  return function RangedView(props: P) {
    return (
      <Suspense fallback={<View {...props} range={DEFAULT_RANGE} />}>
        <FromUrl {...props} />
      </Suspense>
    );
  };
}
