import * as Location from 'expo-location';
import { useEffect, useRef, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { API_BASE_URL } from '../config/config';

// --- Geofencing Helpers ---
function getDistanceFromLatLonInMeters(lat1, lon1, lat2, lon2) {
  var R = 6371; // km
  var dLat = deg2rad(lat2 - lat1);
  var dLon = deg2rad(lon2 - lon1);
  var a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(deg2rad(lat1)) * Math.cos(deg2rad(lat2)) *
    Math.sin(dLon / 2) * Math.sin(dLon / 2);
  var c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  var d = R * c;
  return d * 1000; // meters
}

function deg2rad(deg) {
  return deg * (Math.PI / 180);
}

export default function LiveLocationTracker({ nextPoiName, tripId, places, currentLegIndex, onLegTransition, onArrive }) {
  const [location, setLocation] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [arrivedPoi, setArrivedPoi] = useState(null); // Tracks geofence arrival
  const lastSyncTime = useRef(0);

  // Refs to fix stale closures inside the location subscriber interval
  const currentLegIndexRef = useRef(currentLegIndex);
  currentLegIndexRef.current = currentLegIndex;
  const arrivedPoiRef = useRef(arrivedPoi);
  arrivedPoiRef.current = arrivedPoi;

  useEffect(() => {
    let locationSubscriber = null;

    (async () => {
      try {
        let { status } = await Location.requestForegroundPermissionsAsync();
        if (status !== 'granted') {
          setErrorMsg('Permission to access location was denied');
          return;
        }

        locationSubscriber = await Location.watchPositionAsync(
          {
            accuracy: Location.Accuracy.High,
            timeInterval: 1000,
            distanceInterval: 1,
          },
          async (loc) => {
            setLocation(loc.coords);

            // Helper locally to extract any format of coordinates that the AI might have returned
            const getCoords = (p) => {
              if (!p) return null;
              if (p.coordinates && p.coordinates.length >= 2) return p.coordinates;
              if (p.lat !== undefined && p.lon !== undefined) return [p.lat, p.lon];
              if (p.latitude !== undefined && p.longitude !== undefined) return [p.latitude, p.longitude];
              return null;
            };

            // Phase 1 GPS State Machine: Track only the active POI
            const currentIndex = currentLegIndexRef.current;
            const expectedPoi = places && currentIndex !== undefined && currentIndex < places.length
              ? places[currentIndex]
              : null;

            const targetCoords = getCoords(expectedPoi);

            if (expectedPoi && targetCoords) {
              const dist = getDistanceFromLatLonInMeters(
                loc.coords.latitude,
                loc.coords.longitude,
                targetCoords[0],
                targetCoords[1]
              );

              if (dist < 600) {
                // We arrived
                if (arrivedPoiRef.current !== expectedPoi.name) {
                  console.log(`[Geofence Radar] Entering arrival zone < 600m for ${expectedPoi.name}`);
                  setArrivedPoi(expectedPoi.name);
                  if (onArrive) onArrive(expectedPoi.name);
                }
              } else if (dist > 650) {
                // We left the POI! Progress the state machine
                if (arrivedPoiRef.current === expectedPoi.name) {
                  console.log(`[Geofence Radar] Leaving arrival zone > 650m for ${expectedPoi.name}. Erasing arrivedPoi.`);
                  setArrivedPoi(null);
                  if (onLegTransition) onLegTransition(currentIndex + 1);
                }
              }
            } else if (places && places.length > 0) {
              // Graceful fallback if no index is provided or coords are malformed
              let foundArrival = null;
              for (const place of places) {
                const pCoords = getCoords(place);
                if (pCoords) {
                  const dist = getDistanceFromLatLonInMeters(
                    loc.coords.latitude, loc.coords.longitude,
                    pCoords[0], pCoords[1]
                  );
                  if (dist < 600) {
                    foundArrival = place.name;
                    break;
                  }
                }
              }
              // Only overwrite arrivedPoi if we found a new arrival, 
              // otherwise let the previous state persist unless explicitly cleared.
              if (foundArrival && arrivedPoiRef.current !== foundArrival) {
                 setArrivedPoi(foundArrival);
              }
            }

            // Backend Sync Logic - throttled to every 30 seconds
            const now = Date.now();
            if (tripId && now - lastSyncTime.current > 30000) {
              lastSyncTime.current = now;
              try {
                const backendUrl = `${API_BASE_URL}/update_location`;

                await fetch(backendUrl, {
                  method: 'POST',
                  headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify({
                    session_id: tripId,
                    lat: loc.coords.latitude,
                    lng: loc.coords.longitude,
                    timestamp: now
                  })
                });
                console.log(`📡 Synced location to backend: ${loc.coords.latitude}, ${loc.coords.longitude}`);
              } catch (e) {
                console.log('Failed to sync location to backend (is server running?)', e);
              }
            }
          }
        );
      } catch (e) {
        setErrorMsg("Error starting location tracking");
      }
    })();

    return () => {
      if (locationSubscriber) locationSubscriber.remove();
    };
  }, [tripId, places]); // Added places to dependency map

  let distanceToNext = null;
  let etaMins = null;

  if (nextPoiName && places && location) {
    const nextPoi = places.find(p => p.name === nextPoiName);
    if (nextPoi && nextPoi.coordinates && nextPoi.coordinates.length >= 2) {
      distanceToNext = getDistanceFromLatLonInMeters(
        location.latitude, location.longitude,
        nextPoi.coordinates[0], nextPoi.coordinates[1]
      );

      const speedMs = location.speed || 0;
      // If moving > 3.6km/h, use exact speed. Otherwise assume city avg of ~30km/h (8.3 m/s)
      const effectiveSpeed = speedMs > 1 ? speedMs : 8.3;
      etaMins = Math.ceil((distanceToNext / effectiveSpeed) / 60);
    }
  }

  if (errorMsg) return <View style={styles.trackerBox}><Text style={{ color: 'red' }}>{errorMsg}</Text></View>;
  if (!location) return <View style={styles.trackerBox}><Text style={styles.pulseText}>📡 Connecting to GPS...</Text></View>;

  console.log(`[UI TICK] arrivedPoi: "${arrivedPoi}", nextPoiName: "${nextPoiName}", dist: ${distanceToNext}, currLegIndex: ${currentLegIndex}`);

  return (
    <View style={styles.trackerBox}>
      <Text style={styles.pulseText}>🔴 LIVE TRACKING</Text>

      <Text style={styles.coordText}>
        Lat: {location.latitude.toFixed(5)} | Lng: {location.longitude.toFixed(5)}
      </Text>

      <Text style={styles.speedText}>
        Current Speed: {(location.speed * 3.6 || 0).toFixed(1)} km/h
      </Text>

      {arrivedPoi ? (
        <Text style={[styles.destinationText, { color: '#00FF00', fontSize: 16 }]}>
          📍 ARRIVED AT: {arrivedPoi}
        </Text>
      ) : nextPoiName && (
        <View style={{ marginTop: 8 }}>
          <Text style={styles.destinationText}>🚗 Heading to: {nextPoiName}</Text>
          {distanceToNext !== null && (
            <Text style={styles.etaText}>
              📏 {(distanceToNext > 1000 ? (distanceToNext / 1000).toFixed(1) + ' km' : Math.round(distanceToNext) + ' m')} away • ⏱️ ~{etaMins} mins
            </Text>
          )}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  trackerBox: {
    backgroundColor: '#1E1E1E',
    padding: 15,
    borderRadius: 10,
    marginHorizontal: 16,
    marginVertical: 10,
    borderLeftWidth: 4,
    borderLeftColor: '#00FF00',
  },
  pulseText: { color: '#00FF00', fontWeight: 'bold', marginBottom: 5 },
  coordText: { color: '#FFFFFF', fontFamily: 'monospace', fontSize: 16 },
  speedText: { color: '#AAAAAA', fontSize: 13, marginTop: 5 },
  destinationText: { color: '#FFD700', marginTop: 5, fontWeight: '600' },
  etaText: { color: '#88CCFF', fontSize: 14, marginTop: 3, fontWeight: '500' }
});
