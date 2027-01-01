import { change, money } from "@/lib/format";
import { bridge } from "@/lib/revenue";
import type { Month } from "@/lib/types";

/** How opening MRR became closing MRR. Each bar starts where the last one ended. */
export function Bridge({ months, currency }: { months: Month[]; currency: string }) {
  const steps = bridge(months);
  const top = Math.max(...steps.flatMap((step) => [step.from, step.to]), 1);

  return (
    <ol className="bridge">
      {steps.map((step, index) => {
        const left = (Math.min(step.from, step.to) / top) * 100;
        const width = (Math.abs(step.to - step.from) / top) * 100;
        return (
          <li data-kind={step.kind} key={step.key}>
            <span className="bridge-label">{step.label}</span>
            <span className="bridge-track">
              <span className="bridge-bar" style={{ left: `${left}%`, width: `${width}%` }} />
              {index < steps.length - 1 ? (
                <span className="bridge-link" style={{ left: `${(step.to / top) * 100}%` }} />
              ) : null}
            </span>
            <span className="bridge-amount">
              {step.kind === "total"
                ? money(step.to, currency)
                : change(step.to - step.from, currency)}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
