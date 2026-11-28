import { useId, useState, type CSSProperties } from "react";
import { tokens as t } from "../theme/tokens";
import type { SelectFieldProps } from "./SelectField";

export const webControl: CSSProperties = {
  boxSizing: "border-box", width: "100%", minWidth: 0, minHeight: t.layout.tap, fontFamily: t.webFont,
  fontSize: t.text.body, padding: "0 12px", border: "1px solid " + t.color.line,
  borderRadius: t.radius.control, backgroundColor: t.color.paper, color: t.color.ink,
};
export const webFocus = { outline: "2px solid " + t.color.focus, outlineOffset: 1 };
export const webLabel = {
  fontFamily: t.webFont, fontSize: t.text.body, lineHeight: "23px", fontWeight: 600, color: t.color.ink,
};

export function SelectField<T extends string>({ label, value, options, onChange, disabled }: SelectFieldProps<T>) {
  const id = useId();
  const [focused, setFocused] = useState(false);
  return <div style={{ display: "grid", gap: t.space.tiny, minWidth: 0 }}>
    <label htmlFor={id} style={webLabel}>{label}</label>
    <select id={id} value={value} disabled={disabled} onChange={(event) => onChange(event.target.value as T)}
      onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}
      style={{ ...webControl, ...(focused ? webFocus : {}) }}>
      {options.map((option) => <option key={option.id} value={option.id}>{option.label}</option>)}
    </select>
  </div>;
}
