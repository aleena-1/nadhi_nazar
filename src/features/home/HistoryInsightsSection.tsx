import React, { useMemo } from 'react';
import { BarChart3, History, Info } from 'lucide-react';
import { SectionHeader } from '../../components/ui/SectionHeader';
import type { WaterSignal } from '../../types/signal';

interface HistoryInsightsSectionProps {
  signals: WaterSignal[];
  liveMode: boolean;
}

export const HistoryInsightsSection: React.FC<HistoryInsightsSectionProps> = ({ signals, liveMode }) => {
  const categories = useMemo(() => {
    const counts = new Map<string, number>();
    signals.forEach((signal) => counts.set(signal.categoryLabel, (counts.get(signal.categoryLabel) ?? 0) + signal.reportCount));
    return [...counts.entries()].sort((a, b) => b[1] - a[1]);
  }, [signals]);
  const maxCount = categories[0]?.[1] ?? 1;

  return (
    <section id="insights" className="border-b border-civic-border bg-river-50 py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <SectionHeader eyebrow="Neighbourhood insights" title="See what the current signal record contains" description="A transparent snapshot derived from the incident feed. Long-term trends will become more meaningful after the cloud history store has accumulated verified records." />
        <div className="mt-8 grid gap-6 lg:grid-cols-12">
          <div className="rounded-2xl border border-civic-border bg-white p-5 lg:col-span-7 sm:p-6">
            <div className="flex items-center gap-2"><BarChart3 className="h-4 w-4 text-river-700" /><h3 className="text-sm font-bold text-river-950">Reports represented by observation type</h3></div>
            {categories.length === 0 ? <p className="mt-6 rounded-xl border border-dashed border-civic-border bg-river-50 p-6 text-center text-sm text-civic-muted">No incident records are available for analysis yet.</p> : <div className="mt-6 space-y-4">{categories.map(([label, count]) => <div key={label}><div className="mb-1.5 flex justify-between gap-3 text-xs font-semibold text-civic-muted"><span>{label}</span><span className="font-mono text-river-800">{count}</span></div><div className="h-2.5 overflow-hidden rounded-full bg-river-100"><div className="h-full rounded-full bg-river-600" style={{ width: `${Math.max(8, (count / maxCount) * 100)}%` }} /></div></div>)}</div>}
          </div>
          <div className="rounded-2xl border border-civic-border bg-river-950 p-5 text-white lg:col-span-5 sm:p-6">
            <div className="flex items-center gap-2"><History className="h-4 w-4 text-teal-300" /><h3 className="text-sm font-bold">History boundary</h3></div>
            <p className="mt-4 text-sm leading-relaxed text-river-100/80">{liveMode ? 'This view is based on incidents currently returned by the configured backend. It does not invent missing historical records.' : 'This is a simulated snapshot. It is not a historical record and should not be presented as real civic data.'}</p>
            <div className="mt-5 flex items-start gap-2 rounded-xl border border-white/10 bg-white/5 p-3 text-xs text-river-200/75"><Info className="mt-0.5 h-4 w-4 shrink-0 text-teal-300" aria-hidden="true" /><span>Use incident detail history for the chronological audit trail of each selected incident.</span></div>
          </div>
        </div>
      </div>
    </section>
  );
};
