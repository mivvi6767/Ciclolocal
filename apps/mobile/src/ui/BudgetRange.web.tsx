import { useId } from "react";
import { tokens as t } from "../theme/tokens";
import { webLabel } from "./SelectField.web";
import type { BudgetRangeProps } from "./BudgetRange";

export function BudgetRange({ label, value, max, step, disabled, valueText, onChange }: BudgetRangeProps) {
  const id = useId();
  return <div style={{ display: "grid", gap: t.space.tiny }}>
    <label htmlFor={id} style={webLabel}>{label}</label>
    <input id={id} type="range" value={value} min={0} max={max} step={step} disabled={disabled}
      aria-valuetext={valueText} onChange={(event) => onChange(Number(event.target.value))}
      style={{ accentColor: t.color.accent, width: "100%", minHeight: t.layout.tap, margin: 0 }} />
  </div>;
}
