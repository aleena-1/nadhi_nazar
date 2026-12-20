import React, { useMemo, useState } from 'react';
import { CheckCircle2, FileText, Send, ShieldAlert } from 'lucide-react';
import { SectionHeader } from '../../components/ui/SectionHeader';
import type { WaterSignal } from '../../types/signal';

interface AuthorityConnectSectionProps {
  featuredSignal?: WaterSignal;
}

type ComplaintStatus = 'draft' | 'submitted' | 'acknowledged' | 'under_investigation' | 'resolved';

const STATUS_STEPS: Array<{ value: ComplaintStatus; label: string }> = [
  { value: 'draft', label: 'Draft' },
  { value: 'submitted', label: 'Submitted' },
  { value: 'acknowledged', label: 'Acknowledged' },
  { value: 'under_investigation', label: 'Under investigation' },
  { value: 'resolved', label: 'Resolved' },
];

export const AuthorityConnectSection: React.FC<AuthorityConnectSectionProps> = ({ featuredSignal }) => {
  const [status, setStatus] = useState<ComplaintStatus>('draft');
  const [notes, setNotes] = useState('');

  const complaintText = useMemo(() => {
    if (!featuredSignal) return 'Select an incident in the radar to prepare a structured investigation request.';
    return `Please investigate ${featuredSignal.id} in ${featuredSignal.neighbourhood}. ${featuredSignal.reportCount} community report${featuredSignal.reportCount === 1 ? '' : 's'} describe ${featuredSignal.categoryLabel.toLowerCase()} between ${featuredSignal.timeWindow}. This is a community observation cluster and requires official investigation; it is not a laboratory result.`;
  }, [featuredSignal]);

  const currentIndex = STATUS_STEPS.findIndex((step) => step.value === status);

  return (
    <section id="authority" className="border-b border-civic-border bg-white py-16 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <SectionHeader
          eyebrow="Authority Connect · simulated demo"
          title="Turn a cluster into an investigation request"
          description="NadhiNazar can structure the evidence for a verified authority. No complaint is sent from this demo, and no municipal contact details are invented."
        />

        <div className="mt-8 grid gap-6 lg:grid-cols-12">
          <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5 lg:col-span-5 sm:p-6">
            <div className="flex items-start gap-3">
              <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" aria-hidden="true" />
              <div>
                <h3 className="text-sm font-bold text-amber-950">Safe handoff boundary</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-amber-900/80">The authority directory and external submission connector are not verified yet. This workflow is intentionally labelled simulated.</p>
              </div>
            </div>
            <div className="mt-5 rounded-xl border border-amber-200/80 bg-white/70 p-4 text-xs text-amber-950">
              <p className="font-semibold">No official claim</p>
              <p className="mt-1">Community observations can request investigation, but do not prove contamination or safety.</p>
            </div>
          </div>

          <div className="rounded-2xl border border-civic-border bg-river-50 p-5 lg:col-span-7 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2"><FileText className="h-4 w-4 text-river-700" /><h3 className="text-sm font-bold text-river-950">Structured complaint draft</h3></div>
              <span className="rounded-full border border-teal-300 bg-teal-50 px-2.5 py-1 font-mono text-[10px] font-semibold uppercase text-teal-800">Simulated only</span>
            </div>
            <p className="mt-4 rounded-xl border border-civic-border bg-white p-4 text-sm leading-relaxed text-civic-muted">{complaintText}</p>
            <textarea value={notes} onChange={(event) => setNotes(event.target.value)} rows={3} maxLength={400} placeholder="Add an investigation note for the demo…" className="mt-3 w-full rounded-xl border border-civic-border bg-white px-3.5 py-2.5 text-sm text-civic-ink focus:border-river-700 focus:outline-none" aria-label="Simulated investigation note" />
            <div className="mt-4 flex flex-wrap items-center gap-2">
              <button type="button" onClick={() => setStatus('submitted')} disabled={!featuredSignal || status !== 'draft'} className="inline-flex items-center gap-2 rounded-lg bg-river-900 px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-river-800 disabled:cursor-not-allowed disabled:opacity-50"><Send className="h-4 w-4" />Create simulated submission</button>
              <button type="button" onClick={() => setStatus(STATUS_STEPS[Math.min(currentIndex + 1, STATUS_STEPS.length - 1)].value)} disabled={status === 'draft' || status === 'resolved'} className="rounded-lg border border-civic-border bg-white px-3.5 py-2 text-sm font-semibold text-river-900 disabled:cursor-not-allowed disabled:opacity-50">Advance simulated status</button>
              <button type="button" onClick={() => { setStatus('draft'); setNotes(''); }} className="rounded-lg px-3 py-2 text-sm font-semibold text-civic-muted hover:bg-white">Reset</button>
            </div>
            <ol className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-5">
              {STATUS_STEPS.map((step, index) => <li key={step.value} className={`rounded-lg border px-2.5 py-2 text-center text-[11px] font-semibold ${index <= currentIndex ? 'border-teal-300 bg-teal-50 text-teal-800' : 'border-civic-border bg-white text-civic-muted'}`}>{index <= currentIndex && <CheckCircle2 className="mx-auto mb-1 h-4 w-4" aria-hidden="true" />}{step.label}</li>)}
            </ol>
          </div>
        </div>
      </div>
    </section>
  );
};
