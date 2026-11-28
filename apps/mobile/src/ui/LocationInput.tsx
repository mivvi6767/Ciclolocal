import { Text, View } from "react-native";
import type { LocationSuggestion } from "../domain/discovery";
import { suggestionName } from "../domain/discovery";
import { Button, Input, styles } from "./primitives";

export type LocationInputProps = {
  label: string;
  hint: string;
  listLabel: string;
  value: string;
  places?: LocationSuggestion[];
  approximate?: boolean;
  disabled: boolean;
  busy: boolean;
  onChange: (text: string) => void;
  onChoose: (place: LocationSuggestion) => void;
};

export function LocationInput({ label, hint, listLabel, value, places, disabled, onChange, onChoose }: LocationInputProps) {
  return <View style={styles.field}>
    <Input label={label} placeholder={hint} value={value} maxLength={100} editable={!disabled}
      autoCorrect={false} onChangeText={onChange} />
    {!!places?.length && <View accessibilityLabel={listLabel} style={styles.field}>
      <Text style={styles.label}>{listLabel}</Text>
      {places.map((place) => <Button key={place.id} secondary disabled={disabled}
        onPress={() => onChoose(place)}>{suggestionName(place)}</Button>)}
    </View>}
  </View>;
}
