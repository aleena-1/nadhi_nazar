import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { IncidentCategory } from '../types/signal';

const localityDto = {
  locality_id: 'WARD-172#GANDHI-NAGAR-3M',
  ward_id: '172',
  ward_name: 'Ward 172 · Adyar Basin',
  neighbourhood: 'Gandhi Nagar 3rd Main',
  coordinates_label: 'Zone South-B · Main Feeder 4',
  map_x: 64,
  map_y: 36,
};

const incidentDto = {
  id: 'NN-20261220-ABC123',
  locality_id: localityDto.locality_id,
  ward_name: localityDto.ward_name,
  neighbourhood: localityDto.neighbourhood,
  coordinates_label: localityDto.coordinates_label,
  map_x: localityDto.map_x,
  map_y: localityDto.map_y,
  category: 'turbidity' as IncidentCategory,
  category_label: 'Silt & Turbidity Spike',
  matched_categories: ['turbidity' as IncidentCategory],
  cluster_mode: 'same_category',
  severity: 'watch',
  verification_status: 'suspected',
  summary: 'Cloudy sediment observed.',
  corroboration_count: 1,
  report_count: 1,
  detection_reasons: ['One community observation'],
  window_start: '2026-12-20T08:00:00Z',
  last_report_at: '2026-12-20T08:10:00Z',
  updated_at: '2026-12-20T08:10:00Z',
};

describe('apiClient', () => {
  beforeEach(() => {
    vi.resetModules();
    vi.stubEnv('VITE_API_BASE_URL', 'http://api.test');
  });

  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  it('loads localities and incidents from the configured API', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ items: [localityDto] }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ items: [incidentDto] }), { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);

    const { fetchIncidents, fetchLocalities } = await import('./apiClient');
    await expect(fetchLocalities()).resolves.toEqual([{
      localityId: localityDto.locality_id,
      wardId: localityDto.ward_id,
      wardName: localityDto.ward_name,
      neighbourhood: localityDto.neighbourhood,
      coordinatesLabel: localityDto.coordinates_label,
      mapX: localityDto.map_x,
      mapY: localityDto.map_y,
    }]);
    await expect(fetchIncidents()).resolves.toMatchObject([{
      id: incidentDto.id,
      localityId: incidentDto.locality_id,
      severity: incidentDto.severity,
      verificationStatus: incidentDto.verification_status,
    }]);
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      'http://api.test/api/v1/localities',
      'http://api.test/api/v1/incidents',
    ]);
  });

  it('submits a report and maps the backend result', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      report: { report_id: 'REP-123' },
      duplicate_suppressed: false,
      incident: incidentDto,
      notification_dispatched: true,
    }), { status: 201 }));
    vi.stubGlobal('fetch', fetchMock);

    const { submitReport } = await import('./apiClient');
    const result = await submitReport({
      localityId: localityDto.locality_id,
      category: 'turbidity',
      summary: 'Cloudy sediment observed.',
      residentToken: 'resident-token-123',
    });

    expect(result).toMatchObject({
      reportId: 'REP-123',
      duplicateSuppressed: false,
      notificationDispatched: true,
      incident: { id: incidentDto.id },
    });
    expect(JSON.parse(fetchMock.mock.calls[0][1].body as string)).toEqual({
      locality_id: localityDto.locality_id,
      category: 'turbidity',
      summary: 'Cloudy sediment observed.',
      resident_token: 'resident-token-123',
    });
  });

  it('surfaces API error messages', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(
      JSON.stringify({ message: 'Backend unavailable.' }),
      { status: 503 }
    )));

    const { fetchIncidents, ApiClientError } = await import('./apiClient');
    await expect(fetchIncidents()).rejects.toEqual(
      new ApiClientError('Backend unavailable.', 503)
    );
  });

  it('uploads optional evidence before submitting its S3 key with the report', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        upload_url: 'http://api.test/api/v1/evidence/upload?key=evidence%2Ftest.jpg',
        s3_key: 'evidence/test.jpg',
        expires_in_seconds: 300,
        max_bytes: 5_242_880,
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ status: 'uploaded' }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        report: { report_id: 'REP-PHOTO' },
        duplicate_suppressed: false,
        incident: incidentDto,
        notification_dispatched: false,
      }), { status: 201 }));
    vi.stubGlobal('fetch', fetchMock);

    const { submitReport } = await import('./apiClient');
    const file = new File(['photo-bytes'], 'sample.jpg', { type: 'image/jpeg' });
    const result = await submitReport({
      localityId: localityDto.locality_id,
      category: 'turbidity',
      summary: 'Cloudy sediment observed.',
      residentToken: 'resident-token-123',
      photoFile: file,
    });

    expect(result.reportId).toBe('REP-PHOTO');
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(fetchMock.mock.calls[1][1]).toMatchObject({ method: 'PUT', body: file });
    expect(JSON.parse(fetchMock.mock.calls[2][1].body as string)).toMatchObject({
      photo_s3_key: 'evidence/test.jpg',
    });
  });

  it('rejects unsupported evidence before calling the API', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    const { presignEvidence, ApiClientError } = await import('./apiClient');

    await expect(presignEvidence(
      localityDto.locality_id,
      new File(['not an image'], 'note.txt', { type: 'text/plain' })
    )).rejects.toEqual(new ApiClientError('Choose a JPEG, PNG, or WebP image.', 400));
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('rejects evidence larger than the backend limit before upload', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    const { presignEvidence, ApiClientError } = await import('./apiClient');

    await expect(presignEvidence(
      localityDto.locality_id,
      new File([new Uint8Array(5_242_881)], 'large.png', { type: 'image/png' })
    )).rejects.toEqual(new ApiClientError('Photo evidence must be no larger than 5 MB.', 400));
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
