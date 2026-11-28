export function currentCoordinates() {
  return new Promise<{ latitude: number; longitude: number }>((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error("location unavailable"));
      return;
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => resolve({
        latitude: Number(coords.latitude.toFixed(2)),
        longitude: Number(coords.longitude.toFixed(2)),
      }),
      (error) => reject(new Error(error.code === 1 ? "location_denied" : "location_unavailable")),
      { enableHighAccuracy: false, timeout: 8000 },
    );
  });
}
