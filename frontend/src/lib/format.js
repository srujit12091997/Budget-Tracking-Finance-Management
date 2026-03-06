export function classNames(...tokens) {
  return tokens.filter(Boolean).join(" ");
}

export function toNumber(value, fallback = 0) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

export function formatCurrency(value, options = {}) {
  const amount = toNumber(value, 0);
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: options.currency || "USD",
    minimumFractionDigits: options.minimumFractionDigits ?? 2,
    maximumFractionDigits: options.maximumFractionDigits ?? 2,
  }).format(amount);
}

export function formatDate(value) {
  if (!value) return "-";
  const dt = typeof value === "string" ? new Date(value) : value;
  if (Number.isNaN(dt.getTime())) return String(value);
  return new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(dt);
}

export function formatCompactDate(value) {
  if (!value) return "-";
  const dt = typeof value === "string" ? new Date(value) : value;
  if (Number.isNaN(dt.getTime())) return String(value);
  return new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric" }).format(dt);
}

export function formatMonthLabel(monthValue) {
  if (!monthValue) return "-";
  const [year, month] = String(monthValue).split("-");
  const dt = new Date(Number(year), Number(month) - 1, 1);
  if (Number.isNaN(dt.getTime())) return String(monthValue);
  return new Intl.DateTimeFormat("en-US", { month: "short", year: "numeric" }).format(dt);
}

export function formatPercent(value, maximumFractionDigits = 1) {
  const amount = toNumber(value, 0);
  return `${amount.toFixed(maximumFractionDigits)}%`;
}
