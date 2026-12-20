import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Search, X } from 'lucide-react';
import type { CreateReportPayload, IncidentCategory, LocalityOption, WaterSignal } from '../../types/signal';

interface TestSignalModalProps {
  isOpen: boolean;
  nextSignalNumber: number;
  onClose: () => void;
  onSubmitSignal: (signal: WaterSignal) => void;
  liveMode: boolean;
  localities: LocalityOption[];
  isSubmitting: boolean;
  submitError: string;
  onSubmitReport: (payload: CreateReportPayload) => Promise<void>;
}

const CATEGORY_OPTIONS: Array<{ value: IncidentCategory; label: string }> = [
  { value: 'turbidity', label: 'Silt & Turbidity Spike' },
  { value: 'pressure-drop', label: 'Distribution Pressure Drop' },
  { value: 'contamination-odor', label: 'Chemical / Chlorine Anomaly' },
  { value: 'supply-outage', label: 'Unscheduled Supply Outage' },
  { value: 'pipeline-leak', label: 'Surface Main Leak' },
];

export const TestSignalModal: React.FC<TestSignalModalProps> = ({
  isOpen,
  nextSignalNumber,
  onClose,
  onSubmitSignal,
  liveMode,
  localities,
  isSubmitting,
  submitError,
  onSubmitReport,
}) => {
  const [wardName, setWardName] = useState('Ward 64 · Malleswaram West');
  const [neighbourhood, setNeighbourhood] = useState('8th Cross, Sampige Road');
  const [category, setCategory] = useState<IncidentCategory>('turbidity');
  const [summary, setSummary] = useState(
    'Cloudy sediment noticed in morning supply line; neighbours advised to check inlet filters.'
  );
  const [errorMessage, setErrorMessage] = useState('');
  const [localityId, setLocalityId] = useState('');
  const [localityQuery, setLocalityQuery] = useState('');
  const [photoFile, setPhotoFile] = useState<File | undefined>();
  const wardInputRef = useRef<HTMLInputElement>(null);

  const visibleLocalities = useMemo(() => {
    const query = localityQuery.trim().toLowerCase();
    if (!query) return localities;
    const matches = localities.filter((locality) =>
      `${locality.wardName} ${locality.neighbourhood} ${locality.coordinatesLabel}`
        .toLowerCase()
        .includes(query)
    );
    const selected = localities.find((locality) => locality.localityId === localityId);
    return selected && !matches.some((locality) => locality.localityId === selected.localityId)
      ? [selected, ...matches]
      : matches;
  }, [localities, localityId, localityQuery]);

  useEffect(() => {
    if (!isOpen) return;
    setErrorMessage('');
    wardInputRef.current?.focus();

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  useEffect(() => {
    if (!localities.length) {
      setLocalityId('');
    } else if (!localityId || !localities.some((locality) => locality.localityId === localityId)) {
      setLocalityId(localities[0].localityId);
    }
  }, [localities, localityId]);

  if (!isOpen) return null;

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();

    const trimmedSummary = summary.trim();

    if (trimmedSummary.length < 5 || (liveMode && !localityId)) {
      setErrorMessage(liveMode ? 'Choose a locality and enter at least 5 characters describing the observation.' : 'Please enter a ward, street segment, and at least 5 characters describing the observation.');
      return;
    }

    if (liveMode) {
      let residentToken = localStorage.getItem('nadhinazar-resident-token');
      if (!residentToken) {
        residentToken = typeof crypto.randomUUID === 'function' ? crypto.randomUUID() : `resident-${Date.now()}-${Math.random().toString(36).slice(2)}`;
        localStorage.setItem('nadhinazar-resident-token', residentToken);
      }
      try {
        await onSubmitReport({ localityId, category, summary: trimmedSummary, residentToken, photoFile });
        return;
      } catch {
        return;
      }
    }

    const trimmedWard = wardName.trim();
    const trimmedStreet = neighbourhood.trim();

    const categoryOption =
      CATEGORY_OPTIONS.find((item) => item.value === category) ?? CATEGORY_OPTIONS[0];

    const offsetSeed = (nextSignalNumber * 17) % 45;

    const newSignal: WaterSignal = {
      id: `NN-${nextSignalNumber}`,
      wardName: trimmedWard,
      neighbourhood: trimmedStreet,
      category: categoryOption.value,
      categoryLabel: categoryOption.label,
      severity: 'watch',
      summary: trimmedSummary,
      verificationStatus: 'suspected',
      corroborationCount: 1,
      reportCount: 1,
      matchedCategories: [categoryOption.value],
      clusterMode: 'same_category',
      detectionReasons: ['Locally submitted demo observation'],
      updatedAgo: 'Just now',
      timeWindow: 'Session preview',
      coordinatesLabel: 'Simulated Node',
      mapX: 20 + offsetSeed,
      mapY: 24 + ((nextSignalNumber * 13) % 44),
      isSimulated: true,
    };

    onSubmitSignal(newSignal);
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-river-950/60 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="test-signal-title"
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-civic-border bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-civic-border pb-4">
          <div>
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-river-700">
              {liveMode ? 'Live Backend · Local API' : 'Demo Preview · Local Session Only'}
            </span>
            <h2
              id="test-signal-title"
              className="mt-1 text-xl font-bold text-river-950"
            >
              {liveMode ? 'Report a Water Signal' : 'Simulate a Neighbourhood Signal'}
            </h2>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="cursor-pointer rounded-lg p-1.5 text-civic-muted hover:bg-river-100 hover:text-river-900 focus:outline-none focus-visible:ring-2 focus-visible:ring-river-700"
            aria-label="Close modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          {liveMode ? (
            <div>
              <label htmlFor="locality-search" className="block text-xs font-semibold uppercase tracking-wide text-river-900">Locality</label>
              <div className="relative mt-1.5">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-civic-muted" aria-hidden="true" />
                <input
                  id="locality-search"
                  type="search"
                  value={localityQuery}
                  onChange={(event) => setLocalityQuery(event.target.value)}
                  placeholder="Search ward, neighbourhood or zone"
                  disabled={localities.length === 0 || isSubmitting}
                  className="w-full rounded-xl border border-civic-border bg-river-50 py-2.5 pl-9 pr-3.5 text-sm text-civic-ink focus:border-river-700 focus:bg-white focus:outline-none"
                />
              </div>
              <select id="locality-select" required value={localityId} onChange={(e) => { setLocalityId(e.target.value); setLocalityQuery(''); }} disabled={localities.length === 0 || isSubmitting} className="mt-2 w-full rounded-xl border border-civic-border bg-river-50 px-3.5 py-2.5 text-sm text-civic-ink focus:border-river-700 focus:bg-white focus:outline-none">
                {localities.length === 0 ? <option value="">No localities available</option> : visibleLocalities.length === 0 ? <option value="">No matching localities</option> : visibleLocalities.map((locality) => <option key={locality.localityId} value={locality.localityId}>{locality.wardName} · {locality.neighbourhood}</option>)}
              </select>
              <p className="mt-1.5 text-xs text-civic-muted">Only an approximate public zone is shown; household addresses are never displayed.</p>
            </div>
          ) : <>
          <div>
            <label
              htmlFor="ward-input"
              className="block text-xs font-semibold uppercase tracking-wide text-river-900"
            >
              Ward / Zone
            </label>
            <input
              ref={wardInputRef}
              id="ward-input"
              type="text"
              required
              value={wardName}
              onChange={(e) => setWardName(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-civic-border bg-river-50 px-3.5 py-2.5 text-sm text-civic-ink focus:border-river-700 focus:bg-white focus:outline-none"
            />
          </div>
          <div>
            <label
              htmlFor="street-input"
              className="block text-xs font-semibold uppercase tracking-wide text-river-900"
            >
              Street / Block Segment
            </label>
            <input
              id="street-input"
              type="text"
              required
              value={neighbourhood}
              onChange={(e) => setNeighbourhood(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-civic-border bg-river-50 px-3.5 py-2.5 text-sm text-civic-ink focus:border-river-700 focus:bg-white focus:outline-none"
            />
          </div>
          </>}

          <div>
            <label
              htmlFor="category-select"
              className="block text-xs font-semibold uppercase tracking-wide text-river-900"
            >
              Observed Water Signal
            </label>
            <select
              id="category-select"
              value={category}
              onChange={(e) => setCategory(e.target.value as IncidentCategory)}
              className="mt-1.5 w-full rounded-xl border border-civic-border bg-river-50 px-3.5 py-2.5 text-sm text-civic-ink focus:border-river-700 focus:bg-white focus:outline-none"
            >
              {CATEGORY_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="summary-input"
              className="block text-xs font-semibold uppercase tracking-wide text-river-900"
            >
              Observation Summary
            </label>
            <textarea
              id="summary-input"
              rows={3}
              required
              minLength={5}
              maxLength={500}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              aria-describedby="summary-help"
              className="mt-1.5 w-full rounded-xl border border-civic-border bg-river-50 px-3.5 py-2.5 text-sm text-civic-ink focus:border-river-700 focus:bg-white focus:outline-none"
            />
            <div id="summary-help" className="mt-1 flex justify-between gap-3 text-xs text-civic-muted">
              <span>Describe what you observed, not a diagnosis.</span>
              <span>{summary.length}/500</span>
            </div>
          </div>

          {liveMode && (
            <div>
              <label htmlFor="evidence-input" className="block text-xs font-semibold uppercase tracking-wide text-river-900">
                Optional Photo Evidence
              </label>
              <input
                id="evidence-input"
                type="file"
                accept="image/jpeg,image/png,image/webp"
                disabled={isSubmitting}
                onChange={(event) => setPhotoFile(event.target.files?.[0])}
                className="mt-1.5 block w-full rounded-xl border border-civic-border bg-river-50 px-3.5 py-2.5 text-sm text-civic-ink file:mr-3 file:rounded-lg file:border-0 file:bg-river-900 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white"
              />
              <p className="mt-1.5 text-xs text-civic-muted">JPEG, PNG or WebP · maximum 5 MB · storage follows the configured API.</p>
            </div>
          )}

          {(errorMessage || submitError) && (
            <p className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-medium text-rose-800">
              {errorMessage || submitError}
            </p>
          )}

          <p className="rounded-xl bg-river-50 px-3.5 py-2.5 text-xs text-civic-muted">
            {liveMode ? 'Your report is sent to the configured local NadhiNazar API. Reports use an anonymous browser token for duplicate suppression.' : 'No backend is connected. Submitting adds a simulated signal to this browser session.'}
          </p>

          <div className="flex flex-wrap items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="cursor-pointer rounded-xl border border-civic-border px-4 py-2 text-sm font-semibold text-civic-muted hover:bg-river-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting || (liveMode && localities.length === 0)}
              className="cursor-pointer rounded-xl bg-river-900 px-5 py-2 text-sm font-semibold text-white hover:bg-river-800 disabled:cursor-wait disabled:opacity-60"
            >
              {isSubmitting ? 'Submitting…' : liveMode ? 'Submit Report' : 'Publish Preview Signal'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
