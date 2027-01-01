import React from "react";

interface BrandLogoProps {
  compact?: boolean;
}

export const BrandLogo: React.FC<BrandLogoProps> = ({ compact = false }) => (
  <div className="group flex items-center gap-3 select-none">
    <div className="bf-logo-float relative flex h-10 w-10 shrink-0 items-center justify-center">
      <div className="absolute inset-0 rounded-xl bg-gradient-to-br from-[#00DFA2]/30 via-[#22D3EE]/20 to-[#6366F1]/25 blur-md transition duration-500 group-hover:blur-lg" />
      <svg
        viewBox="0 0 56 56"
        className="relative h-10 w-10 transition duration-300 group-hover:scale-105"
        fill="none"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="bf-logo-edge" x1="4" y1="4" x2="52" y2="52" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#00DFA2" />
            <stop offset="55%" stopColor="#22D3EE" />
            <stop offset="100%" stopColor="#6366F1" />
          </linearGradient>
          <linearGradient id="bf-logo-fill" x1="4" y1="4" x2="52" y2="52" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#142640" />
            <stop offset="100%" stopColor="#070D17" />
          </linearGradient>
        </defs>
        <path
          d="M28 3L50 15.5V40.5L28 53L6 40.5V15.5L28 3Z"
          fill="url(#bf-logo-fill)"
          stroke="url(#bf-logo-edge)"
          strokeWidth="2.3"
          strokeLinejoin="round"
        />
        <path
          d="M28 9.5L44 18.7V37.3L28 46.5L12 37.3V18.7L28 9.5Z"
          fill="#00DFA2"
          fillOpacity="0.08"
          stroke="#00DFA2"
          strokeOpacity="0.32"
          strokeWidth="1"
          strokeLinejoin="round"
        />
        <path
          d="M20.2 18.5H29.6C33 18.5 35.2 20.4 35.2 23.2C35.2 25.3 34 26.8 32.1 27.4C34.6 28 36.2 29.8 36.2 32.5C36.2 35.8 33.6 37.8 29.6 37.8H20.2V18.5ZM24.3 26H28.9C30.5 26 31.4 25.1 31.4 23.8C31.4 22.6 30.5 21.8 28.9 21.8H24.3V26ZM24.3 34.4H29.3C31 34.4 32.1 33.4 32.1 31.9C32.1 30.5 31 29.5 29.3 29.5H24.3V34.4Z"
          fill="#F8FAFC"
        />
        <path
          d="M15 31.8C19 38.6 28 41.6 38.2 36.3"
          stroke="url(#bf-logo-edge)"
          strokeWidth="1.9"
          strokeLinecap="round"
          strokeDasharray="3.5 2.5"
          className="bf-flow-dash"
        />
        <circle cx="43.8" cy="14" r="3.4" fill="#00DFA2" />
        <circle cx="43.8" cy="14" r="1.4" fill="#041310" />
      </svg>
    </div>

    {!compact && (
      <div className="min-w-0">
        <div className="font-display text-[17px] font-bold leading-tight tracking-tight text-bf-text">
          BudgetFlow <span className="bf-gradient-text">AI</span>
        </div>
        <div className="mt-0.5 text-[10px] font-medium uppercase tracking-[0.16em] text-bf-muted">
          Cost Guard
        </div>
      </div>
    )}
  </div>
);
