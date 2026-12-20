import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { LocalityOption, WaterSignal } from './types/signal';

vi.mock('./services/apiClient', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./services/apiClient')>();
  return {
    ...actual,
    isLiveApiConfigured: vi.fn(() => true),
    fetchLocalities: vi.fn(),
    fetchIncidents: vi.fn(),
    submitReport: vi.fn(),
  };
});

vi.mock('./features/home/SignalRadarSection', () => ({
  SignalRadarSection: ({ signals, onOpenTestSignal, loadError }: {
    signals: Array<{ id: string }>;
    onOpenTestSignal: () => void;
    loadError: string;
  }) => (
    <section aria-label="Test radar">
      <button type="button" onClick={onOpenTestSignal}>Submit Household Report</button>
      {signals.map((signal) => <span key={signal.id}>{signal.id}</span>)}
      {loadError && <p role="alert">{loadError}</p>}
    </section>
  ),
}));

import { ApiClientError, fetchIncidents, fetchLocalities, submitReport } from './services/apiClient';
import { App } from './App';

const locality: LocalityOption = {
  localityId: 'WARD-172#GANDHI-NAGAR-3M',
  wardId: '172',
  wardName: 'Ward 172 · Adyar Basin',
  neighbourhood: 'Gandhi Nagar 3rd Main',
  coordinatesLabel: 'Zone South-B · Main Feeder 4',
  mapX: 64,
  mapY: 36,
};

const incident: WaterSignal = {
  id: 'NN-NEW-123',
  localityId: locality.localityId,
  wardName: locality.wardName,
  neighbourhood: locality.neighbourhood,
  category: 'turbidity',
  categoryLabel: 'Silt & Turbidity Spike',
  severity: 'watch',
  verificationStatus: 'suspected',
  summary: 'Cloudy sediment noticed during morning supply.',
  corroborationCount: 1,
  reportCount: 1,
  matchedCategories: ['turbidity'],
  clusterMode: 'same_category',
  detectionReasons: ['One household report'],
  updatedAgo: 'Just now',
  timeWindow: '09:10 – 09:10',
  coordinatesLabel: locality.coordinatesLabel,
  mapX: locality.mapX,
  mapY: locality.mapY,
};

const storageValues = new Map<string, string>();
const localStorageMock = {
  getItem: (key: string) => storageValues.get(key) ?? null,
  setItem: (key: string, value: string) => { storageValues.set(key, value); },
  removeItem: (key: string) => { storageValues.delete(key); },
  clear: () => { storageValues.clear(); },
  key: (index: number) => [...storageValues.keys()][index] ?? null,
  get length() { return storageValues.size; },
} as Storage;

describe('App live report flow', () => {
  beforeEach(() => {
    localStorageMock.clear();
    Object.defineProperty(window, 'localStorage', { configurable: true, value: localStorageMock });
    vi.stubGlobal('localStorage', localStorageMock);
    vi.mocked(fetchLocalities).mockResolvedValue([locality]);
    vi.mocked(fetchIncidents).mockResolvedValue([]);
    vi.mocked(submitReport).mockResolvedValue({
      reportId: 'REP-NEW-123',
      duplicateSuppressed: false,
      incident,
      notificationDispatched: false,
    });
  });

  afterEach(() => {
    vi.clearAllMocks();
    vi.unstubAllGlobals();
    Reflect.deleteProperty(window, 'localStorage');
  });

  it('submits a household report, records it locally, and refreshes the radar', async () => {
    vi.mocked(fetchIncidents).mockResolvedValueOnce([]).mockResolvedValueOnce([incident]);
    render(<App />);

    fireEvent.click(await screen.findByRole('button', { name: /Submit Household Report/i }));
    fireEvent.change(screen.getByLabelText('Observation Summary'), {
      target: { value: incident.summary },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Submit Report' }));

    await waitFor(() => expect(submitReport).toHaveBeenCalledWith(expect.objectContaining({
      localityId: locality.localityId,
      category: 'turbidity',
      summary: incident.summary,
      residentToken: expect.any(String),
    })));
    expect(await screen.findByText('REP-NEW-123')).toBeInTheDocument();
    await waitFor(() => expect(fetchIncidents).toHaveBeenCalledTimes(2));
    expect(await screen.findByText('NN-NEW-123')).toBeInTheDocument();
  });

  it('keeps a successful report when the post-submit incident refresh fails', async () => {
    vi.mocked(fetchIncidents).mockResolvedValueOnce([]).mockRejectedValueOnce(
      new ApiClientError('Refresh unavailable.', 503)
    );
    render(<App />);

    fireEvent.click(await screen.findByRole('button', { name: /Submit Household Report/i }));
    fireEvent.change(screen.getByLabelText('Observation Summary'), {
      target: { value: incident.summary },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Submit Report' }));

    expect(await screen.findByText('REP-NEW-123')).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getAllByRole('alert').some((alert) => alert.textContent?.includes('Refresh unavailable.'))).toBe(true);
    });
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(submitReport).toHaveBeenCalledOnce();
  });
});
