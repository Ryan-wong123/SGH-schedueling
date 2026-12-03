import type { AssessmentType } from "../types/allocation";
import { ASSESSMENT_TYPES, DEFAULT_SETTINGS, type SchedulerSettings } from "../types/settings";

interface Props {
  settings: SchedulerSettings;
  disabled: boolean;
  onChange: (settings: SchedulerSettings) => void;
}

type LimitKey = "fullDayLimit" | "halfDayLimit" | "minicexLimit";
type FlagKey = "halfDayNoMixing" | "avoidPastAssessors" | "minimizeAssessors";

const LIMITS: { key: LimitKey; label: string; hint: string }[] = [
  {
    key: "fullDayLimit",
    label: "Max assessments per full-day assessor",
    hint: "Most assessments of any type one full-day (GLF) assessor can take in a day.",
  },
  {
    key: "halfDayLimit",
    label: "Max assessments per half-day assessor",
    hint: "Most assessments one half-day (/GLF or GLF/) assessor can take in a day.",
  },
  {
    key: "minicexLimit",
    label: "Max MiniCeX per assessor per day",
    hint: "Most MiniCeX assessments one assessor can take in a day. Also counts toward their daily total.",
  },
];

const TYPE_HINTS: Record<AssessmentType, string> = {
  "Rx Check": "Prescription check, done on a Ward or in OPS.",
  Dispensing: "Done in OPS only.",
  "Med Recon": "Done on a Ward only.",
  MiniCeX: "Done on a Ward only.",
};

const FLAGS: { key: FlagKey; label: string; offLabel: string; hint: string; offHint: string }[] = [
  {
    key: "halfDayNoMixing",
    label: "Half-day assessors don't mix groups",
    offLabel: "Half-day assessors may mix groups",
    hint: "A half-day assessor gets either MiniCeX/Med Recon or Rx Check/Dispensing in a day, never both. Full-day assessors may mix.",
    offHint: "Half-day assessors may now get both groups in the same day, up to the half-day limit.",
  },
  {
    key: "avoidPastAssessors",
    label: "Avoid assessors already used for the assessee",
    offLabel: "Allow assessors already used for the assessee",
    hint: "Prefer someone other than the assessors already recorded for that assessee in the GLF sheet.",
    offHint: "Past assessors are ignored, so the same person may be picked again for an assessee.",
  },
  {
    key: "minimizeAssessors",
    label: "Use the fewest assessors per day",
    offLabel: "Don't limit the number of assessors per day",
    hint: "Give each day's assessments to as few assessors as possible instead of spreading them out.",
    offHint: "The number of assessors used per day is not reduced; work may be spread across more people.",
  },
];

export function SettingsPanel({ settings, disabled, onChange }: Props) {
  function setLimit(key: LimitKey, raw: string) {
    const value = Number.parseInt(raw, 10);
    if (Number.isInteger(value) && value >= 1 && value <= 20) {
      onChange({ ...settings, [key]: value });
    }
  }

  function toggleType(type: AssessmentType, checked: boolean) {
    const next = checked
      ? ASSESSMENT_TYPES.filter((item) => item === type || settings.enabledAssessmentTypes.includes(item))
      : settings.enabledAssessmentTypes.filter((item) => item !== type);
    onChange({ ...settings, enabledAssessmentTypes: next });
  }

  const noTypes = settings.enabledAssessmentTypes.length === 0;

  return (
    <details className="settings-panel">
      <summary>Scheduler rules</summary>
      <div className="settings-grid">
        <fieldset disabled={disabled}>
          <legend>Daily limits</legend>
          {LIMITS.map(({ key, label, hint }) => (
            <label key={key} className="settings-row">
              <span>
                {label}
                <small className="setting-hint">{hint}</small>
              </span>
              <input
                type="number"
                min={1}
                max={20}
                value={settings[key]}
                onChange={(event) => setLimit(key, event.target.value)}
              />
            </label>
          ))}
        </fieldset>
        <fieldset disabled={disabled}>
          <legend>Behaviour</legend>
          {FLAGS.map(({ key, label, offLabel, hint, offHint }) => (
            <label key={key} className="settings-check">
              <input
                type="checkbox"
                checked={settings[key]}
                onChange={(event) => onChange({ ...settings, [key]: event.target.checked })}
              />
              <span>
                {settings[key] ? label : offLabel}
                <small className="setting-hint">{settings[key] ? hint : offHint}</small>
              </span>
            </label>
          ))}
        </fieldset>
        <fieldset disabled={disabled}>
          <legend>Assessments to allocate</legend>
          {ASSESSMENT_TYPES.map((type) => (
            <label key={type} className="settings-check">
              <input
                type="checkbox"
                checked={settings.enabledAssessmentTypes.includes(type)}
                onChange={(event) => toggleType(type, event.target.checked)}
              />
              <span>
                {type}
                <small className="setting-hint">
                  {settings.enabledAssessmentTypes.includes(type)
                    ? TYPE_HINTS[type]
                    : "Not allocated; these cells stay blank."}
                </small>
              </span>
            </label>
          ))}
          {noTypes && <div className="form-error">Select at least one assessment.</div>}
        </fieldset>
      </div>
      <button type="button" className="secondary-button" onClick={() => onChange({ ...DEFAULT_SETTINGS })}>
        Reset to defaults
      </button>
    </details>
  );
}
