import type { AssessmentType } from "./allocation";

export const ASSESSMENT_TYPES: AssessmentType[] = ["Rx Check", "Dispensing", "Med Recon", "MiniCeX"];

export interface SchedulerSettings {
  fullDayLimit: number;
  halfDayLimit: number;
  minicexLimit: number;
  halfDayNoMixing: boolean;
  avoidPastAssessors: boolean;
  minimizeAssessors: boolean;
  enabledAssessmentTypes: AssessmentType[];
}

export const DEFAULT_SETTINGS: SchedulerSettings = {
  fullDayLimit: 4,
  halfDayLimit: 2,
  minicexLimit: 2,
  halfDayNoMixing: true,
  avoidPastAssessors: true,
  minimizeAssessors: true,
  enabledAssessmentTypes: [...ASSESSMENT_TYPES],
};

const STORAGE_KEY = "glf-scheduler-settings";
const MAX_LIMIT = 20;

function readLimit(value: unknown, fallback: number): number {
  return typeof value === "number" && Number.isInteger(value) && value >= 1 && value <= MAX_LIMIT ? value : fallback;
}

function readFlag(value: unknown, fallback: boolean): boolean {
  return typeof value === "boolean" ? value : fallback;
}

/** Merge untrusted stored data over the defaults, ignoring anything invalid. */
function normalizeSettings(data: unknown): SchedulerSettings {
  const source = (typeof data === "object" && data !== null ? data : {}) as Record<string, unknown>;
  const types = Array.isArray(source.enabledAssessmentTypes)
    ? ASSESSMENT_TYPES.filter((type) => (source.enabledAssessmentTypes as unknown[]).includes(type))
    : [];
  return {
    fullDayLimit: readLimit(source.fullDayLimit, DEFAULT_SETTINGS.fullDayLimit),
    halfDayLimit: readLimit(source.halfDayLimit, DEFAULT_SETTINGS.halfDayLimit),
    minicexLimit: readLimit(source.minicexLimit, DEFAULT_SETTINGS.minicexLimit),
    halfDayNoMixing: readFlag(source.halfDayNoMixing, DEFAULT_SETTINGS.halfDayNoMixing),
    avoidPastAssessors: readFlag(source.avoidPastAssessors, DEFAULT_SETTINGS.avoidPastAssessors),
    minimizeAssessors: readFlag(source.minimizeAssessors, DEFAULT_SETTINGS.minimizeAssessors),
    enabledAssessmentTypes: types.length > 0 ? types : [...ASSESSMENT_TYPES],
  };
}

export function loadSettings(): SchedulerSettings {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return stored ? normalizeSettings(JSON.parse(stored)) : { ...DEFAULT_SETTINGS };
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

export function saveSettings(settings: SchedulerSettings): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
  } catch {
    // Storage can be blocked; settings then only last for this session.
  }
}
