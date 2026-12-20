import type {
  ArchitectureLayer,
  CivicStat,
  LocalityOption,
  WaterSignal,
} from '../types/signal';

export const HERO_CIVIC_STATS: CivicStat[] = [
  {
    label: 'Target early warning',
    value: '42 min',
    detail: 'Illustrative benchmark ahead of formal utility bulletins',
  },
  {
    label: 'Corroboration rule',
    value: '3+ homes',
    detail: 'Distinct residents within a locality window escalate Watch to Advisory',
  },
  {
    label: 'Open civic standard',
    value: '100% FOSS',
    detail: 'Zero ad trackers, privacy-safe hashed resident tokens',
  },
];

export const DEMO_LOCALITIES: LocalityOption[] = [
  {
    localityId: 'WARD-172#GANDHI-NAGAR-3M',
    wardId: '172',
    wardName: 'Ward 172 · Adyar Basin',
    neighbourhood: 'Gandhi Nagar 3rd Main',
    coordinatesLabel: 'Zone South-B · Main Feeder 4',
    mapX: 64,
    mapY: 36,
  },
  {
    localityId: 'WARD-88#HAL-2ND-12C',
    wardId: '88',
    wardName: 'Ward 88 · Indiranagar East',
    neighbourhood: 'HAL 2nd Stage, 12th Cross',
    coordinatesLabel: 'Zone East-A · Sub-Line 11',
    mapX: 33,
    mapY: 52,
  },
  {
    localityId: 'WARD-41#PAUD-ROAD-L6',
    wardId: '41',
    wardName: 'Ward 41 · Kothrud North',
    neighbourhood: 'Paud Road Lane 6',
    coordinatesLabel: 'Zone West-C · Tanker Loop 2',
    mapX: 48,
    mapY: 71,
  },
  {
    localityId: 'WARD-19#SALT-LAKE-CF',
    wardId: '19',
    wardName: 'Ward 19 · Salt Lake Sector II',
    neighbourhood: 'Block CF & Park Perimeter',
    coordinatesLabel: 'Zone North-D · Ring Main 1',
    mapX: 77,
    mapY: 64,
  },
  {
    localityId: 'WARD-64#MALLESWARAM-8C',
    wardId: '64',
    wardName: 'Ward 64 · Malleswaram West',
    neighbourhood: '8th Cross, Sampige Road',
    coordinatesLabel: 'Zone Central-A · Feeder 2',
    mapX: 41,
    mapY: 31,
  },
];

/**
 * Fallback sample records used ONLY when VITE_API_BASE_URL is not configured.
 */
export const MOCK_SIGNALS: WaterSignal[] = [
  {
    id: 'NN-2041',
    localityId: 'WARD-172#GANDHI-NAGAR-3M',
    wardName: 'Ward 172 · Adyar Basin',
    neighbourhood: 'Gandhi Nagar 3rd Main',
    category: 'turbidity',
    categoryLabel: 'Silt & Turbidity Spike',
    severity: 'alert',
    verificationStatus: 'suspected',
    summary:
      'Sample scenario: Seven households reported sudden brownish discharge during the 06:00 supply cycle. Residents advised to pause sump intake.',
    corroborationCount: 7,
    reportCount: 7,
    matchedCategories: ['turbidity'],
    clusterMode: 'same_category',
    detectionReasons: [
      '7 distinct residents in Ward 172 · Adyar Basin reported Silt & Turbidity Spike within 60 minutes (same-category cluster).',
      'Escalated to Alert because distinct corroborations (7) reached the Alert threshold (5).',
      "Verification status remains 'suspected' until verified by a ward steward or utility check.",
    ],
    updatedAgo: '4m ago',
    timeWindow: '06:10 – 06:45 IST',
    coordinatesLabel: 'Zone South-B · Main Feeder 4',
    mapX: 64,
    mapY: 36,
  },
  {
    id: 'NN-2039',
    localityId: 'WARD-88#HAL-2ND-12C',
    wardName: 'Ward 88 · Indiranagar East',
    neighbourhood: 'HAL 2nd Stage, 12th Cross',
    category: 'pressure-drop',
    categoryLabel: 'Distribution Pressure Drop',
    severity: 'advisory',
    verificationStatus: 'suspected',
    summary:
      'Sample scenario: Sharp drop to trickle pressure across adjoining blocks alongside a street-corner seepage report.',
    corroborationCount: 4,
    reportCount: 4,
    matchedCategories: ['pressure-drop', 'pipeline-leak'],
    clusterMode: 'related_category_pattern',
    detectionReasons: [
      '4 distinct residents in Ward 88 · Indiranagar East reported related signals (Distribution Pressure Drop, Surface Main Leak) within 60 minutes.',
      'Escalated to Advisory because distinct corroborations (4) reached the Advisory threshold (3).',
      "Verification status remains 'suspected' until verified by a ward steward or utility check.",
    ],
    updatedAgo: '18m ago',
    timeWindow: '05:50 – ongoing',
    coordinatesLabel: 'Zone East-A · Sub-Line 11',
    mapX: 33,
    mapY: 52,
  },
  {
    id: 'NN-2035',
    localityId: 'WARD-41#PAUD-ROAD-L6',
    wardName: 'Ward 41 · Kothrud North',
    neighbourhood: 'Paud Road Lane 6',
    category: 'contamination-odor',
    categoryLabel: 'Chemical / Chlorine Anomaly',
    severity: 'watch',
    verificationStatus: 'suspected',
    summary:
      'Sample scenario: Two early reports of strong metallic odor at tap opening. Monitoring adjacent streets for additional corroboration.',
    corroborationCount: 2,
    reportCount: 2,
    matchedCategories: ['contamination-odor'],
    clusterMode: 'same_category',
    detectionReasons: [
      '2 distinct residents in Ward 41 · Kothrud North reported Chemical / Chlorine Anomaly within 60 minutes (same-category cluster).',
      'Held at Watch until at least 3 distinct residents corroborate within 60 minutes.',
      "Verification status remains 'suspected' until verified by a ward steward or utility check.",
    ],
    updatedAgo: '31m ago',
    timeWindow: '05:35 – ongoing',
    coordinatesLabel: 'Zone West-C · Tanker Loop 2',
    mapX: 48,
    mapY: 71,
  },
  {
    id: 'NN-2028',
    localityId: 'WARD-19#SALT-LAKE-CF',
    wardName: 'Ward 19 · Salt Lake Sector II',
    neighbourhood: 'Block CF & Park Perimeter',
    category: 'pipeline-leak',
    categoryLabel: 'Surface Main Leak',
    severity: 'resolved',
    verificationStatus: 'verified',
    summary:
      'Sample scenario: Junction weeping flagged by morning walkers; bypass valve isolated and normal pressure restored.',
    corroborationCount: 5,
    reportCount: 5,
    matchedCategories: ['pipeline-leak'],
    clusterMode: 'same_category',
    detectionReasons: [
      'Bypass valve isolated and normal pressure verified by Ward 19 Steward.',
    ],
    updatedAgo: '2h ago',
    timeWindow: '04:15 – 05:40 IST',
    coordinatesLabel: 'Zone North-D · Ring Main 1',
    mapX: 77,
    mapY: 64,
    statusNote: 'Bypass valve isolated and normal pressure restored.',
  },
];

export const DETECTION_PIPELINE: ArchitectureLayer[] = [
  {
    step: '01',
    title: 'Capture street-level observations',
    description:
      'Residents log clear, structured water signals in under 20 seconds—turbidity, odor, pressure loss, or surface leaks—tagged to a street block with duplicate suppression.',
    signalExample: 'Signal logged: cloudy tap water · Block B',
  },
  {
    step: '02',
    title: 'Corroborate across nearby pipes',
    description:
      'Isolated noise stays at Watch. When multiple distinct residents in the same locality report matching or related symptoms, NadhiNazar escalates operational status with explicit reasons.',
    signalExample: '3 distinct residents · suspected Advisory',
  },
  {
    step: '03',
    title: 'Alert neighbours before tanks fill',
    description:
      'Early advisories reach ward stewards and households early enough to shut sump inlets, while keeping verification status clearly marked suspected until checked.',
    signalExample: 'Advisory dispatched · suspected until verified',
  },
];
