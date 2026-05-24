// app/screens/LiveTripScreen.js

import { useEffect, useState } from "react";
import { Button, FlatList, StyleSheet, Text, View } from "react-native";

const LiveTripScreen = ({ route }) => {
  const { itinerary = [], metadata = null } = route.params || {};

  const [currentTime, setCurrentTime] = useState(getCurrentTimeString());
  const currentIndex = getCurrentStopIndex(itinerary, currentTime);

  // Update time every minute
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentTime(getCurrentTimeString());
    }, 60000);
    return () => clearInterval(interval);
  }, []);

  const handleAdvanceTime = () => {
    setCurrentTime((prev) => addMinutes(prev, 30)); // demo only
  };

  return (
    <View style={styles.container}>
      <Text style={styles.header}>Live Trip</Text>
      <Text style={styles.subheader}>Current Time: {currentTime}</Text>

      {/* Replanning banner */}
      {metadata?.event_type && (
        <View style={styles.alertBox}>
          <Text style={styles.alertText}>
            ⚠️ Plan updated due to {metadata.event_type}.
          </Text>
          {metadata?.changes?.affected_poi && (
            <Text style={styles.alertSubtext}>
              Affected stop: {metadata.changes.affected_poi}
            </Text>
          )}
        </View>
      )}

      {/* Current stop */}
      {currentIndex !== null ? (
        <View style={styles.currentBox}>
          <Text style={styles.currentTitle}>You are currently at:</Text>
          <Text style={styles.currentPlace}>
            {itinerary[currentIndex].name}
          </Text>
          <Text style={styles.currentTimeRange}>
            {itinerary[currentIndex].start_time} –{" "}
            {itinerary[currentIndex].end_time}
          </Text>
        </View>
      ) : (
        <Text style={styles.currentPlace}>
          Trip not started yet or already finished.
        </Text>
      )}

      {/* Timeline */}
      <FlatList
        data={itinerary}
        keyExtractor={(item) => item.poi_id}
        renderItem={({ item, index }) => {
          const isCurrent = index === currentIndex;
          const isCompleted = currentIndex !== null && index < currentIndex;

          return (
            <View style={styles.row}>
              <View style={styles.indicatorColumn}>
                <View
                  style={[
                    styles.circle,
                    isCurrent && styles.currentCircle,
                    isCompleted && styles.completedCircle,
                  ]}
                />
                {index < itinerary.length - 1 && (
                  <View style={styles.line} />
                )}
              </View>

              <View
                style={[
                  styles.card,
                  isCurrent && styles.currentCard,
                  isCompleted && styles.completedCard,
                ]}
              >
                <Text style={styles.time}>
                  {item.start_time} – {item.end_time}
                </Text>
                <Text style={styles.name}>{item.name}</Text>
              </View>
            </View>
          );
        }}
      />

      {/* Demo control */}
      <View style={styles.demoControls}>
        <Button title="Advance Time +30 min" onPress={handleAdvanceTime} />
      </View>
    </View>
  );
};

/* ---------------- Helper functions ---------------- */

function getCurrentStopIndex(stops, currentTime) {
  for (let i = 0; i < stops.length; i++) {
    const { start_time, end_time } = stops[i];
    if (currentTime >= start_time && currentTime <= end_time) {
      return i;
    }
  }
  return null;
}

function getCurrentTimeString() {
  const now = new Date();
  return now.toTimeString().slice(0, 5);
}

function addMinutes(timeStr, minutesToAdd) {
  const [hours, minutes] = timeStr.split(":").map(Number);
  const date = new Date();
  date.setHours(hours);
  date.setMinutes(minutes + minutesToAdd);
  return date.toTimeString().slice(0, 5);
}

/* ---------------- Styles ---------------- */

const styles = StyleSheet.create({
  container: { flex: 1, padding: 16, backgroundColor: "#f5f5f5" },
  header: { fontSize: 22, fontWeight: "bold", marginBottom: 4 },
  subheader: { fontSize: 14, color: "#666", marginBottom: 12 },

  alertBox: {
    backgroundColor: "#FFF3E0",
    padding: 10,
    borderRadius: 8,
    borderColor: "#FB8C00",
    borderWidth: 1,
    marginBottom: 12,
  },
  alertText: { fontSize: 14, fontWeight: "bold", color: "#E65100" },
  alertSubtext: { fontSize: 12, color: "#E65100", marginTop: 4 },

  currentBox: {
    backgroundColor: "#E8F5E9",
    padding: 12,
    borderRadius: 10,
    marginBottom: 16,
    borderWidth: 1,
    borderColor: "#4CAF50",
  },
  currentTitle: { fontSize: 14, color: "#2E7D32" },
  currentPlace: { fontSize: 18, fontWeight: "bold", marginTop: 4 },
  currentTimeRange: { fontSize: 14, color: "#555" },

  row: { flexDirection: "row", paddingVertical: 8 },
  indicatorColumn: { width: 30, alignItems: "center" },
  circle: {
    width: 12,
    height: 12,
    borderRadius: 6,
    backgroundColor: "#ccc",
  },
  currentCircle: {
    backgroundColor: "#4CAF50",
    width: 16,
    height: 16,
    borderRadius: 8,
  },
  completedCircle: {
    backgroundColor: "#999",
  },
  line: {
    flex: 1,
    width: 2,
    backgroundColor: "#ccc",
    marginTop: 2,
  },
  card: {
    flex: 1,
    backgroundColor: "#fff",
    padding: 12,
    borderRadius: 10,
    elevation: 2,
  },
  currentCard: {
    borderWidth: 2,
    borderColor: "#4CAF50",
    backgroundColor: "#E8F5E9",
  },
  completedCard: {
    opacity: 0.5,
  },
  time: { fontWeight: "bold", marginBottom: 4 },
  name: { fontSize: 16 },

  demoControls: { marginTop: 12 },
});

export default LiveTripScreen;
