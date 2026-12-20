import type {
  ClusterMode,
  CreateReportPayload,
  CreateReportResult,
  IncidentCategory,
  IncidentDetail,
  IncidentHistoryItem,
  LocalityOption,
  SignalSeverity,
  VerificationStatus,
  WaterSignal,
} from '../types/signal';

const RAW_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').trim();
export const API_BASE_URL = RAW_BASE_URL.replace(/\/+$/, '');

export function isLiveApiConfigured(): boolean {
  return API_BASE_URL.length > 0;
}

export class ApiClientError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiClientError';
    this.status = status;
  }
}

interface RawLocalityDto {
  locality_id: string;
  ward_id: string;
  ward_name: string;
  neighbourhood: string;
  coordinates_label: string;
  map_x: number;
  map_y: number;
}

interface RawIncidentDto {
  id: string;
  locality_id: string;
  ward_name: string;
  neighbourhood: string;
  coordinates_label: string;
  map_x: number;
  map_y: number;
  category: IncidentCategory;
  category_label: string;
  matched_categories: IncidentCategory[];
  cluster_mode: ClusterMode;
  severity: SignalSeverity;
  verification_status: VerificationStatus;
  summary: string;
  corroboration_count: number;
  report_count: number;
  detection_reasons: string[];
  window_start: string;
  last_report_at: string;
  updated_at: string;
  status_note?: string | null;
}

interface RawHistoryDto {
  event_id: string;
  incident_id: string;
  changed_at: string;
  previous_severity: SignalSeverity | null;
  new_severity: SignalSeverity;
  previous_verification_status: VerificationStatus | null;
  new_verification_status: VerificationStatus;
  corroboration_count: number;
  reasons: string[];
  actor_type: string;
  actor_label: string;
}

function formatRelativeTime(isoString: string): string {
  const targetMs = Date.parse(isoString);
  if (Number.isNaN(targetMs)) return 'Recently';
  const diffSec = Math.max(0, Math.floor((Date.now() - targetMs) / 1000));
  if (diffSec < 45) return 'Just now';
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  return `${Math.floor(diffHr / 24)}d ago`;
}

function formatTimeWindow(startIso: string, endIso: string): string {
  const start = new Date(startIso);
  const end = new Date(endIso);
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
    return 'Active window';
  }
  const fmt = (d: Date) =>
    d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
  return `${fmt(start)} – ${fmt(end)}`;
}

function mapIncidentDto(dto: RawIncidentDto): WaterSignal {
  return {
    id: dto.id,
    localityId: dto.locality_id,
    wardName: dto.ward_name,
    neighbourhood: dto.neighbourhood,
    category: dto.category,
    categoryLabel: dto.category_label,
    severity: dto.severity,
    verificationStatus: dto.verification_status,
    summary: dto.summary,
    corroborationCount: dto.corroboration_count,
    reportCount: dto.report_count,
    matchedCategories: dto.matched_categories ?? [dto.category],
    clusterMode: dto.cluster_mode ?? 'same_category',
    detectionReasons: dto.detection_reasons ?? [],
    updatedAgo: formatRelativeTime(dto.updated_at),
    timeWindow: formatTimeWindow(dto.window_start, dto.last_report_at),
    coordinatesLabel: dto.coordinates_label,
    mapX: dto.map_x,
    mapY: dto.map_y,
    statusNote: dto.status_note ?? null,
  };
}

function mapHistoryDto(dto: RawHistoryDto): IncidentHistoryItem {
  return {
    eventId: dto.event_id,
    incidentId: dto.incident_id,
    changedAt: dto.changed_at,
    previousSeverity: dto.previous_severity,
    newSeverity: dto.new_severity,
    previousVerificationStatus: dto.previous_verification_status,
    newVerificationStatus: dto.new_verification_status,
    corroborationCount: dto.corroboration_count,
    reasons: dto.reasons ?? [],
    actorType: dto.actor_type,
    actorLabel: dto.actor_label,
  };
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  if (!isLiveApiConfigured()) {
    throw new ApiClientError('VITE_API_BASE_URL is not configured.', 0);
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiClientError(
      'Unable to reach the NadhiNazar backend server. Check that the API server is running.',
      0
    );
  }

  const text = await response.text();
  let parsed: Record<string, unknown> = {};
  if (text) {
    try {
      parsed = JSON.parse(text) as Record<string, unknown>;
    } catch {
      parsed = {};
    }
  }

  if (!response.ok) {
    const detail = parsed.detail;
    let message =
      typeof parsed.message === 'string'
        ? parsed.message
        : `Request failed with status ${response.status}.`;
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: string; loc?: unknown[] };
      if (typeof first.msg === 'string') {
        const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : '';
        message = field ? `${String(field)}: ${first.msg}` : first.msg;
      }
    } else if (typeof detail === 'string') {
      message = detail;
    }
    throw new ApiClientError(message, response.status);
  }

  return parsed as T;
}

export async function fetchLocalities(): Promise<LocalityOption[]> {
  const data = await requestJson<{ items: RawLocalityDto[] }>('/api/v1/localities');
  return (data.items ?? []).map((item) => ({
    localityId: item.locality_id,
    wardId: item.ward_id,
    wardName: item.ward_name,
    neighbourhood: item.neighbourhood,
    coordinatesLabel: item.coordinates_label,
    mapX: item.map_x,
    mapY: item.map_y,
  }));
}

export async function fetchIncidents(
  severity: 'all' | SignalSeverity = 'all',
  localityId?: string
): Promise<WaterSignal[]> {
  const params = new URLSearchParams();
  if (severity && severity !== 'all') {
    params.set('severity', severity);
  }
  if (localityId) {
    params.set('locality_id', localityId);
  }
  const qs = params.toString();
  const path = qs ? `/api/v1/incidents?${qs}` : '/api/v1/incidents';
  const data = await requestJson<{ items: RawIncidentDto[] }>(path);
  return (data.items ?? []).map(mapIncidentDto);
}

export async function fetchIncidentDetail(
  incidentId: string
): Promise<IncidentDetail> {
  const data = await requestJson<{
    incident: RawIncidentDto;
    history: RawHistoryDto[];
  }>(`/api/v1/incidents/${encodeURIComponent(incidentId)}`);
  return {
    incident: mapIncidentDto(data.incident),
    history: (data.history ?? []).map(mapHistoryDto),
  };
}

export async function submitReport(
  payload: CreateReportPayload
): Promise<CreateReportResult> {
  let photoS3Key: string | undefined;
  if (payload.photoFile) {
    const presigned = await presignEvidence(payload.localityId, payload.photoFile);
    await uploadEvidence(presigned.uploadUrl, payload.photoFile);
    photoS3Key = presigned.s3Key;
  }
  const data = await requestJson<{
    report: { report_id: string };
    duplicate_suppressed: boolean;
    incident: RawIncidentDto | null;
    notification_dispatched: boolean;
  }>('/api/v1/reports', {
    method: 'POST',
    body: JSON.stringify({
      locality_id: payload.localityId,
      category: payload.category,
      summary: payload.summary,
      resident_token: payload.residentToken,
      photo_s3_key: photoS3Key,
    }),
  });

  return {
    reportId: data.report.report_id,
    duplicateSuppressed: Boolean(data.duplicate_suppressed),
    incident: data.incident ? mapIncidentDto(data.incident) : null,
    notificationDispatched: Boolean(data.notification_dispatched),
  };
}

export async function presignEvidence(
  localityId: string,
  file: File
): Promise<{ uploadUrl: string; s3Key: string }> {
  const allowedTypes = new Set(['image/jpeg', 'image/png', 'image/webp']);
  if (!allowedTypes.has(file.type)) {
    throw new ApiClientError('Choose a JPEG, PNG, or WebP image.', 400);
  }
  if (file.size < 1 || file.size > 5_242_880) {
    throw new ApiClientError('Photo evidence must be no larger than 5 MB.', 400);
  }
  const data = await requestJson<{
    upload_url: string;
    s3_key: string;
  }>('/api/v1/evidence/presign', {
    method: 'POST',
    body: JSON.stringify({
      locality_id: localityId,
      content_type: file.type,
      size_bytes: file.size,
    }),
  });
  return { uploadUrl: data.upload_url, s3Key: data.s3_key };
}

export async function uploadEvidence(uploadUrl: string, file: File): Promise<void> {
  const response = await fetch(uploadUrl, {
    method: 'PUT',
    headers: { 'Content-Type': file.type },
    body: file,
  });
  if (!response.ok) {
    throw new ApiClientError('Photo evidence could not be uploaded.', response.status);
  }
}

export async function seedDemoScenario(): Promise<void> {
  await requestJson('/api/v1/demo/seed', { method: 'POST', body: '{}' });
}
