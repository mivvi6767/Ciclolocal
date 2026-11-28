import { useEffect, useId, useRef, useState } from "react";
import { suggestionName } from "../domain/discovery";
import { tokens as t } from "../theme/tokens";
import type { LocationInputProps } from "./LocationInput";
import { webControl, webFocus, webLabel } from "./SelectField.web";

export function LocationInput({
  label, hint, listLabel, value, places, approximate, disabled, busy, onChange, onChoose,
}: LocationInputProps) {
  const id = useId();
  const listId = id + "-list";
  const input = useRef<HTMLInputElement>(null);
  const [open, setOpen] = useState(false);
  const [focused, setFocused] = useState(false);
  const [active, setActive] = useState(-1);
  const expanded = open && !disabled && !!places?.length;
  const optionId = (index: number) => listId + "-" + index;

  useEffect(() => {
    setActive(-1);
    if (approximate) input.current?.focus();
  }, [places, approximate]);

  function choose(index: number) {
    const place = places?.[index];
    if (place) onChoose(place);
    setOpen(false);
    setActive(-1);
  }

  return <div style={{ display: "grid", gap: t.space.tiny, minWidth: 0 }}>
    <label htmlFor={id} style={webLabel}>{label}</label>
    <input id={id} ref={input} type="text" role="combobox" aria-autocomplete="list" aria-expanded={expanded}
      aria-controls={expanded ? listId : undefined} aria-busy={busy}
      aria-activedescendant={expanded && active >= 0 && active < places!.length ? optionId(active) : undefined}
      value={value} placeholder={hint} disabled={disabled} maxLength={100} autoComplete="off"
      onFocus={() => { setFocused(true); setOpen(true); }}
      onBlur={() => { setFocused(false); setOpen(false); setActive(-1); }}
      onChange={(event) => { setOpen(true); setActive(-1); onChange(event.target.value); }}
      onKeyDown={(event) => {
        if (event.nativeEvent.isComposing) return;
        if (event.key === "Escape") {
          setOpen(false);
          setActive(-1);
          return;
        }
        if (!places?.length) return;
        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
          event.preventDefault();
          setOpen(true);
          setActive(event.key === "ArrowDown"
            ? (active + 1) % places.length
            : active <= 0 ? places.length - 1 : active - 1);
        }
        if (event.key === "Enter" && expanded && active >= 0) {
          event.preventDefault();
          choose(active);
        }
      }}
      style={{ ...webControl, ...(focused ? webFocus : {}) }} />
    {expanded && <ul id={listId} role="listbox" aria-label={listLabel}
      style={{ listStyle: "none", padding: t.space.tiny, margin: 0, border: "1px solid " + t.color.line,
        borderRadius: t.radius.control, background: t.color.paper }}>
      {places!.map((place, index) => <li key={place.id} id={optionId(index)} role="option" aria-selected={active === index}
        onPointerDown={(event) => event.preventDefault()} onClick={() => choose(index)}
        onMouseEnter={() => setActive(index)}
        style={{ display: "flex", alignItems: "center", minHeight: t.layout.tap, cursor: "pointer", color: t.color.ink,
          fontFamily: t.webFont, fontSize: t.text.body,
          background: active === index ? t.color.pale : t.color.paper,
          paddingInline: t.space.sm, borderRadius: t.radius.control }}>
        {suggestionName(place)}
      </li>)}
    </ul>}
  </div>;
}
