import { Accuracy, getCurrentPositionAsync, requestForegroundPermissionsAsync } from "expo-location";

export async function currentCoordinates() {
  const permission = await requestForegroundPermissionsAsync();
  if (!permission.granted) throw new Error("location unavailable");
  const { coords } = await getCurrentPositionAsync({ accuracy: Accuracy.Low });
  return {
    latitude: Number(coords.latitude.toFixed(2)),
    longitude: Number(coords.longitude.toFixed(2)),
  };
}
