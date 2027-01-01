import React from "react";
import { AlertTriangle, Inbox, Loader2, RefreshCw } from "lucide-react";

export const LoadingState: React.FC<{ label?: string }> = ({ label = "Loading data..." }) => (
  <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-bf-muted">
    <Loader2 className="h-6 w-6 animate-spin text-bf-accent" />
    <p className="text-sm">{label}</p>
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({
  message,
  onRetry,
}) => (
  <div className="bf-card flex flex-col items-center justify-center gap-3 border-bf-danger/35 p-8 text-center">
    <div className="flex h-11 w-11 items-center justify-center rounded-full bg-bf-danger/15 text-red-400">
      <AlertTriangle className="h-5 w-5" />
    </div>
    <p className="max-w-md text-sm text-bf-text">{message}</p>
    {onRetry && (
      <button type="button" onClick={onRetry} className="bf-btn-secondary mt-1">
        <RefreshCw className="h-4 w-4" /> Retry
      </button>
    )}
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div className="bf-card flex flex-col items-center justify-center gap-2.5 p-10 text-center">
    <div className="flex h-11 w-11 items-center justify-center rounded-full bg-bf-bg text-bf-muted">
      <Inbox className="h-5 w-5" />
    </div>
    <h3 className="text-base font-semibold text-bf-text">{title}</h3>
    <p className="max-w-md text-sm text-bf-muted">{description}</p>
    {action && <div className="mt-2">{action}</div>}
  </div>
);
