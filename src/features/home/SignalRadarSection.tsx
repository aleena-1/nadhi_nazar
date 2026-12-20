import React, { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  Clock,
  FileText,
  Info,
  MapPin,
  MapPinned,
  PlusCircle,
  ShieldAlert,
  Users,
  Waves,
} from 'lucide-react';
import { ApiClientError, fetchIncidentDetail } from '../../services/apiClient';
import { SectionHeader } from '../../components/ui/SectionHeader';
import { SeverityBadge, VerificationBadge } from '../../components/ui/SeverityBadge';
import type { IncidentDetail, SignalSeverity, WaterSignal } from '../../types/signal';

export type SignalFilterValue = 'all' | SignalSeverity;

interface SignalRadarSectionProps {
  signals: WaterSignal[];
  selectedId: string;
  filter: SignalFilterValue;
  onFilterChange: (filter: SignalFilterValue) => void;
  onSelectId: (id: string) => void;
  onOpenTestSignal: () => void;
  onSeedDemo?: () => void;
  liveMode: boolean;
  isLoading: boolean;
  loadError: string;
  onRetry: () => void;
}

const FILTER_OPTIONS: Array<{ value: SignalFilterValue; label: string }> = [
  { value: 'all', label: 'All Signals' },
  { value: 'alert', label: 'Alerts' },
  { value: 'advisory', label: 'Advisories' },
  { value: 'watch', label: 'Watch Signals' },
  { value: 'resolved', label: 'Resolved' },
];

const NODE_COLORS: Record<SignalSeverity, string> = {
  alert: '#E11D48',
  advisory: '#D97706',
  watch: '#0284C7',
  resolved: '#0D9488',
};

function formatHistoryDate(isoString: string): string {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return 'Unknown time';
  return date.toLocaleString([], {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export const SignalRadarSection: React.FC<SignalRadarSectionProps> = ({
  signals,
  selectedId,
  filter,
  onFilterChange,
  onSelectId,
  onOpenTestSignal,
  onSeedDemo,
  liveMode,
  isLoading,
  loadError,
  onRetry,
}) => {
  const countsByFilter = useMemo(() => {
    const counts: Record<SignalFilterValue, number> = {
      all: signals.length,
      alert: 0,
      advisory: 0,
      watch: 0,
      resolved: 0,
    };
    for (const sig of signals) {
      counts[sig.severity] += 1;
    }
    return counts;
  }, [signals]);

  const filteredSignals = useMemo(() => {
    if (filter === 'all') return signals;
    return signals.filter((item) => item.severity === filter);
  }, [filter, signals]);

  const activeSignal =
    filteredSignals.find((s) => s.id === selectedId) ?? filteredSignals[0];

  const radarStats = useMemo(() => ({
    representedReports: signals.reduce((total, signal) => total + signal.reportCount, 0),
    activeIncidents: signals.filter((signal) => signal.severity !== 'resolved').length,
    affectedLocalities: new Set(signals.map((signal) => signal.localityId ?? signal.neighbourhood)).size,
    alerts: signals.filter((signal) => signal.severity === 'alert').length,
    resolved: signals.filter((signal) => signal.severity === 'resolved').length,
  }), [signals]);

  const [incidentDetail, setIncidentDetail] = useState<IncidentDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState('');
  const [detailReload, setDetailReload] = useState(0);

  useEffect(() => {
    if (!liveMode || !activeSignal) {
      setIncidentDetail(null);
      setDetailError('');
      setDetailLoading(false);
      return;
    }

    let cancelled = false;
    setDetailLoading(true);
    setDetailError('');

    void fetchIncidentDetail(activeSignal.id)
      .then((detail) => {
        if (!cancelled) setIncidentDetail(detail);
      })
      .catch((error) => {
        if (!cancelled) {
          setIncidentDetail(null);
          setDetailError(
            error instanceof ApiClientError
              ? error.message
              : 'Could not load incident history.'
          );
        }
      })
      .finally(() => {
        if (!cancelled) setDetailLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [activeSignal, liveMode, detailReload]);

  const detailSignal =
    incidentDetail !== null && incidentDetail.incident.id === activeSignal?.id
      ? incidentDetail.incident
      : activeSignal;

  return (
    <section
      id="radar"
      className="scroll-mt-20 border-b border-civic-border bg-white py-16 sm:py-24"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <SectionHeader
            eyebrow={liveMode ? 'Neighbourhood Signal Radar · Live API' : 'Neighbourhood Signal Radar · Sample Preview'}
            title="See emerging water anomalies street by street"
            description={liveMode ? 'Incidents returned by the configured NadhiNazar backend, grouped by neighbourhood and severity.' : 'Select a sample ward cluster or simulate a resident report to preview how NadhiNazar groups local observations.'}
          />

          <div className="flex shrink-0 flex-wrap gap-2 self-start lg:self-auto">
            {liveMode && onSeedDemo && (
              <button
                type="button"
                onClick={onSeedDemo}
                className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-amber-500/40 bg-amber-50 px-4 py-2.5 text-sm font-semibold text-amber-950 transition hover:bg-amber-100"
              >
                Load 3-report demo
              </button>
            )}
            <button
              type="button"
              onClick={onOpenTestSignal}
              className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-river-700/25 bg-river-100/70 px-4 py-2.5 text-sm font-semibold text-river-900 transition hover:bg-river-100"
            >
              <PlusCircle className="h-4 w-4 text-river-700" />
              {liveMode ? 'Submit Household Report' : 'Add Sample Signal'}
            </button>
          </div>
        </div>

        {!liveMode && <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-river-700/20 bg-river-50 px-4 py-2.5 text-xs text-river-900">
          <span className="inline-flex items-center gap-2 font-medium">
            <Info className="h-4 w-4 shrink-0 text-river-700" />
            <span>
              <strong>Sample / Demo Data:</strong> All wards, feeder zones, and
              reports shown here are simulated for frontend preview only.
            </span>
          </span>
          <span className="font-mono text-[11px] font-semibold text-river-700">
            Showing {filteredSignals.length} of {signals.length} {liveMode ? 'incidents' : 'sample signals'}
          </span>
        </div>}
        {liveMode && (isLoading || loadError) && <div role={loadError ? 'alert' : 'status'} className={`mt-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border px-4 py-2.5 text-xs ${loadError ? 'border-rose-200 bg-rose-50 text-rose-800' : 'border-river-700/20 bg-river-50 text-river-900'}`}>
          <span>{loadError || 'Loading incidents and localities…'}</span>
          {loadError && <button type="button" onClick={onRetry} className="font-semibold underline">Retry</button>}
        </div>}
        {liveMode && !isLoading && !loadError && signals.length === 0 && <div role="status" className="mt-6 rounded-xl border border-river-700/20 bg-river-50 px-4 py-3 text-sm text-river-900">No incidents have been reported yet. Submit a household report to start the radar.</div>}

        <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5" aria-label="Radar summary">
          {[
            { label: liveMode ? 'Reports represented' : 'Sample reports', value: radarStats.representedReports, icon: FileText },
            { label: 'Active incidents', value: radarStats.activeIncidents, icon: Activity },
            { label: 'Affected localities', value: radarStats.affectedLocalities, icon: MapPinned },
            { label: 'Alerts', value: radarStats.alerts, icon: ShieldAlert },
            { label: 'Resolved', value: radarStats.resolved, icon: Users },
          ].map(({ label, value, icon: Icon }) => (
            <div key={label} className="rounded-xl border border-civic-border bg-river-50/70 px-3.5 py-3 sm:px-4">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-semibold uppercase tracking-wide text-civic-muted">{label}</span>
                <Icon className="h-3.5 w-3.5 shrink-0 text-river-700" aria-hidden="true" />
              </div>
              <p className="mt-1 font-mono text-xl font-bold text-river-900">{value}</p>
            </div>
          ))}
        </div>

        {/* Filter bar */}
        <div
          className="mt-6 flex flex-wrap items-center gap-2"
          role="group"
          aria-label="Filter water signals by severity"
        >
          {FILTER_OPTIONS.map((option) => {
            const isActive = filter === option.value;
            const count = countsByFilter[option.value];
            return (
              <button
                key={option.value}
                type="button"
                aria-pressed={isActive}
                onClick={() => onFilterChange(option.value)}
                className={`cursor-pointer rounded-full px-4 py-1.5 text-xs font-semibold transition sm:text-sm ${
                  isActive
                    ? 'bg-river-900 text-white shadow-xs'
                    : 'border border-civic-border bg-river-50 text-civic-muted hover:border-river-700/40 hover:text-river-900'
                }`}
              >
                {option.label}{' '}
                <span
                  className={`ml-1 font-mono text-[11px] ${
                    isActive ? 'text-teal-300' : 'text-civic-muted/80'
                  }`}
                >
                  ({count})
                </span>
              </button>
            );
          })}
        </div>

        {/* Two-column radar board */}
        <div className="mt-8 grid gap-6 lg:grid-cols-12">
          {/* Left: Interactive Hydro-Basin Map Schematic */}
          <div className="flex flex-col justify-between rounded-2xl border border-civic-border bg-river-950 p-5 text-white lg:col-span-6">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Waves className="h-4 w-4 text-teal-300" />
                  <h3 className="text-sm font-bold tracking-wide text-white">
                    Basin & Distribution Schematic
                  </h3>
                </div>
                <span className="font-mono text-[11px] text-river-200/75">
                  Illustrative map · approximate public zones
                </span>
              </div>

              <div className="relative mt-4 overflow-hidden rounded-xl border border-white/10 bg-[#072630]">
                <svg
                  viewBox="0 0 100 85"
                  className="aspect-[16/11] w-full"
                  role="img"
                  aria-label={`Interactive schematic ward map showing ${liveMode ? 'backend incidents' : 'simulated water supply signals'}`}
                >
                  <defs>
                    <pattern
                      id="radar-grid"
                      width="10"
                      height="10"
                      patternUnits="userSpaceOnUse"
                    >
                      <path
                        d="M 10 0 L 0 0 0 10"
                        fill="none"
                        stroke="rgba(186, 230, 253, 0.07)"
                        strokeWidth="0.3"
                      />
                    </pattern>
                  </defs>
                  <rect width="100" height="85" fill="url(#radar-grid)" />

                  {/* River channel */}
                  <path
                    d="M -5 24 C 24 18, 42 46, 68 32 C 84 23, 94 26, 105 18"
                    fill="none"
                    stroke="rgba(45, 212, 191, 0.2)"
                    strokeWidth="4.5"
                    strokeLinecap="round"
                  />
                  <path
                    d="M -5 24 C 24 18, 42 46, 68 32 C 84 23, 94 26, 105 18"
                    fill="none"
                    stroke="rgba(45, 212, 191, 0.55)"
                    strokeWidth="0.6"
                    strokeDasharray="1.5 1.5"
                  />

                  {/* Municipal trunk mains */}
                  <path
                    d="M 20 26 L 33 52 L 48 71 L 77 64 L 64 36"
                    fill="none"
                    stroke="rgba(186, 230, 253, 0.22)"
                    strokeWidth="0.7"
                  />
                  <path
                    d="M 33 52 L 64 36"
                    fill="none"
                    stroke="rgba(186, 230, 253, 0.22)"
                    strokeWidth="0.7"
                  />

                  {/* Signal nodes */}
                  {filteredSignals.map((sig) => {
                    const isSelected = activeSignal?.id === sig.id;
                    const color = NODE_COLORS[sig.severity];

                    return (
                      <g
                        key={sig.id}
                        role="button"
                        tabIndex={0}
                        aria-pressed={isSelected}
                        aria-label={`Inspect ${sig.id}: ${sig.wardName}, ${sig.categoryLabel}`}
                        className="cursor-pointer focus:outline-none"
                        onClick={() => onSelectId(sig.id)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter' || e.key === ' ') {
                            e.preventDefault();
                            onSelectId(sig.id);
                          }
                        }}
                      >
                        {isSelected && (
                          <circle
                            cx={sig.mapX}
                            cy={sig.mapY}
                            r="6.2"
                            fill="none"
                            stroke="#5EEAD4"
                            strokeWidth="0.7"
                            strokeDasharray="1.2 1"
                          />
                        )}
                        <circle
                          cx={sig.mapX}
                          cy={sig.mapY}
                          r={isSelected ? '3.3' : '2.4'}
                          fill={color}
                          stroke="#FFFFFF"
                          strokeWidth={isSelected ? '0.9' : '0.5'}
                        />
                        <text
                          x={sig.mapX}
                          y={sig.mapY - 4.5}
                          textAnchor="middle"
                          fill={isSelected ? '#FFFFFF' : 'rgba(224, 242, 254, 0.78)'}
                          fontSize="2.8"
                          fontFamily="monospace"
                          fontWeight={isSelected ? '700' : '500'}
                        >
                          {sig.id}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>
            </div>

            {/* Selected signal detail drawer inside dark panel */}
            {isLoading ? (
              <div role="status" className="mt-4 rounded-xl border border-white/10 bg-white/5 p-5 text-sm text-river-200/80">
                Loading signal nodes…
              </div>
            ) : detailSignal ? (
              <div className="mt-4 rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-teal-300">
                      {detailSignal.id}
                    </span>
                    <SeverityBadge severity={detailSignal.severity} pulse />
                    <VerificationBadge status={detailSignal.verificationStatus} tone="dark" />
                    {detailSignal.isSimulated && (
                      <span className="rounded-full border border-teal-300/30 bg-teal-400/15 px-2 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wide text-teal-200">
                        Session Demo
                      </span>
                    )}
                  </div>
                </div>

                <h4 className="mt-2.5 text-base font-bold text-white">
                  {detailSignal.wardName} · {detailSignal.categoryLabel}
                </h4>
                <p className="mt-1.5 text-sm leading-relaxed text-river-100/80">
                  {detailSignal.summary}
                </p>

                <div className="mt-4 grid grid-cols-2 gap-3 border-t border-white/10 pt-3 text-xs text-river-200/85 sm:grid-cols-3">
                  <div className="flex items-center gap-1.5">
                    <MapPin className="h-3.5 w-3.5 shrink-0 text-teal-300" />
                    <span className="truncate">Approx. {detailSignal.coordinatesLabel}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Users className="h-3.5 w-3.5 shrink-0 text-teal-300" />
                    <span>
                      {detailSignal.reportCount} {detailSignal.isSimulated ? 'sample ' : ''}
                      {detailSignal.reportCount === 1 ? 'report' : 'reports'}
                    </span>
                  </div>
                  <div className="col-span-2 flex items-center gap-1.5 sm:col-span-1">
                    <Clock className="h-3.5 w-3.5 shrink-0 text-teal-300" />
                    <span>{detailSignal.timeWindow}</span>
                  </div>
                </div>

                <div className="mt-4 border-t border-white/10 pt-4">
                  <div className="flex items-center justify-between gap-3">
                    <h5 className="text-xs font-bold uppercase tracking-wider text-teal-200">
                      Incident history
                    </h5>
                    {liveMode && detailError && (
                      <button
                        type="button"
                        onClick={() => setDetailReload((value) => value + 1)}
                        className="text-xs font-semibold text-teal-200 underline hover:text-white"
                      >
                        Retry
                      </button>
                    )}
                  </div>

                  {detailLoading ? (
                    <p role="status" className="mt-2 text-xs text-river-200/75">
                      Loading chronological updates…
                    </p>
                  ) : detailError ? (
                    <p role="alert" className="mt-2 text-xs text-rose-200">
                      {detailError}
                    </p>
                  ) : liveMode && incidentDetail?.history.length === 0 ? (
                    <p className="mt-2 text-xs text-river-200/75">
                      No status changes have been recorded yet.
                    </p>
                  ) : liveMode ? (
                    <ol className="mt-3 space-y-3 border-l border-teal-300/25 pl-4">
                      {incidentDetail?.history.map((entry) => (
                        <li key={entry.eventId} className="relative text-xs text-river-100/80">
                          <span className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full border-2 border-river-950 bg-teal-300" />
                          <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                            <span className="font-semibold text-white">
                              {entry.previousSeverity
                                ? `${entry.previousSeverity} → ${entry.newSeverity}`
                                : `Created as ${entry.newSeverity}`}
                            </span>
                            <time className="font-mono text-[10px] text-river-200/60">
                              {formatHistoryDate(entry.changedAt)}
                            </time>
                          </div>
                          <p className="mt-1 text-river-200/70">
                            {entry.actorLabel} · {entry.corroborationCount} corroborating{' '}
                            {entry.corroborationCount === 1 ? 'report' : 'reports'}
                          </p>
                          {entry.reasons.map((reason) => (
                            <p key={reason} className="mt-1 leading-relaxed text-river-200/65">
                              {reason}
                            </p>
                          ))}
                        </li>
                      ))}
                    </ol>
                  ) : (
                    <div className="mt-3 space-y-2 text-xs text-river-200/75">
                      <p>Sample explanation; no backend history is attached.</p>
                      {detailSignal.detectionReasons.map((reason) => (
                        <p key={reason} className="leading-relaxed">{reason}</p>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="mt-4 rounded-xl border border-dashed border-white/15 bg-white/5 p-5 text-center">
                <p className="text-sm font-semibold text-white">
                  No nodes visible under this severity filter
                </p>
                <p className="mt-1 text-xs text-river-200/75">
                  {liveMode ? 'No incidents match this severity filter.' : <>Choose &ldquo;All Signals&rdquo; or add a sample signal to inspect nodes.</>}
                </p>
              </div>
            )}
          </div>

          {/* Right: Synchronized Ward Signal Feed */}
          <div className="flex flex-col gap-3.5 lg:col-span-6">
            {filteredSignals.length === 0 ? (
              isLoading ? (
                <div role="status" className="flex min-h-[260px] flex-col justify-center gap-3 rounded-2xl border border-civic-border bg-river-50 p-8">
                  <div className="h-4 w-2/3 animate-pulse rounded bg-river-200" />
                  <div className="h-4 w-5/6 animate-pulse rounded bg-river-200/70" />
                  <div className="h-4 w-1/2 animate-pulse rounded bg-river-200/50" />
                  <span className="text-xs text-civic-muted">Loading incidents…</span>
                </div>
              ) :
              <div className="flex h-full min-h-[260px] flex-col items-center justify-center rounded-2xl border border-dashed border-civic-border bg-river-50 p-8 text-center">
                <p className="text-sm font-semibold text-river-900">
                  {liveMode ? 'No incidents match this filter right now.' : 'No sample signals match this filter right now.'}
                </p>
                <p className="mt-1 text-xs text-civic-muted">
                  {liveMode ? 'Choose another severity or submit a household report.' : 'Switch back to All Signals or simulate a new sample report.'}
                </p>
                <button
                  type="button"
                  onClick={() => onFilterChange('all')}
                  className="mt-4 cursor-pointer rounded-lg border border-civic-border bg-white px-3.5 py-2 text-xs font-semibold text-river-900 hover:bg-river-100"
                >
                  Show All Signals
                </button>
              </div>
            ) : (
              filteredSignals.map((signal) => {
                const isSelected = activeSignal?.id === signal.id;

                return (
                  <button
                    key={signal.id}
                    type="button"
                    aria-pressed={isSelected}
                    onClick={() => onSelectId(signal.id)}
                    className={`w-full cursor-pointer rounded-2xl border p-4 text-left transition sm:p-5 ${
                      isSelected
                        ? 'border-river-700 bg-river-50 shadow-sm ring-1 ring-river-700/20'
                        : 'border-civic-border bg-white hover:border-river-700/40 hover:bg-river-50/50'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-river-700">
                          {signal.id}
                        </span>
                        <SeverityBadge severity={signal.severity} />
                        {signal.isSimulated && (
                          <span className="rounded-full bg-teal-100 px-2 py-0.5 font-mono text-[10px] font-semibold uppercase text-teal-800">
                            Simulated
                          </span>
                        )}
                      </div>
                      <span className="font-mono text-xs text-civic-muted">
                        {signal.updatedAgo}
                      </span>
                    </div>

                    <div className="mt-2.5 flex flex-wrap items-baseline justify-between gap-2">
                      <h3 className="text-base font-bold text-river-950">
                        {signal.wardName}
                      </h3>
                      <span className="text-xs font-semibold text-river-800">
                        {signal.categoryLabel}
                      </span>
                    </div>

                    <p className="mt-1.5 line-clamp-2 text-sm text-civic-muted">
                      {signal.summary}
                    </p>

                    <div className="mt-3.5 flex flex-wrap items-center justify-between gap-3 border-t border-civic-border/70 pt-3 text-xs text-civic-muted">
                      <span className="inline-flex items-center gap-1.5 font-medium text-river-900">
                        <MapPin className="h-3.5 w-3.5 shrink-0 text-river-700" />
                        Approx. {signal.neighbourhood}
                      </span>
                      <div className="flex flex-wrap items-center gap-3">
                        <span className="inline-flex items-center gap-1">
                          <Users className="h-3.5 w-3.5 shrink-0 text-river-700" />
                    {signal.reportCount} {signal.isSimulated ? 'sample ' : ''}
                          {signal.reportCount === 1 ? 'report' : 'reports'}
                        </span>
                        <VerificationBadge status={signal.verificationStatus} />
                      </div>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>
      </div>
    </section>
  );
};
