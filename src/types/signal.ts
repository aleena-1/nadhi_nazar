export type SignalSeverity = 'watch' | 'advisory' | 'alert' | 'resolved';

export type VerificationStatus = 'suspected' | 'verified' | 'dismissed';

export type ClusterMode = 'same_category' | 'related_category_pattern';

export type IncidentCategory =
  | 'turbidity'
  | 'pressure-drop'
  | 'contamination-odor'
  | 'supply-outage'
  | 'pipeline-leak';

export interface LocalityOption {
  localityId: string;
  wardId: string;
  wardName: string;
  neighbourhood: string;
  coordinatesLabel: string;
  mapX: number;
  mapY: number;
}

export interface WaterSignal {
  id: string;
  localityId?: string;
  wardName: string;
  neighbourhood: string;
  category: IncidentCategory;
  categoryLabel: string;
  severity: SignalSeverity;
  verificationStatus: VerificationStatus;
  summary: string;
  corroborationCount: number;
  reportCount: number;
  matchedCategories: IncidentCategory[];
  clusterMode: ClusterMode;
  detectionReasons: string[];
  updatedAgo: string;
  timeWindow: string;
  coordinatesLabel: string;
  /** Normalized SVG map coordinates (0-100) for the civic schematic map */
  mapX: number;
  mapY: number;
  statusNote?: string | null;
  /** True when added locally in offline demo fallback mode */
  isSimulated?: boolean;
}

export interface IncidentHistoryItem {
  eventId: string;
  incidentId: string;
  changedAt: string;
  previousSeverity: SignalSeverity | null;
  newSeverity: SignalSeverity;
  previousVerificationStatus: VerificationStatus | null;
  newVerificationStatus: VerificationStatus;
  corroborationCount: number;
  reasons: string[];
  actorType: string;
  actorLabel: string;
}

export interface IncidentDetail {
  incident: WaterSignal;
  history: IncidentHistoryItem[];
}

export interface CreateReportPayload {
  localityId: string;
  category: IncidentCategory;
  summary: string;
  residentToken: string;
  photoFile?: File;
}

export interface CreateReportResult {
  reportId: string;
  duplicateSuppressed: boolean;
  incident: WaterSignal | null;
  notificationDispatched: boolean;
}

export interface ResidentReportRecord {
  reportId: string;
  submittedAt: string;
  localityLabel: string;
  categoryLabel: string;
  summary: string;
  incidentId: string | null;
  incidentSeverity: SignalSeverity | null;
  verificationStatus: VerificationStatus | null;
  duplicateSuppressed: boolean;
  isSimulated?: boolean;
}

export interface CivicStat {
  label: string;
  value: string;
  detail: string;
}

export interface ArchitectureLayer {
  step: string;
  title: string;
  description: string;
  signalExample: string;
}
