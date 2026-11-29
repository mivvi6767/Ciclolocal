import { useState, type ComponentProps } from "react";
import { Pressable, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import Feather from "@expo/vector-icons/Feather";
import type { Language } from "@ciclolocal/api-client";
import { productCategories, type ProductCategory } from "../domain/catalogue";
import { label } from "../i18n/copy";
import { discoveryCopy } from "../i18n/discovery";
import { tokens as t } from "../theme/tokens";

type Icon = ComponentProps<typeof Feather>["name"];
const icons: Record<ProductCategory, Icon> = {
  disposable_pad: "minus", tampon: "droplet", menstrual_cup: "filter", menstrual_disc: "disc",
  reusable_pad: "layers", period_underwear: "shield", pantyliner: "bookmark", menstrual_kit: "package", other: "more-horizontal",
};

export function ProductChoices({ language, selected, onChange, disabled }: {
  language: Language; selected: ProductCategory[]; onChange: (selection: ProductCategory[]) => void; disabled: boolean;
}) {
  const { width } = useWindowDimensions();
  const [focused, setFocused] = useState<string | null>(null);
  const text = discoveryCopy(language);
  const options = [{ id: "all", name: text.allProducts, icon: "grid" as Icon },
    ...productCategories.map((id) => ({ id, name: label(language, id), icon: icons[id] }))] as const;
  return <View style={styles.grid}>
    {options.map(({ id, name, icon }) => {
      const checked = id === "all" ? !selected.length : selected.includes(id);
      return <Pressable key={id} accessibilityRole="checkbox" accessibilityLabel={name}
        accessibilityState={{ checked, disabled }} aria-checked={checked} disabled={disabled}
        onFocus={() => setFocused(id)} onBlur={() => setFocused(null)}
        style={[
          styles.choice, width >= t.layout.narrow ? styles.third : styles.half, checked && styles.selected,
          focused === id && styles.focused, disabled && styles.disabled,
        ]}
        onPress={() => onChange(id === "all" ? [] : checked ? selected.filter((item) => item !== id) : [...selected, id])}>
        <Feather name={icon} size={18} color={t.color.accent} accessible={false} />
        <Text style={styles.name}>{name}</Text>
        {checked && <Feather name="check" size={16} color={t.color.accent} accessible={false} />}
      </Pressable>;
    })}
  </View>;
}

const styles = StyleSheet.create({
  grid: { flexDirection: "row", flexWrap: "wrap", gap: t.space.xs },
  choice: {
    flexDirection: "row", alignItems: "center", gap: t.space.xs, padding: t.space.xs,
    minHeight: 58, borderWidth: 1, borderRadius: t.radius.control,
    borderColor: t.color.line, backgroundColor: t.color.paper,
  },
  half: { flexBasis: "48%" },
  third: { flexBasis: "32%" },
  selected: { borderColor: t.color.accent, borderWidth: 2, backgroundColor: t.color.pale },
  focused: { borderColor: t.color.focus },
  disabled: { opacity: 0.68 },
  name: { color: t.color.ink, fontSize: t.text.small, fontWeight: "600", lineHeight: 21, flex: 1 },
});
