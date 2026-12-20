import React from 'react';
import {
  Activity,
  ArrowDownRight,
  Droplets,
  PlusCircle,
  ShieldCheck,
  Waves,
} from 'lucide-react';
import { HERO_CIVIC_STATS } from '../../data/mockSignals';
import type { WaterSignal } from '../../types/signal';
import { SeverityBadge } from '../../components/ui/SeverityBadge';

interface HeroSectionProps {
  featuredSignal?: WaterSignal;
  activeAlertCount: number;
  onOpenTestSignal: () => void;
  liveMode: boolean;
}

export const HeroSection: React.FC<HeroSectionProps> = ({
  featuredSignal,
  activeAlertCount,
  onOpenTestSignal,
  liveMode,
}) => {
  return (
    <section
      id="top"
      className="relative scroll-mt-20 overflow-hidden border-b border-civic-border bg-river-50 bg-hydro-grid"
    >
      {/* Ambient water gradients */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-32 right-0 h-[440px] w-[440px] rounded-full bg-teal-400/15 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-24 -left-20 h-[360px] w-[360px] rounded-full bg-sky-400/15 blur-3xl"
      />

      <div className="relative mx-auto max-w-7xl px-4 py-14 sm:px-6 sm:py-20 lg:px-8 lg:py-24">
        <div className="grid items-center gap-12 lg:grid-cols-12 lg:gap-10">
          {/* Left editorial column */}
          <div className="lg:col-span-7">
            <div className="inline-flex flex-wrap items-center gap-2 rounded-full border border-river-700/20 bg-white/90 px-3.5 py-1.5 shadow-xs backdrop-blur-xs">
              <span className="flex h-2 w-2 rounded-full bg-teal-500" />
              <span className="text-xs font-bold tracking-wide text-river-900">
                See the signals. Protect the neighbourhood.
              </span>
            </div>

            <h1 className="mt-6 text-4xl font-extrabold tracking-tight text-river-950 sm:text-5xl lg:text-[3.35rem] lg:leading-[1.08]">
              Early water supply warnings, powered by the{' '}
              <span className="bg-gradient-to-r from-river-900 via-river-700 to-teal-600 bg-clip-text text-transparent">
                streets that share the pipe.
              </span>
            </h1>

            <p className="mt-5 max-w-2xl text-base leading-relaxed text-civic-muted sm:text-lg">
              <strong className="font-semibold text-river-900">NadhiNazar</strong> turns
              everyday household observations—sudden turbidity, chlorine spikes,
              or pressure drops—into corroborated neighbourhood alerts before
              contaminated or disrupted water fills residential sumps.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <a
                href="#radar"
                className="inline-flex items-center gap-2 rounded-xl bg-river-900 px-5 py-3 text-sm font-semibold text-white shadow-md shadow-river-900/15 transition hover:bg-river-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-river-700 focus-visible:ring-offset-2"
              >
                <Activity className="h-4 w-4 text-teal-300" />
                Explore Neighbourhood Radar
                <ArrowDownRight className="h-4 w-4 opacity-80" />
              </a>

              <button
                type="button"
                onClick={onOpenTestSignal}
                className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-civic-border bg-white px-5 py-3 text-sm font-semibold text-river-900 shadow-xs transition hover:border-river-700/40 hover:bg-river-100/60"
              >
                <PlusCircle className="h-4 w-4 text-river-700" />
                Simulate a Signal Report
              </button>
            </div>

            {/* Key civic metrics */}
            <dl className="mt-10 grid grid-cols-1 gap-4 border-t border-civic-border/90 pt-8 sm:grid-cols-3">
              {HERO_CIVIC_STATS.map((stat) => (
                <div
                  key={stat.label}
                  className="rounded-xl border border-civic-border/70 bg-white/80 p-4 backdrop-blur-xs"
                >
                  <dt className="text-xs font-semibold uppercase tracking-wider text-civic-muted">
                    {stat.label}
                  </dt>
                  <dd className="mt-1 font-mono text-2xl font-bold text-river-900">
                    {stat.value}
                  </dd>
                  <p className="mt-1 text-xs leading-snug text-civic-muted">
                    {stat.detail}
                  </p>
                </div>
              ))}
            </dl>
          </div>

          {/* Right telemetry showcase card */}
          <div className="lg:col-span-5">
            <div className="relative rounded-2xl border border-river-900/15 bg-river-950 p-5 text-white shadow-2xl shadow-river-950/20 sm:p-6">
              {/* Top status bar */}
              <div className="flex items-center justify-between border-b border-white/10 pb-4">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-teal-400/15 text-teal-300">
                    <Waves className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="font-mono text-[11px] uppercase tracking-wider text-teal-300/90">
                      {liveMode ? 'Backend Incident Feed' : 'Sample Telemetry Preview'}
                    </p>
                    <p className="text-sm font-semibold text-white">
                      {activeAlertCount} active {liveMode ? 'incidents' : 'sample clusters'}
                    </p>
                  </div>
                </div>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-teal-400/30 bg-teal-400/10 px-2.5 py-1 font-mono text-[11px] font-medium text-teal-200">
                  <span className="h-1.5 w-1.5 rounded-full bg-teal-400 animate-pulse" />
                  {liveMode ? 'LIVE API' : 'DEMO DATA'}
                </span>
              </div>

              {/* Stylized hydro-basin schematic */}
              <div className="relative mt-5 overflow-hidden rounded-xl border border-white/10 bg-[#082B36] p-4">
                <svg
                  viewBox="0 0 360 165"
                  className="h-40 w-full"
                  role="img"
                  aria-label="Schematic neighbourhood water feeder network showing corroborated signal nodes"
                >
                  {/* Subtle grid lines */}
                  <defs>
                    <pattern
                      id="hero-grid"
                      width="24"
                      height="24"
                      patternUnits="userSpaceOnUse"
                    >
                      <path
                        d="M 24 0 L 0 0 0 24"
                        fill="none"
                        stroke="rgba(186, 230, 253, 0.08)"
                        strokeWidth="1"
                      />
                    </pattern>
                  </defs>
                  <rect width="360" height="165" fill="url(#hero-grid)" />

                  {/* River / feeder canal */}
                  <path
                    d="M -10 120 C 70 95, 130 140, 210 92 C 265 60, 310 75, 370 46"
                    fill="none"
                    stroke="rgba(45, 212, 191, 0.28)"
                    strokeWidth="12"
                    strokeLinecap="round"
                  />
                  <path
                    d="M -10 120 C 70 95, 130 140, 210 92 C 265 60, 310 75, 370 46"
                    fill="none"
                    stroke="#2DD4BF"
                    strokeWidth="2"
                    strokeDasharray="5 5"
                  />

                  {/* Secondary distribution lines */}
                  <path
                    d="M 110 116 L 110 42 L 245 42"
                    fill="none"
                    stroke="rgba(186, 230, 253, 0.3)"
                    strokeWidth="2"
                  />
                  <path
                    d="M 210 92 L 245 128 L 312 128"
                    fill="none"
                    stroke="rgba(186, 230, 253, 0.3)"
                    strokeWidth="2"
                  />

                  {!liveMode && <>{/* Nominal node */}
                  <circle cx="110" cy="42" r="5" fill="#2DD4BF" />
                  <text
                    x="120"
                    y="35"
                    fill="rgba(255,255,255,0.65)"
                    fontSize="9"
                    fontFamily="monospace"
                  >
                    Feeder North · OK
                  </text>

                  {/* Advisory node */}
                  <circle cx="245" cy="128" r="5.5" fill="#F59E0B" />
                  <text
                    x="164"
                    y="147"
                    fill="rgba(253, 230, 138, 0.85)"
                    fontSize="9"
                    fontFamily="monospace"
                  >
                    Sub-Line 11 · Pressure Drop
                  </text>

                  {/* Active alert ripple */}
                  <circle
                    cx="245"
                    cy="42"
                    r="16"
                    fill="rgba(244, 63, 94, 0.22)"
                    stroke="rgba(251, 113, 133, 0.55)"
                    strokeWidth="1.2"
                  />
                  <circle cx="245" cy="42" r="6" fill="#FB7185" />
                  <text
                    x="245"
                    y="19"
                    textAnchor="middle"
                    fill="#FFE4E6"
                    fontSize="9.5"
                    fontWeight="bold"
                    fontFamily="monospace"
                  >
                    {featuredSignal ? `${featuredSignal.id} · ${featuredSignal.reportCount} ${featuredSignal.reportCount === 1 ? 'report' : 'reports'}` : 'NO CURRENT INCIDENT'}
                  </text>
                  </>}
                  {liveMode && featuredSignal && <g>
                    <circle cx="245" cy="42" r="16" fill="rgba(45, 212, 191, 0.18)" stroke="rgba(45, 212, 191, 0.7)" strokeWidth="1.2" />
                    <circle cx="245" cy="42" r="6" fill="#2DD4BF" />
                    <text x="245" y="19" textAnchor="middle" fill="#CCFBF1" fontSize="9.5" fontWeight="bold" fontFamily="monospace">{featuredSignal.id} · {featuredSignal.reportCount} reports</text>
                  </g>}
                </svg>
              </div>

              {/* Featured cluster alert readout */}
              {featuredSignal ? <div className="mt-4 rounded-xl border border-white/10 bg-white/5 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <SeverityBadge severity={featuredSignal.severity} pulse />
                  <span className="font-mono text-xs text-river-200/80">
                    {featuredSignal.updatedAgo} · Status: {featuredSignal.verificationStatus}
                  </span>
                </div>

                <h2 className="mt-3 text-base font-bold text-white">
                  {featuredSignal.wardName} — {featuredSignal.categoryLabel}
                </h2>
                <p className="mt-1.5 text-xs leading-relaxed text-river-100/80">
                  {featuredSignal.summary}
                </p>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-3 text-xs text-river-200/85">
                  <span className="inline-flex items-center gap-1.5">
                    <Droplets className="h-3.5 w-3.5 shrink-0 text-teal-300" />
                    {featuredSignal.neighbourhood}
                  </span>
                  <span className="inline-flex items-center gap-1.5 font-medium text-teal-300">
                    <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
                    {featuredSignal.reportCount} {liveMode ? '' : 'sample '}
                    {featuredSignal.reportCount === 1 ? 'report' : 'reports'}
                  </span>
                </div>
              </div> : <div className="mt-4 rounded-xl border border-dashed border-white/15 bg-white/5 p-4 text-sm text-river-100/80">{liveMode ? 'No incidents are currently returned by the backend.' : 'No sample incident is available.'}</div>}

              <p className="mt-3 text-center font-mono text-[11px] text-river-200/65">
                {liveMode ? 'Schematic view · Incident details come from the configured backend' : 'Illustrative sample scenario · No utility or government API connected'}
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
