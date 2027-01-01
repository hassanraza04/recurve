export function money(value: number, currency: string): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(value);
}

/** A change, with its sign. Zero has none. */
export function change(value: number, currency: string): string {
  const amount = money(Math.abs(value), currency);
  if (Math.round(value) === 0) return amount;
  return value > 0 ? `+${amount}` : `\u2212${amount}`;
}

export function axisMoney(value: number, currency: string): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    notation: value >= 10_000 ? "compact" : "standard",
    maximumFractionDigits: 0,
  }).format(value);
}

export function percent(value: number | null, digits = 1): string {
  return value === null ? "Not yet" : `${(value * 100).toFixed(digits)}%`;
}

const utc = (options: Intl.DateTimeFormatOptions) => (value: string) =>
  new Intl.DateTimeFormat("en-US", { ...options, timeZone: "UTC" }).format(new Date(value));

export const monthShort = utc({ month: "short", year: "numeric" });
export const monthLong = utc({ month: "long", year: "numeric" });
export const day = utc({ month: "short", day: "numeric", year: "numeric" });

export function plural(count: number, noun: string): string {
  return `${count.toLocaleString("en-US")} ${noun}${count === 1 ? "" : "s"}`;
}
