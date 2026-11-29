import { useState, type ReactNode } from "react";
import {
  ActivityIndicator, Platform, Pressable, StyleSheet, Text, TextInput, View, type TextInputProps,
} from "react-native";
import { tokens as t } from "../theme/tokens";

export function Button({ children, onPress, disabled = false, secondary = false, selected, expanded }: {
  children: string; onPress: () => void; disabled?: boolean; secondary?: boolean; selected?: boolean; expanded?: boolean;
}) {
  const [focused, setFocused] = useState(false);
  const webState = Platform.OS === "web" ? { "aria-pressed": selected, "aria-expanded": expanded } : {};
  return (
    <Pressable
      {...webState}
      accessibilityRole="button" accessibilityState={{ disabled, selected, expanded }} disabled={disabled}
      onPress={onPress} onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}
      style={({ pressed }) => [
        styles.button, (secondary || selected === false) && styles.secondary, disabled && styles.disabled,
        focused && styles.focused, pressed && styles.pressed,
      ]}
    >
      <Text style={[styles.buttonText, (secondary || selected === false) && styles.ink]}>{children}</Text>
    </Pressable>
  );
}

export function Input({ label, ...props }: TextInputProps & { label: string }) {
  const [focused, setFocused] = useState(false);
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        {...props} accessibilityLabel={label} style={[styles.input, focused && styles.focused]}
        onFocus={() => setFocused(true)} onBlur={() => setFocused(false)} placeholderTextColor={t.color.muted}
      />
    </View>
  );
}

export function ChoiceGroup<T extends string>({ label, value, options, onChange, disabled }: {
  label: string; value: T | null | undefined; options: ReadonlyArray<{ id: T; label: string }>;
  onChange: (item: T) => void; disabled?: boolean;
}) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <View style={styles.row}>
        {options.map((option) => <Button key={option.id} selected={option.id === value}
          disabled={disabled} onPress={() => onChange(option.id)}>{option.label}</Button>)}
      </View>
    </View>
  );
}

export function Card({ children, blush = false }: { children: ReactNode; blush?: boolean }) {
  return <View style={[styles.card, blush && styles.blush]}>{children}</View>;
}

export function Badge({ children }: { children: string }) {
  return <Text style={styles.badge}>{children}</Text>;
}

export function Heading({ children, primary = false, level = 2 }: {
  children: string; primary?: boolean; level?: 2 | 3 | 4;
}) {
  return <Text accessibilityRole="header" aria-level={primary ? 1 : level}
    style={primary ? styles.title : styles.heading}>{children}</Text>;
}

export function Body({ children, muted = false, selectable = false }: {
  children: ReactNode; muted?: boolean; selectable?: boolean;
}) {
  return <Text selectable={selectable} style={[styles.body, muted && styles.muted]}>{children}</Text>;
}

export function Status({ children, kind = "info" }: { children: string; kind?: "error" | "busy" | "info" }) {
  return <View style={[styles.status, kind === "error" && styles.error]}>
    {kind === "busy" && <ActivityIndicator color={t.color.accent} />}
    <Text accessibilityRole={kind === "error" ? "alert" : undefined}
      accessibilityLiveRegion="polite" aria-live="polite"
      style={[styles.statusText, kind === "error" && styles.errorText]}>{children}</Text>
  </View>;
}

export const styles = StyleSheet.create({
  button: {
    minHeight: t.layout.tap, justifyContent: "center", alignItems: "center", backgroundColor: t.color.accent,
    paddingHorizontal: t.space.md, paddingVertical: t.space.sm, borderWidth: 2, borderColor: t.color.accent,
    borderRadius: t.radius.control,
  },
  buttonText: { color: t.color.onAccent, fontSize: t.text.small, lineHeight: 20, fontWeight: "700" },
  secondary: { backgroundColor: t.color.paper, borderColor: t.color.line },
  ink: { color: t.color.ink },
  disabled: { opacity: 0.68 },
  focused: { borderColor: t.color.focus },
  pressed: { opacity: 0.88 },
  input: {
    borderColor: t.color.line, borderWidth: 2, borderRadius: t.radius.control, minHeight: t.layout.tap,
    paddingHorizontal: t.space.sm, paddingVertical: t.space.xs, fontSize: t.text.body, color: t.color.ink,
    backgroundColor: t.color.paper,
  },
  label: { color: t.color.ink, fontSize: t.text.body, fontWeight: "600", lineHeight: 23 },
  field: { gap: t.space.tiny, flexGrow: 1 },
  row: { flexDirection: "row", flexWrap: "wrap", alignItems: "flex-start", gap: t.space.xs },
  card: {
    padding: t.space.md, gap: t.space.md, backgroundColor: t.color.paper,
    borderWidth: 1, borderColor: t.color.softLine, borderRadius: t.radius.panel,
  },
  blush: { backgroundColor: t.color.pale },
  badge: {
    alignSelf: "flex-start", color: t.color.accent, backgroundColor: t.color.pale,
    paddingVertical: t.space.tiny, paddingHorizontal: t.space.xs, borderRadius: t.radius.control,
    fontSize: t.text.small, lineHeight: 20, fontWeight: "700",
  },
  title: { color: t.color.ink, fontSize: t.text.title, lineHeight: 42, fontWeight: "800", letterSpacing: -1.2 },
  heading: { color: t.color.ink, fontSize: t.text.heading, fontWeight: "700", lineHeight: 28 },
  body: { color: t.color.ink, fontSize: t.text.body, lineHeight: 24 },
  muted: { color: t.color.muted },
  status: {
    padding: t.space.sm, backgroundColor: t.color.pale, borderRadius: t.radius.control,
    flexDirection: "row", alignItems: "center", gap: t.space.xs,
  },
  statusText: { color: t.color.ink, fontSize: t.text.body, lineHeight: 23, flex: 1 },
  error: { backgroundColor: t.color.errorSurface },
  errorText: { color: t.color.error },
});
