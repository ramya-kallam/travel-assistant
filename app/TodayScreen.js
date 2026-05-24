// screens/TodayScreen.js
import { useState } from 'react';
import {
  ActivityIndicator,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View
} from 'react-native';
import { COLORS } from './colors'; // your color file
import { useInterval } from './hooks/UseInterval';
import { replanTrip } from './lib/api';
import PlaceCard from './PlaceCard'; // your reusable card
import { useTripStore } from './store/TripStore'; // zustand store

// ────────────────────────────────────────────────────────────────
// Polling interval (adjust as needed: 30s = 30000, 60s = 60000)
const POLL_INTERVAL_MS = 60000;

export default function TodayScreen() {
  const {
    current_day,
    current_time,
    new_itinerary,
    isLoading,
    error,
    event_type,
    changes,
    severity,
    remaining_pois,
  } = useTripStore();
  const [previousItinerary, setPreviousItinerary] = useState(null);
  // Get today's data
  const today = new_itinerary?.days?.find((d) => d.dayNumber === current_day) || {
    places: [],
  };

  // Current/next place logic
  const nowMinutes = timeToMinutes(current_time);
  const currentOrNext = today.places.find(
    (p) => timeToMinutes(p.endTime) > nowMinutes
  ) || null;

  const hasReplan = event_type !== null;
  const lastReplan = {
    event_type,
    changes,
    severity,
  };

  // ── Load scenario ───────────────────────────────────────────────
  const loadScenario = async (scenarioName) => {
    try {
      let scenario;
      switch (scenarioName) {
        case 'normal-start':
          scenario = require('./demo-scenarios/normal-start.json');
          break;
        case 'delay-90min':
          scenario = require('./demo_scenarios/delay90min.json');
          console.log('Loaded scenario:', scenario);
          break;
        case 'rain-heavy':
          scenario = require('./demo_scenarios/heavy_rain.json');
          break;
        // add more cases
        default:
          console.warn(`Unknown scenario: ${scenarioName}`);
          return;
      }
      // Optional: override current_time to make it feel "live"
      // scenario.current_time = new Date().toLocaleTimeString('en-IN', {
      //   hour12: false,
      //   hour: '2-digit',
      //   minute: '2-digit'
      // });
      console.log(`Loading scenario: ${scenarioName}`, scenario);
      // Call your replan function with this exact payload
      setPreviousItinerary(scenario['new_itinerary']); // clear old
      // useTripStore.getState().setTripState({
      //   ...scenario,
      //   isLoading: true,
      //   error: null,
      // });
      // await replanTrip(scenario);


      await replanTrip(scenario);
      console.log(`Scenario ${scenarioName} loaded and replan triggered.`, useTripStore.getState().previous_itinerary);
      setPreviousItinerary(useTripStore.getState().previous_itinerary);
      // Optional: show toast / alert
      // Toast.show({ type: 'success', text1: `${scenarioName} loaded!` });

    } catch (err) {
      console.error('Scenario load failed:', err);
      // show error banner
    } finally {
      useTripStore.getState().setLoading(false);
    }
  };
  // ── Trigger replan function ─────────────────────────────────────
  const triggerReplan = async () => {
    console.log('Triggering replan...');
    console.log('Current store state:', useTripStore.getState());
    // const stateToSend = prepareStateForReplan(useTripStore.getState());
    // print('State to send for replan:', stateToSend);
    try {
      useTripStore.getState().setLoading(true);
      await replanTrip(useTripStore.getState());
      const current = useTripStore.getState().new_itinerary;
      const previous = useTripStore.getState().previous_itinerary;
      console.log('Replan successful. Current itinerary:', current, 'Previous itinerary:', previous);
      if (previous) {
        setPreviousItinerary(previous); // save old one before update
      }
      // store is updated automatically via updateFromReplan in api.js
    } catch (err) {
      console.warn('Replan failed:', err);
    }
  };
  // Temporary test version
// useEffect(() => {
//   // Comment out real API call
//   // triggerReplan();

//   // Use mock data instead
//   useTripStore.setState({
//         "trip_id": "overflow_trip_001",
//         "current_day": 1,
//         "current_time": "14:00",  
//         "time_left_today": 3.5,   
//         "total_days": 3,

//         "current_location": {
//             "name": "Manali Mall Road",
//             "lat": 32.2432,
//             "lon": 77.1892
//         },

//         "remaining_pois": [
//             {
//                 "poi_name": "Mall Road Walk",
//                 "duration": 2.5,
//                 "rating": 4.3,
//                 "day": 1,
//                 "category": "outdoor"
//             },
//             {
//                 "poi_name": "Solang Valley",
//                 "duration": 4.0,
//                 "rating": 4.7,
//                 "day": 2,
//                 "category": "outdoor"
//             },
//             {
//                 "poi_name": "Atal Tunnel",
//                 "duration": 2.5,
//                 "rating": 4.6,
//                 "day": 2,
//                 "category": "outdoor"
//             },
//             {
//                 "poi_name": "Cafe 1947",
//                 "duration": 1.5,
//                 "rating": 4.4,
//                 "day": 2,
//                 "category": "food"
//             },
//             {
//                 "poi_name": "Naggar Castle",
//                 "duration": 2.5,
//                 "rating": 4.5,
//                 "day": 3,
//                 "category": "indoor"
//             },
//             {
//                 "poi_name": "Art Gallery",
//                 "duration": 1.5,
//                 "rating": 4.2,
//                 "day": 3,
//                 "category": "indoor"
//             }
//         ],

//         "visited_pois": ["Hadimba Temple","Manu Temple","Van Vihar"],
//         "dropped_pois": [],

//         "event_type": "delay",
//         "event_data": {
//             "delay_minutes": 90,
//             "reason": "Heavy traffic near Solang"
//         },

//         "severity": null,
//         "action": null,
//         "changes": {},
//         "new_itinerary" : {
//       days: [
//         {
//           dayNumber: 1,
//           places: [
//             {
//               name: "Mall Road Walk",
//               category: "outdoor",
//               startTime: "14:00",
//               endTime: "16:30",
//               duration: 2.5,
//               rating: 4.3,
//               compressed: false,
//               pulled_forward: false,
//               rescheduled: true
//             }
//           ],
//           summary: {
//             totalPlaces: 1,
//             totalDistance: 3.5,
//             totalTime: 2.5
//           }
//         },
//         {
//           dayNumber: 2,
//           places: [
//             {
//               name: "Solang Valley",
//               category: "outdoor",
//               startTime: "09:30",   // shifted due to delay
//               endTime: "13:30",
//               duration: 4.0,
//               rating: 4.7,
//               compressed: false,
//               pulled_forward: false,
//               rescheduled: false
//             },
//             {
//               name: "Atal Tunnel",
//               category: "outdoor",
//               startTime: "14:00",
//               endTime: "16:30",
//               duration: 2.5,
//               rating: 4.6,
//               compressed: false,
//               pulled_forward: false,
//               rescheduled: false
//             },
//             {
//               name: "Cafe 1947",
//               category: "food",
//               startTime: "17:00",
//               endTime: "18:30",
//               duration: 1.5,
//               rating: 4.4,
//               compressed: false,
//               pulled_forward: false,
//               rescheduled: false
//             }
//           ],
//           summary: {
//             totalPlaces: 3,
//             totalDistance: 10.5,
//             totalTime: 8.0
//           }
//         },
//         {
//           dayNumber: 3,
//           places: [
//             {
//               name: "Naggar Castle",
//               category: "indoor",
//               startTime: "09:00",
//               endTime: "11:30",
//               duration: 2.5,
//               rating: 4.5,
//               compressed: false,
//               pulled_forward: false,
//               rescheduled: false
//             },
//             {
//               name: "Art Gallery",
//               category: "indoor",
//               startTime: "12:00",
//               endTime: "13:30",
//               duration: 1.5,
//               rating: 4.2,
//               compressed: false,
//               pulled_forward: false,
//               rescheduled: false
//             }
//           ],
//           summary: {
//             totalPlaces: 2,
//             totalDistance: 7.0,
//             totalTime: 4.0
//           }
//         }
//       ],
//       summary: {
//         totalDays: 3,
//         totalPlaces: 6,
//         optimized: true
//       }
//     }
//     });
// }, []);
  // Poll every X seconds while this screen is mounted
  useInterval(triggerReplan, POLL_INTERVAL_MS);

  // Initial load when screen opens
  // useEffect(() => {
  //   if (!new_itinerary) {
  //     triggerReplan();
  //   }
  // }, [new_itinerary]);

  // Pull-to-refresh
  // const onRefresh = () => {
  //   triggerReplan();
  // };

  // ── Render ──────────────────────────────────────────────────────
  if (isLoading && !new_itinerary) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color={COLORS.primary} />
        <Text style={styles.loadingText}>Loading your trip...</Text>
      </View>
    );
  }

  return (
    <ScrollView
      style={styles.container}
      // refreshControl={<RefreshControl refreshing={isLoading} onRefresh={onRefresh} />}
    >
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.tripTitle}>{useTripStore.getState().trip_name || 'My Trip'}</Text>
        <Text style={styles.dayInfo}>
          Day {current_day} of {new_itinerary?.summary?.totalDays || useTripStore.getState().total_days || '?'}
        </Text>
        <Text style={styles.currentTime}>Current time: {current_time}</Text>
      </View>

      {/* Replan / Delay Banner */}
      {hasReplan && (
        <View style={styles.statusBanner}>
          <Text style={styles.bannerTitle}>
            {lastReplan.event_type === 'delay' ? 'Delay Detected' : 'Schedule Updated'}
          </Text>
          <Text style={styles.bannerSubtitle}>
            {lastReplan.severity} • {lastReplan.action?.replace(/_/g, ' ') || 'Adjusted'}
          </Text>
          {lastReplan.changes?.reason && (
            <Text style={styles.reason}>Reason: {lastReplan.changes.reason}</Text>
          )}
          {lastReplan.changes?.delay_minutes && (
            <Text style={styles.reason}>
              ≈ {Math.round(lastReplan.changes.delay_minutes)} min delay
            </Text>
          )}
        </View>
      )}

      {/* Current / Next */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Now / Next</Text>

        {currentOrNext ? (
          <PlaceCard
            place={currentOrNext}
            isCurrent={true}
            wasChanged={
              currentOrNext .rescheduled ||
              currentOrNext.compressed ||
              currentOrNext.pulled_forward
            }
          />
        ) : (
          <Text style={styles.emptyText}>No activity scheduled right now</Text>
        )}
      </View>

      {/* Today's full schedule */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Today – Day {current_day}</Text>

        {today.places.length > 0 ? (
          today.places.map((place) => (
            <PlaceCard
              key={place.name}
              place={place}
              isCurrent={place === currentOrNext}
              wasChanged={
                place.rescheduled || place.compressed || place.pulled_forward
              }
            />
          ))
        ) : (
          <Text style={styles.emptyText}>Nothing planned for today yet</Text>
        )}
      </View>
      {previousItinerary && new_itinerary && (
      <View style={{ margin: 16, borderWidth: 1, borderColor: '#ddd', borderRadius: 12, overflow: 'hidden' }}>
        <View style={{ flexDirection: 'row', backgroundColor: '#f0f0f0', padding: 12 }}>
          <Text style={{ flex: 1, textAlign: 'center', fontWeight: 'bold' }}>Before Replan</Text>
          <View style={{ width: 1, backgroundColor: '#ddd' }} />
          <Text style={{ flex: 1, textAlign: 'center', fontWeight: 'bold' }}>After Replan</Text>
        </View>

        <View style={{ flexDirection: 'row' }}>
          {/* Left - Before */}
          <View style={{ flex: 1, padding: 12 }}>
            {previousItinerary.days.map(day => (
              <View key={day.dayNumber}>
                <Text style={{ fontWeight: '600' }}>Day {day.dayNumber}</Text>
                {day.places.map(p => (
                  <Text key={p.name} style={{ fontSize: 13, color: '#555' }}>
                    {p.startTime} – {p.name || p.poi_name}
                  </Text>
                ))}
              </View>
            ))}
          </View>

          {/* Divider */}
          <View style={{ width: 1, backgroundColor: '#ddd' }} />

          {/* Right - After */}
          <View style={{ flex: 1, padding: 12 }}>
            {new_itinerary.days.map(day => (
              <View key={day.dayNumber}>
                <Text style={{ fontWeight: '600' }}>Day {day.dayNumber}</Text>
                {day.places.map(p => (
                  <Text key={p.name} style={{ fontSize: 13 }}>
                    {p.startTime} – {p.name}
                    {(p.rescheduled || p.compressed || p.pulled_forward) && " ★ changed"}
                  </Text>
                ))}
              </View>
            ))}
          </View>
        </View>
      </View>
    )}
      {/* Quick actions */}
      <View style={styles.actions}>
        <TouchableOpacity style={styles.button} onPress={triggerReplan}>
          <Text style={styles.buttonText}>Refresh Plan</Text>
        </TouchableOpacity>
        <TouchableOpacity style={[styles.button, styles.secondary]}>
          <Text style={styles.secondaryText}>Report Issue</Text>
        </TouchableOpacity>
      </View>

      <View style={{ flexDirection: 'row', flexWrap: 'wrap', padding: 16, gap: 12 }}>
        <TouchableOpacity
          style={styles.scenarioButton}
          onPress={() => loadScenario('normal-start')}
        >
          <Text style={styles.buttonText}>Normal Start</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={[styles.scenarioButton, { backgroundColor: '#FF9500' }]}
          onPress={() => loadScenario('delay-90min')}
        >
          <Text style={styles.buttonText}>90 min Traffic Delay</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={[styles.scenarioButton, { backgroundColor: '#5856D6' }]}
          onPress={() => loadScenario('rain-heavy')}
        >
          <Text style={styles.buttonText}>Heavy Rain</Text>
        </TouchableOpacity>

        {/* more buttons */}
      </View>
      {error && (
        <View style={styles.errorBanner}>
          <Text style={styles.errorText}>Error: {error}</Text>
        </View>
      )}
    </ScrollView>
  );
}

// ── Helper function ─────────────────────────────────────────────────
function timeToMinutes(timeStr) {
  if (!timeStr || typeof timeStr !== 'string') return 0;
  const [hours, minutes] = timeStr.split(':').map(Number);
  return (hours || 0) * 60 + (minutes || 0);
}

// ── Styles ──────────────────────────────────────────────────────────
const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.lightGray,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: COLORS.lightGray,
  },
  loadingText: {
    marginTop: 16,
    fontSize: 16,
    color: COLORS.gray,
  },
  header: {
    padding: 20,
    backgroundColor: COLORS.primary,
    alignItems: 'center',
  },
  tripTitle: {
    color: 'white',
    fontSize: 22,
    fontWeight: 'bold',
  },
  dayInfo: {
    color: 'white',
    fontSize: 16,
    marginTop: 4,
  },
  currentTime: {
    color: 'rgba(255,255,255,0.9)',
    fontSize: 15,
    marginTop: 6,
  },
  statusBanner: {
    backgroundColor: '#FFF3E0',
    padding: 16,
    margin: 16,
    borderRadius: 12,
    borderLeftWidth: 5,
    borderLeftColor: COLORS.accent,
  },
  bannerTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#D2691E',
  },
  bannerSubtitle: {
    fontSize: 14,
    color: '#666',
    marginTop: 4,
  },
  reason: {
    marginTop: 8,
    fontSize: 14,
    color: '#444',
  },
  section: {
    paddingHorizontal: 16,
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    marginBottom: 12,
    color: COLORS.dark,
  },
  emptyText: {
    color: COLORS.gray,
    fontSize: 16,
    textAlign: 'center',
    padding: 20,
  },
  actions: {
    flexDirection: 'row',
    padding: 16,
    justifyContent: 'space-between',
  },
  button: {
    flex: 1,
    backgroundColor: COLORS.primary,
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
    marginHorizontal: 6,
  },
  secondary: {
    backgroundColor: '#E5E5EA',
  },
  scenarioButton: {
    flex: 1,
    backgroundColor: COLORS.accent,
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
    marginHorizontal: 6,
  },
  buttonText: {
    color: 'white',
    fontWeight: '600',
    fontSize: 16,
  },
  secondaryText: {
    color: COLORS.dark,
    fontWeight: '600',
    fontSize: 16,
  },
  errorBanner: {
    backgroundColor: '#ffebee',
    padding: 12,
    margin: 16,
    borderRadius: 8,
  },
  errorText: {
    color: '#c62828',
    textAlign: 'center',
  },
});