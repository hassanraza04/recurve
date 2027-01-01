import { RANGES, rangeLabel, type Range } from "@/lib/revenue";

import { Choice } from "./choice";

const options = RANGES.map((range) => ({ value: range, label: rangeLabel(range) }));

export function RangeChoice(props: { value: Range; onChange?: (range: Range) => void }) {
  return <Choice label="Time range" options={options} {...props} />;
}
