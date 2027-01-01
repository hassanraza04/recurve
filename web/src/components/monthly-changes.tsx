"use client";

import { useState } from "react";

import { change, monthShort } from "@/lib/format";
import type { Month } from "@/lib/types";

const gained = (m: Month) => m.new_mrr + m.expansion_mrr + m.reactivation_mrr;
const lost = (m: Month) => -(m.contraction_mrr + m.churned_mrr);

/** MRR gained above the line and lost below it, month by month. */
export function MonthlyChanges({ months, currency }: { months: Month[]; currency: string }) {
  const [active, setActive] = useState<number | null>(null);
  const up = Math.max(...months.map(gained), 1);
  const down = Math.max(...months.map(lost), 1);
  const total = up + down;
  const shown = active === null ? null : months[active];
  const every = Math.ceil(months.length / 6);

  return (
    <div>
      <ul className="legend">
        <li data-kind="gain">Gained</li>
        <li data-kind="loss">Lost</li>
      </ul>
      <div className="changes" onPointerLeave={() => setActive(null)}>
        {months.map((row, index) => (
          <button
            aria-label={`${monthShort(row.month)}: gained ${change(gained(row), currency)}, lost ${change(-lost(row), currency)}`}
            data-active={active === index || undefined}
            key={row.month}
            onBlur={() => setActive(null)}
            onFocus={() => setActive(index)}
            onPointerEnter={() => setActive(index)}
            type="button"
          >
            <span
              className="changes-up"
              style={{
                bottom: `${(down / total) * 100}%`,
                height: `${(gained(row) / total) * 100}%`,
              }}
            />
            <span
              className="changes-down"
              style={{ top: `${(up / total) * 100}%`, height: `${(lost(row) / total) * 100}%` }}
            />
          </button>
        ))}
        <span className="changes-zero" style={{ top: `${(up / total) * 100}%` }} />
        {shown && active !== null ? (
          <span
            className="tooltip"
            style={{
              left: `${((active + 0.5) / months.length) * 100}%`,
              transform: `translateX(${-((active + 0.5) / months.length) * 100}%)`,
            }}
          >
            <strong>{change(shown.ending_mrr - shown.starting_mrr, currency)}</strong>
            {monthShort(shown.month)}
            <span>
              Gained {change(gained(shown), currency)}, lost {change(-lost(shown), currency)}
            </span>
          </span>
        ) : null}
      </div>
      <div aria-hidden="true" className="changes-axis">
        {months.map((row, index) => (
          <span key={row.month}>
            {(months.length - 1 - index) % every === 0 ? (
              <i data-minor={((months.length - 1 - index) / every) % 2 === 1 || undefined}>
                {monthShort(row.month)}
              </i>
            ) : null}
          </span>
        ))}
      </div>
    </div>
  );
}
