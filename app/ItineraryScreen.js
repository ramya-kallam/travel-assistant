// screens/ItineraryScreen.js
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { COLORS } from './colors';
import PlaceCard from './PlaceCard';
const MOCK_ITINERARY = {
  days: [
    {
      dayNumber: 1,
      places: [
        {
          name: "Mall Road Walk",
          category: "outdoor",
          startTime: "14:00",
          endTime: "16:30",
          duration: 2.5,
          rating: 4.3,
          compressed: false,
          pulled_forward: false,
          rescheduled: true,        // ← show change badge
        },
      ],
      summary: {
        totalPlaces: 1,
        totalDistance: 3.5,
        totalTime: 2.5
      }
    },
    {
      dayNumber: 2,
      places: [
        {
          name: "Solang Valley",
          category: "outdoor",
          startTime: "09:00",
          endTime: "13:00",
          duration: 4.0,
          rating: 4.7,
          compressed: false,
          pulled_forward: false,
          rescheduled: false,
        },
        {
          name: "Atal Tunnel",
          category: "outdoor",
          startTime: "13:30",
          endTime: "16:00",
          duration: 2.5,
          rating: 4.6,
          compressed: true,          // ← show change badge
          pulled_forward: false,
          rescheduled: false,
        },
        {
          name: "Cafe 1947",
          category: "food",
          startTime: "16:30",
          endTime: "18:00",
          duration: 1.5,
          rating: 4.4,
          compressed: false,
          pulled_forward: true,      // ← show change badge
          rescheduled: false,
        },
      ],
      summary: {
        totalPlaces: 3,
        totalDistance: 10.5,
        totalTime: 8.0
      }
    },
    {
      dayNumber: 3,
      places: [
        {
          name: "Naggar Castle",
          category: "indoor",
          startTime: "09:00",
          endTime: "11:30",
          duration: 2.5,
          rating: 4.5,
          compressed: false,
          pulled_forward: false,
          rescheduled: false,
        },
        {
          name: "Art Gallery",
          category: "indoor",
          startTime: "12:00",
          endTime: "13:30",
          duration: 1.5,
          rating: 4.2,
          compressed: false,
          pulled_forward: false,
          rescheduled: false,
        },
      ],
      summary: {
        totalPlaces: 2,
        totalDistance: 7.0,
        totalTime: 4.0
      }
    },
  ],
  summary: {
    totalDays: 3,
    totalPlaces: 6,
    optimized: true
  }
};
export default function ItineraryScreen() {
  const itinerary = MOCK_ITINERARY;
    const currentDay = 1;
  if (!itinerary?.days) {
    return (
      <View style={styles.center}>
        <Text>No itinerary available</Text>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>Full Itinerary</Text>
        <Text style={styles.summary}>
          {itinerary.summary.totalDays} days • {itinerary.summary.totalPlaces} places
        </Text>
      </View>

      {itinerary.days.map((day) => (
        <View key={day.dayNumber} style={styles.dayContainer}>
          <View style={[
            styles.dayHeader,
            day.dayNumber === currentDay && styles.todayHeader
          ]}>
            <Text style={styles.dayTitle}>
              Day {day.dayNumber}
              {day.dayNumber === currentDay && ' • Today'}
            </Text>
            <Text style={styles.dayMeta}>
              {day.places.length} places • {day.summary?.totalTime || '?'}h
            </Text>
          </View>

          {day.places.map((place) => (
            <PlaceCard
              key={place.name}
              place={place}
              isCurrent={day.dayNumber === currentDay && place === day.places[0]} // simplistic
              wasChanged={place.rescheduled || place.compressed || place.pulled_forward}
              tripId={itinerary.id || 'mock-trip-id'}
              userId={'mock-user-123'}
            />
          ))}
        </View>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.lightGray,
  },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  header: {
    padding: 20,
    backgroundColor: COLORS.primary,
    alignItems: 'center',
  },
  title: {
    color: 'white',
    fontSize: 24,
    fontWeight: 'bold',
  },
  summary: {
    color: 'rgba(255,255,255,0.9)',
    fontSize: 16,
    marginTop: 6,
  },
  dayContainer: {
    marginBottom: 16,
  },
  dayHeader: {
    backgroundColor: '#FFFFFF',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#E5E5EA',
  },
  todayHeader: {
    backgroundColor: '#E8F4FF',
  },
  dayTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: COLORS.dark,
  },
  dayMeta: {
    fontSize: 14,
    color: COLORS.gray,
    marginTop: 4,
  },
});