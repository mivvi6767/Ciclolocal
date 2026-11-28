import { View } from "react-native";
import { Body, Button, styles } from "./primitives";

export type BudgetRangeProps = {
  label: string;
  value: number;
  max: number;
  step: number;
  disabled: boolean;
  valueText: string;
  increase: string;
  decrease: string;
  onChange: (amount: number) => void;
};

export function BudgetRange({ label, value, max, step, disabled, valueText,
  increase, decrease, onChange }: BudgetRangeProps) {
  const add = () => onChange(Math.min(value + step, max));
  const subtract = () => onChange(Math.max(value - step, 0));
  return <View style={styles.field}>
    <View accessible accessibilityRole="adjustable" accessibilityLabel={label}
      accessibilityState={{ disabled }} accessibilityValue={{ min: 0, max, now: value, text: valueText }}
      accessibilityActions={[{ name: "increment", label: increase }, { name: "decrement", label: decrease }]}
      onAccessibilityAction={(event) => {
        if (disabled) return;
        if (event.nativeEvent.actionName === "increment") add();
        if (event.nativeEvent.actionName === "decrement") subtract();
      }}><Body>{label} Â· {valueText}</Body></View>
    <View style={styles.row}>
      <Button secondary disabled={disabled || !value} onPress={subtract}>{decrease}</Button>
      <Button secondary disabled={disabled || value === max} onPress={add}>{increase}</Button>
    </View>
  </View>;
}
