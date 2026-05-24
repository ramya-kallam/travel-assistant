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

import { useState } from 'react';
import { Button, StyleSheet, Text, View } from 'react-native';
import ItineraryList from './components/ItineraryList';

export default function PlanScreen({ route }) {
  const userId = route?.params?.userId;
  // console.log(userIdProp, route?.params);
  console.log("PlanScreen mounted with userId:", userId);
  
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
    
    // console.log("Fetching plan", { destination, days, preferences, userId });
    // try {
    //   setError('');
    //   const preferencesArr = preferences ? preferences.split(',').map(x => x.trim()) : [];
    //   const res = await axios.post(`${API_BASE_URL}/generate-itinerary`, {
    //     user_id: userId,
    //     source,
    //     destination,
    //     start_date: startDate || null,
    //     end_date: endDate || null,
    //     days: parseInt(days, 10),
    //     preferences: preferencesArr,
    //     trip_type: tripType,
    //     budget_level: budgetLevel,
    //     group_type: groupType,
    //   });
    //   console.log("Itinerary received:", res.data);
    //   setItinerary(res.data.itinerary || []);
    // } catch (err) {
    //   console.error(err);
    //   setError('Failed to fetch itinerary.');
    // }
    const new_itinerary = {
      "days": [
        {
          "places": [
            {
              "name": "Chowmahalla Palace",
              "rating": 4.4,
              "endTime": "13:00",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 120,
              "entryCost": 200,
              "startTime": "10:00",
              "travelTime": 0,
              "closingTime": "17:00",
              "coordinates": [
                17.3580016,
                78.4716789
              ],
              "openingTime": "10:00",
              "optimalTime": "any",
              "runningTotal": 200,
              "transportCost": 0,
              "travelDistance": 0
            },
            {
              "name": "The Nizam's Museum",
              "rating": 4.2,
              "endTime": "16:14",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "13:14",
              "travelTime": 14,
              "closingTime": "16:00",
              "coordinates": [
                17.3664944,
                78.4828496
              ],
              "openingTime": "10:00",
              "optimalTime": "any",
              "routeSummary": "Mir Alam Mandi Rd",
              "runningTotal": 422.74,
              "transportCost": 52.06,
              "transportMode": "taxi",
              "travelDistance": 3.47
            },
            {
              "name": "Mahatma Gandhi Digital Museum",
              "rating": 4.1,
              "endTime": "19:43",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "16:43",
              "travelTime": 29,
              "closingTime": "17:00",
              "coordinates": [
                17.372606,
                78.413542
              ],
              "openingTime": "09:00",
              "optimalTime": "any",
              "routeSummary": "Sant Sri Keshava Swamy Maharaj Marg",
              "runningTotal": 733.53,
              "transportCost": 145.52,
              "transportMode": "taxi",
              "travelDistance": 9.7
            },
            {
              "name": "State Gallery of Art",
              "rating": 4.4,
              "endTime": "23:11",
              "category": "art_gallery",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "20:11",
              "travelTime": 28,
              "closingTime": "19:00",
              "coordinates": [
                17.436599,
                78.3979179
              ],
              "openingTime": "11:00",
              "optimalTime": "any",
              "routeSummary": "NH163",
              "runningTotal": 1043.13,
              "transportCost": 177.31,
              "transportMode": "taxi",
              "travelDistance": 11.82
            },
            {
              "name": "Shri Kotla Vijaybhaskar Reddy Botanical Garden",
              "rating": 4.3,
              "endTime": "02:31",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "23:31",
              "travelTime": 20,
              "closingTime": "18:00",
              "coordinates": [
                17.4563733,
                78.3610029
              ],
              "openingTime": "06:00",
              "optimalTime": "any",
              "routeSummary": "Hitech City Rd",
              "runningTotal": 1310.49,
              "transportCost": 97.44,
              "transportMode": "taxi",
              "travelDistance": 6.5
            }
          ],
          "isEmpty": false,
          "summary": {
            "dayCost": 1472.33,
            "endTime": "25:31",
            "timeUsed": 17.52,
            "totalPlaces": 5,
            "timeAvailable": 14,
            "totalDistance": 31.49,
            "transportCost": 472.33,
            "attractionCost": 1000,
            "timeUtilization": 125.1
          },
          "dayNumber": 1,
          "mealBreaks": [
            {
              "type": "breakfast",
              "window": "morning",
              "suggestedTime": "08:00-09:00"
            },
            {
              "type": "lunch",
              "window": "afternoon",
              "suggestedTime": "13:00-14:00"
            },
            {
              "type": "dinner",
              "window": "evening",
              "suggestedTime": "19:30-20:30"
            }
          ]
        },
        {
          "places": [
            {
              "name": "Snow World",
              "rating": 4.1,
              "endTime": "13:00",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 120,
              "entryCost": 200,
              "startTime": "10:00",
              "travelTime": 0,
              "closingTime": "21:00",
              "coordinates": [
                17.4145065,
                78.481012
              ],
              "openingTime": "10:00",
              "optimalTime": "any",
              "runningTotal": 200,
              "transportCost": 0,
              "travelDistance": 0
            },
            {
              "name": "Centenary Heritage Museum",
              "rating": 4.3,
              "endTime": "16:08",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "13:08",
              "travelTime": 8,
              "closingTime": "17:00",
              "coordinates": [
                17.3969084,
                78.4745261
              ],
              "openingTime": "10:00",
              "optimalTime": "any",
              "routeSummary": "Basheerbagh Rd/Hyderabad - Ramagundam Rd",
              "runningTotal": 431.11,
              "transportCost": 44.02,
              "transportMode": "taxi",
              "travelDistance": 2.94
            },
            {
              "name": "Salar Jung Museum Entry",
              "rating": 4.4,
              "endTime": "19:20",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "16:20",
              "travelTime": 12,
              "closingTime": "18:00",
              "coordinates": [
                17.3722029,
                78.480614
              ],
              "openingTime": "09:00",
              "optimalTime": "any",
              "routeSummary": "Abids Road and NH 44",
              "runningTotal": 673.45,
              "transportCost": 62.81,
              "transportMode": "taxi",
              "travelDistance": 4.19
            },
            {
              "name": "Purani Haveli",
              "rating": 4.4,
              "endTime": "22:34",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "19:34",
              "travelTime": 14,
              "closingTime": "17:00",
              "coordinates": [
                17.3666724,
                78.4828835
              ],
              "openingTime": "10:00",
              "optimalTime": "any",
              "routeSummary": "Mir Alam Mandi Rd",
              "runningTotal": 883.35,
              "transportCost": 0,
              "transportMode": "walk",
              "travelDistance": 0.99
            },
            {
              "name": "Mahavir Harina Vanasthali National Park",
              "rating": 4,
              "endTime": "02:10",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "23:10",
              "travelTime": 36,
              "closingTime": "17:00",
              "coordinates": [
                17.3408629,
                78.5849434
              ],
              "openingTime": "09:00",
              "optimalTime": "any",
              "routeSummary": "NH 65",
              "runningTotal": 1251.44,
              "transportCost": 216.21,
              "transportMode": "taxi",
              "travelDistance": 14.41
            }
          ],
          "isEmpty": false,
          "summary": {
            "dayCost": 1323.04,
            "endTime": "25:25",
            "timeUsed": 17.42,
            "totalPlaces": 5,
            "timeAvailable": 14,
            "totalDistance": 22.53,
            "transportCost": 323.04,
            "attractionCost": 1000,
            "timeUtilization": 124.4
          },
          "dayNumber": 2,
          "mealBreaks": [
            {
              "type": "breakfast",
              "window": "morning",
              "suggestedTime": "08:00-09:00"
            },
            {
              "type": "lunch",
              "window": "afternoon",
              "suggestedTime": "13:00-14:00"
            },
            {
              "type": "dinner",
              "window": "evening",
              "suggestedTime": "19:30-20:30"
            }
          ]
        },
        {
          "places": [
            {
              "name": "Krishna Kanth Park",
              "rating": 4.2,
              "endTime": "11:00",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "08:00",
              "travelTime": 0,
              "closingTime": "21:00",
              "coordinates": [
                17.4401416,
                78.430342
              ],
              "openingTime": "05:00",
              "optimalTime": "any",
              "runningTotal": 200,
              "transportCost": 0,
              "travelDistance": 0
            },
            {
              "name": "Dhi Artspace",
              "rating": 4.6,
              "endTime": "14:11",
              "category": "art_gallery",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "11:11",
              "travelTime": 11,
              "closingTime": "19:00",
              "coordinates": [
                17.4377261,
                78.451459
              ],
              "openingTime": "11:00",
              "optimalTime": "any",
              "routeSummary": "Vengal Rao Nagar Rd",
              "runningTotal": 433.84,
              "transportCost": 56.34,
              "transportMode": "taxi",
              "travelDistance": 3.76
            },
            {
              "name": "Telangana State Archaeology Museum",
              "rating": 4.2,
              "endTime": "17:32",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "14:32",
              "travelTime": 21,
              "closingTime": "17:00",
              "coordinates": [
                17.3992596,
                78.4703147
              ],
              "openingTime": "10:00",
              "optimalTime": "any",
              "routeSummary": "NH 65",
              "runningTotal": 704.67,
              "transportCost": 100.27,
              "transportMode": "taxi",
              "travelDistance": 6.68
            },
            {
              "name": "Wadakpally Watchtower",
              "rating": 4.1,
              "endTime": "21:41",
              "category": "establishment",
              "duration": 3,
              "mealType": null,
              "waitTime": 0,
              "entryCost": 200,
              "startTime": "18:41",
              "travelTime": 69,
              "closingTime": "18:00",
              "coordinates": [
                17.5609523,
                78.2956445
              ],
              "openingTime": "09:00",
              "optimalTime": "any",
              "routeSummary": "Nehru Outer Ring Rd",
              "runningTotal": 1291.91,
              "transportCost": 771.28,
              "transportMode": "taxi",
              "travelDistance": 51.42
            }
          ],
          "isEmpty": false,
          "summary": {
            "dayCost": 1727.89,
            "endTime": "20:49",
            "timeUsed": 12.82,
            "totalPlaces": 4,
            "timeAvailable": 14,
            "totalDistance": 61.86,
            "transportCost": 927.89,
            "attractionCost": 800,
            "timeUtilization": 91.6
          },
          "dayNumber": 3,
          "mealBreaks": [
            {
              "type": "breakfast",
              "window": "morning",
              "suggestedTime": "08:00-09:00"
            },
            {
              "type": "lunch",
              "window": "afternoon",
              "suggestedTime": "13:00-14:00"
            },
            {
              "type": "dinner",
              "window": "evening",
              "suggestedTime": "19:30-20:30"
            }
          ]
        }
      ],
      "summary": {
        "budget": 12000,
        "totalCost": 3853.84,
        "totalDays": 3,
        "overBudget": false,
        "totalPlaces": 14,
        "totalDistance": 115.88,
        "transportCost": 1723.26,
        "attractionCost": 2800,
        "remainingBudget": 8146.16,
        "budgetUtilizedPct": 32.1
      },
      "validation": {
        "isValid": true,
        "duplicates": [],
        "hasDuplicates": false
      }
    }
    setItinerary(new_itinerary)
  };

  return (
    <View style={styles.container}>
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
