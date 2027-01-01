import type { CurrencyCode } from "../types/api";

export function formatMoney(
  usdAmount: string | number,
  inrEstimate: string | number,
  currency: CurrencyCode,
  options?: { precise?: boolean }
): string {
  const numUsd = Number(usdAmount);
  const numInr = Number(inrEstimate);
  if (currency === "INR") {
    const digits = options?.precise ? (numInr < 1 && numInr > 0 ? 4 : 2) : numInr >= 100 ? 0 : 2;
    return `₹${numInr.toLocaleString("en-IN", {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    })}`;
  }
  const digits = options?.precise ? (numUsd < 0.01 && numUsd > 0 ? 6 : 4) : 2;
  return `$${numUsd.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })}`;
}

export function formatCompactNumber(value: number): string {
  if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(2)}M`;
  if (value >= 1_000) return `${(value / 1_000).toFixed(1)}k`;
  return value.toLocaleString("en-US");
}

export function formatTimestamp(iso: string, timeZone?: string): string {
  try {
    return new Intl.DateTimeFormat("en-IN", {
      month: "short",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      timeZone: timeZone || undefined,
    }).format(new Date(iso));
  } catch {
    return new Date(iso).toLocaleString();
  }
}

export function formatDateShort(iso: string): string {
  try {
    return new Intl.DateTimeFormat("en-IN", {
      year: "numeric",
      month: "short",
      day: "2-digit",
    }).format(new Date(iso));
  } catch {
    return iso.slice(0, 10);
  }
}

export const ROUTING_POLICY_LABELS: Record<string, string> = {
  local_first: "Local First",
  local_only: "Local Only",
  cloud_only: "Cloud Only",
  budget_aware_fallback: "Budget-Aware Fallback",
  lowest_cost: "Lowest Cost",
};
