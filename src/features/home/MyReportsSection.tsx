import React from 'react';
import { ClipboardList, Clock3, MapPin } from 'lucide-react';
import { SectionHeader } from '../../components/ui/SectionHeader';
import { SeverityBadge, VerificationBadge } from '../../components/ui/SeverityBadge';
import type { ResidentReportRecord } from '../../types/signal';

interface MyReportsSectionProps {
  reports: ResidentReportRecord[];
  liveMode: boolean;
}

function formatSubmittedAt(isoString: string): string {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return 'Recently submitted';
  return date.toLocaleString([], { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
}

export const MyReportsSection: React.FC<MyReportsSectionProps> = ({ reports, liveMode }) => (
  <section id="my-reports" className="border-b border-civic-border bg-river-50 py-16 sm:py-20">
    <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
      <SectionHeader
        eyebrow="Resident report centre"
        title="Keep track of what you reported"
        description={liveMode ? 'Reports are saved in this browser only and are not synced as resident history by the backend. Anyone using this browser profile may be able to view them.' : 'Demo reports are saved in this browser only and are clearly labelled as simulated.'}
      />

      <div className="mt-8 rounded-2xl border border-civic-border bg-white p-4 shadow-sm sm:p-6">
        {reports.length === 0 ? (
          <div className="flex min-h-32 flex-col items-center justify-center rounded-xl border border-dashed border-civic-border bg-river-50 p-6 text-center">
            <ClipboardList className="h-6 w-6 text-river-700" aria-hidden="true" />
            <p className="mt-2 text-sm font-semibold text-river-900">No reports saved in this browser</p>
            <p className="mt-1 text-xs text-civic-muted">Submit a household observation to see its report and incident ID here.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {reports.map((report) => (
              <article key={report.reportId} className="rounded-xl border border-civic-border bg-river-50/60 p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-river-700">{report.reportId}</span>
                      {report.isSimulated && <span className="rounded-full bg-teal-100 px-2 py-0.5 font-mono text-[10px] font-semibold uppercase text-teal-800">Simulated</span>}
                      {report.duplicateSuppressed && <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-700">Duplicate suppressed</span>}
                    </div>
                    <h3 className="mt-2 text-sm font-bold text-river-950">{report.categoryLabel}</h3>
                  </div>
                  {report.incidentSeverity && <SeverityBadge severity={report.incidentSeverity} />}
                </div>
                <p className="mt-2 text-sm leading-relaxed text-civic-muted">{report.summary}</p>
                <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-civic-border/70 pt-3 text-xs text-civic-muted">
                  <span className="inline-flex items-center gap-1.5"><MapPin className="h-3.5 w-3.5 text-river-700" />Approx. {report.localityLabel}</span>
                  <span className="inline-flex items-center gap-1.5"><Clock3 className="h-3.5 w-3.5 text-river-700" />{formatSubmittedAt(report.submittedAt)}</span>
                  {report.verificationStatus && <VerificationBadge status={report.verificationStatus} />}
                  {report.incidentId && <span className="font-mono text-[11px] text-river-800">Incident {report.incidentId}</span>}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </div>
  </section>
);
