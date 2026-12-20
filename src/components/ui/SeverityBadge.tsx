import React from 'react';
import type { SignalSeverity, VerificationStatus } from '../../types/signal';

const SEVERITY_STYLES: Record<
  SignalSeverity,
  { container: string; dot: string; label: string }
> = {
  alert: {
    container: 'bg-rose-50 text-rose-800 border-rose-200',
    dot: 'bg-rose-600',
    label: 'Alert',
  },
  advisory: {
    container: 'bg-amber-50 text-amber-800 border-amber-200',
    dot: 'bg-amber-500',
    label: 'Advisory',
  },
  watch: {
    container: 'bg-sky-50 text-sky-800 border-sky-200',
    dot: 'bg-sky-600',
    label: 'Watch',
  },
  resolved: {
    container: 'bg-teal-50 text-teal-800 border-teal-200',
    dot: 'bg-teal-600',
    label: 'Resolved',
  },
};

const VERIFICATION_STYLES: Record<
  VerificationStatus,
  { container: string; label: string }
> = {
  suspected: {
    container: 'bg-amber-50/80 text-amber-900 border-amber-300/70',
    label: 'Suspected',
  },
  verified: {
    container: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    label: 'Steward Verified',
  },
  dismissed: {
    container: 'bg-slate-100 text-slate-700 border-slate-300',
    label: 'Dismissed',
  },
};

interface SeverityBadgeProps {
  severity: SignalSeverity;
  pulse?: boolean;
}

export const SeverityBadge: React.FC<SeverityBadgeProps> = ({
  severity,
  pulse = false,
}) => {
  const style = SEVERITY_STYLES[severity];

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold tracking-tight ${style.container}`}
    >
      <span className="relative flex h-2 w-2">
        {pulse && severity !== 'resolved' && (
          <span
            className={`absolute inline-flex h-full w-full rounded-full opacity-75 animate-ping ${style.dot}`}
          />
        )}
        <span className={`relative inline-flex h-2 w-2 rounded-full ${style.dot}`} />
      </span>
      {style.label}
    </span>
  );
};

interface VerificationBadgeProps {
  status: VerificationStatus;
  tone?: 'light' | 'dark';
}

export const VerificationBadge: React.FC<VerificationBadgeProps> = ({
  status,
  tone = 'light',
}) => {
  const style = VERIFICATION_STYLES[status];
  const darkOverride =
    tone === 'dark'
      ? status === 'verified'
        ? 'bg-emerald-400/15 text-emerald-200 border-emerald-400/35'
        : status === 'dismissed'
          ? 'bg-white/10 text-slate-200 border-white/20'
          : 'bg-amber-400/15 text-amber-200 border-amber-300/35'
      : style.container;

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-semibold tracking-tight ${darkOverride}`}
    >
      {style.label}
    </span>
  );
};
