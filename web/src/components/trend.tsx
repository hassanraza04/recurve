"use client";

import { useState, type KeyboardEvent, type PointerEvent } from "react";

import { axisMoney, money, monthShort } from "@/lib/format";
import { ticks } from "@/lib/revenue";

type Point = { month: string; value: number; note?: string };

/** MRR over time, from a zero baseline. */
export function Trend({
  points,
  currency,
  label,
  small = false,
}: {
  points: Point[];
  currency: string;
  label: string;
  small?: boolean;
}) {
  const [active, setActive] = useState<number | null>(null);
  const scale = ticks(Math.max(...points.map((point) => point.value)), small ? 2 : 4);
  const top = scale.at(-1) ?? 1;
  const x = (index: number) => (points.length > 1 ? (index / (points.length - 1)) * 100 : 50);
  const y = (value: number) => 100 - (value / top) * 100;

  const line = points.map((p, i) => `${i ? "L" : "M"}${x(i)} ${y(p.value)}`).join("");
  const area = `${line}L${x(points.length - 1)} 100L${x(0)} 100Z`;
  const shown = active === null ? null : points[active];
  const last = points.length - 1;
  const every = Math.max(1, Math.ceil(points.length / (small ? 3 : 6)));

  function follow(event: PointerEvent<HTMLDivElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    const share = (event.clientX - box.left) / box.width;
    setActive(Math.min(last, Math.max(0, Math.round(share * last))));
  }

  function step(event: KeyboardEvent) {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!move) return;
    event.preventDefault();
    setActive((now) => Math.min(last, Math.max(0, (now ?? last) + move)));
  }

  return (
    <div className={small ? "trend trend-small" : "trend"}>
      <div
        aria-label={`${label}. Use the left and right arrow keys to read each month.`}
        aria-valuemax={last}
        aria-valuemin={0}
        aria-valuenow={active ?? last}
        aria-valuetext={`${monthShort(points[active ?? last].month)}: ${money(points[active ?? last].value, currency)}`}
        className="plot"
        onBlur={() => setActive(null)}
        onKeyDown={step}
        onPointerDown={follow}
        onPointerLeave={() => setActive(null)}
        onPointerMove={follow}
        role="slider"
        tabIndex={0}
      >
        {scale.map((tick) => (
          <span className="gridline" key={tick} style={{ top: `${y(tick)}%` }}>
            <span>{axisMoney(tick, currency)}</span>
          </span>
        ))}
        <svg aria-hidden="true" preserveAspectRatio="none" viewBox="0 0 100 100">
          <path className="area" d={area} />
          <path className="line" d={line} vectorEffect="non-scaling-stroke" />
        </svg>
        {shown && active !== null ? (
          <span className="crosshair" style={{ left: `${x(active)}%` }} />
        ) : null}
        <span
          className="dot"
          style={{ left: `${x(active ?? last)}%`, top: `${y(points[active ?? last].value)}%` }}
        />
        {shown && active !== null ? (
          <span
            className="tooltip"
            style={{
              left: `${x(active)}%`,
              transform: `translateX(${-x(active)}%)`,
            }}
          >
            <strong>{money(shown.value, currency)}</strong>
            {monthShort(shown.month)}
            {shown.note ? <span>{shown.note}</span> : null}
          </span>
        ) : null}
      </div>
      <div aria-hidden="true" className="x-axis">
        {points.map((point, index) =>
          (last - index) % every === 0 ? (
            <span
              data-edge={index === last ? "end" : index === 0 ? "start" : undefined}
              data-minor={((last - index) / every) % 2 === 1 || undefined}
              key={point.month}
              style={{ left: `${x(index)}%` }}
            >
              {monthShort(point.month)}
            </span>
          ) : null,
        )}
      </div>
    </div>
  );
}
