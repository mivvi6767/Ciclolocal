import { useState } from "react";
import { ActionSheetIOS, Platform, Pressable, StyleSheet, Text, View } from "react-native";
import { Picker } from "@react-native-picker/picker";
import Feather from "@expo/vector-icons/Feather";
import { tokens as t } from "../theme/tokens";
import { styles as common } from "./primitives";

export type SelectFieldProps<T extends string> = {
  label: string;
  value: T;
  options: ReadonlyArray<{ id: T; label: string }>;
  onChange: (next: T) => void;
  disabled?: boolean;
  cancelLabel: string;
};

export function SelectField<T extends string>({ label, value, options, onChange, disabled, cancelLabel }: SelectFieldProps<T>) {
  const [focused, setFocused] = useState(false);
  const selected = options.find((option) => option.id === value);
  return <View style={common.field}>
    <Text style={common.label}>{label}</Text>
    {Platform.OS === "ios" ? <Pressable
      accessibilityRole="combobox" accessibilityLabel={label} accessibilityValue={{ text: selected?.label }}
      disabled={disabled} onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}
      style={[styles.control, styles.ios, focused && common.focused]}
      onPress={() => ActionSheetIOS.showActionSheetWithOptions({
        title: label, options: [...options.map((option) => option.label), cancelLabel], cancelButtonIndex: options.length,
      }, (index) => { if (options[index]) onChange(options[index].id); })}
    >
      <Text style={common.body}>{selected?.label}</Text>
      <Feather name="chevron-down" size={18} color={t.color.accent} accessible={false} />
    </Pressable> : <View style={styles.control}>
      <Picker accessibilityLabel={label} enabled={!disabled} mode="dropdown"
        selectedValue={value} onValueChange={(next) => onChange(next as T)} style={styles.picker}>
        {options.map((option) => <Picker.Item key={option.id} label={option.label} value={option.id} />)}
      </Picker>
    </View>}
  </View>;
}

const styles = StyleSheet.create({
  control: {
    borderWidth: 1, borderColor: t.color.line, borderRadius: t.radius.control,
    minHeight: t.layout.tap, backgroundColor: t.color.paper, justifyContent: "center",
  },
  ios: { paddingHorizontal: t.space.sm, flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  picker: { color: t.color.ink },
});
