// import axios from 'axios';
// import { useState } from 'react';
// import { Button, StyleSheet, Text, TextInput, View } from 'react-native';
// import ItineraryList from '../components/ItineraryList';
// import { API_BASE_URL } from '../config/config';

// export default function PlanScreen() {
//   const [destination, setDestination] = useState('');
//   const [days, setDays] = useState('3');
//   const [preferences, setPreferences] = useState('');
//   const [itinerary, setItinerary] = useState([]);
//   const [error, setError] = useState('');

//   const fetchPlan = async () => {
//     console.log("Fetching plan called");
//     try {
//       console.log("Fetching plan", { destination, days, preferences });
//       setError('');
//       const preferencesArr = preferences.split(',').map(x => x.trim());
//       console.log("Preferences array:", preferencesArr);
//       const res = await axios.post(`${API_BASE_URL}/generate-itinerary`, {
//         destination,
//         days: parseInt(days, 10),
//         preferences: preferencesArr,
//       });
//       console.log("Itinerary received:", res.data);
//       setItinerary(res.data);
//     } catch (err) {
//       console.error(err);
//       setError('Failed to fetch itinerary.');
//     }
//   };

//   return (
//     <View style={styles.container}>
//       <Text style={styles.header}>Plan Your Trip</Text>
//       <TextInput
//         placeholder="Destination"
//         value={destination}
//         onChangeText={setDestination}
//         style={styles.input}
//       />
//       <TextInput
//         placeholder="Days"
//         keyboardType="numeric"
//         value={days}
//         onChangeText={setDays}
//         style={styles.input}
//       />
//       <TextInput
//         placeholder="Preferences (comma-separated e.g. food,nature)"
//         value={preferences}
//         onChangeText={setPreferences}
//         style={styles.input}
//       />
//       <Button title="Generate Itinerary" onPress={fetchPlan} />
//       {error ? <Text style={styles.error}>{error}</Text> : null}
//       <ItineraryList itinerary={itinerary} />
//     </View>
//   );
// }

import axios from 'axios';
import { useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Button, StyleSheet, Text, TextInput, View } from 'react-native';
import ItineraryList from '../components/ItineraryList';
import { API_BASE_URL } from '../config/config';

export default function PlanScreen() {
  const { userId } = useLocalSearchParams();
  // console.log(userIdProp, route?.params);
  //console.log("PlanScreen mounted with userId:", userId);
  
  const [destination, setDestination] = useState('');
  const [days, setDays] = useState('3');
  const [preferences, setPreferences] = useState('');
  const [tripType, setTripType] = useState('relaxed');
  const [budgetLevel, setBudgetLevel] = useState('medium');
  const [groupType, setGroupType] = useState('solo');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [source, setSource] = useState('');
  const [itinerary, setItinerary] = useState([]);
  const [error, setError] = useState('');

  const fetchPlan = async () => {
    // if (!userId) {
    //   setError('User not authenticated. Please login again.');
    //   return;
    // }
    
    console.log("Fetching plan", { destination, days, preferences, userId });
    try {
      setError('');
      const preferencesArr = preferences ? preferences.split(',').map(x => x.trim()) : [];
      const res = await axios.post(`${API_BASE_URL}/generate-itinerary`, {
        user_id: userId,
        source,
        destination,
        start_date: startDate || null,
        end_date: endDate || null,
        days: parseInt(days, 10),
        preferences: preferencesArr,
        trip_type: tripType,
        budget_level: budgetLevel,
        group_type: groupType,
      });
      console.log("Itinerary received:", res.data);
      setItinerary(res.data.itinerary || []);
    } catch (err) {
      console.error(err);
      setError('Failed to fetch itinerary.');
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.header}>Plan Your Trip</Text>
      <TextInput placeholder="Source (optional)" value={source} onChangeText={setSource} style={styles.input} />
      <TextInput placeholder="Destination *" value={destination} onChangeText={setDestination} style={styles.input} />
      <TextInput placeholder="Days *" keyboardType="numeric" value={days} onChangeText={setDays} style={styles.input} />
      <TextInput placeholder="Preferences (food,nature)" value={preferences} onChangeText={setPreferences} style={styles.input} />
      <TextInput placeholder="Trip type (relaxed/packed)" value={tripType} onChangeText={setTripType} style={styles.input} />
      <TextInput placeholder="Budget (low/medium/high)" value={budgetLevel} onChangeText={setBudgetLevel} style={styles.input} />
      <TextInput placeholder="Group (solo/family)" value={groupType} onChangeText={setGroupType} style={styles.input} />
      <Button title="Generate Itinerary" onPress={fetchPlan} />
      {error ? <Text style={styles.error}>{error}</Text> : null}
      <ItineraryList itinerary={itinerary} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { padding: 32, flex: 1 },
  header: { fontSize: 22, fontWeight: 'bold', marginBottom: 24 },
  input: { 
    borderWidth: 1, 
    borderColor: '#ccc', 
    padding: 8, 
    marginBottom: 12,
    borderRadius: 4,
    color: '#000',
    backgroundColor: '#fff',
  },
  error: { color: 'red', marginTop: 10 },
});
