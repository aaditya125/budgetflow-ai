import React from "react";

const STYLES: Record<string, string> = {
  completed: "border-bf-accent/30 bg-bf-accent/10 text-bf-accent",
  fallback_completed: "border-sky-400/30 bg-sky-400/10 text-sky-300",
  connected: "border-bf-accent/30 bg-bf-accent/10 text-bf-accent",
  healthy: "border-bf-accent/30 bg-bf-accent/10 text-bf-accent",
  warning: "border-amber-400/35 bg-amber-400/10 text-amber-300",
  exceeded: "border-red-400/40 bg-red-400/15 text-red-300",
  rejected_budget: "border-red-400/40 bg-red-400/15 text-red-300",
  rejected_strict: "border-amber-400/40 bg-amber-400/15 text-amber-300",
  failed: "border-red-400/40 bg-red-400/15 text-red-300",
  uncertain: "border-amber-400/40 bg-amber-400/15 text-amber-300",
  disconnected: "border-red-400/35 bg-red-400/10 text-red-300",
  unconfigured: "border-slate-500/40 bg-slate-500/10 text-slate-300",
  unknown: "border-slate-500/40 bg-slate-500/10 text-slate-300",
  local: "border-bf-accent/30 bg-bf-accent/10 text-bf-accent",
  budget_cloud: "border-blue-400/30 bg-blue-400/10 text-blue-300",
  premium_cloud: "border-purple-400/30 bg-purple-400/10 text-purple-300",
};

const LABELS: Record<string, string> = {
  completed: "Completed",
  fallback_completed: "Local Fallback",
  rejected_budget: "Budget Blocked",
  rejected_strict: "Strict Blocked",
  failed: "Failed",
  uncertain: "Uncertain Held",
  local: "Local",
  budget_cloud: "Budget Cloud",
  premium_cloud: "Premium Cloud",
  connected: "Connected",
  disconnected: "Offline",
  unconfigured: "Key Missing",
  unknown: "Untested",
  healthy: "Healthy",
  warning: "Warning",
  exceeded: "Exceeded",
};

export const StatusBadge: React.FC<{ value: string; className?: string }> = ({
  value,
  className = "",
}) => {
  const style = STYLES[value] ?? "border-bf-border bg-bf-bg/60 text-bf-muted";
  const label = LABELS[value] ?? value.replace(/_/g, " ");
  return (
    <span
      className={`inline-flex items-center whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${style} ${className}`}
    >
      {label}
    </span>
  );
};
