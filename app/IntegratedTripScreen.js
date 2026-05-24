// // screens/IntegratedTripScreen.js
// import { useEffect, useState } from 'react';
// import {
//   ActivityIndicator,
//   FlatList,
//   Modal,
//   ScrollView,
//   StyleSheet,
//   Text,
//   TextInput,
//   TouchableOpacity,
//   View,
// } from 'react-native';
// import { COLORS } from './colors'; // your color file
// import { useInterval } from './hooks/UseInterval';
// import { replanTrip } from './lib/api';
// import PlaceCard from './PlaceCard'; // your reusable card
// import { useTripStore } from './store/TripStore'; // zustand store

// // ────────────────────────────────────────────────────────────────
// // Polling interval (adjust as needed: 30s = 30000, 60s = 60000)
// const POLL_INTERVAL_MS = 60000;

// // Mock chat messages (replace with real state/API integration)
// const initialChatMessages = [
//   { id: '1', text: 'Hi! Need any changes to your plan?', isUser: false },
// ];

// export default function IntegratedTripScreen() {
//   const {
//     current_day,
//     current_time,
//     new_itinerary,
//     previous_itinerary,
//     isLoading,
//     error,
//     event_type,
//     changes,
//     severity,
//     remaining_pois,
//   } = useTripStore();
//   const [viewMode, setViewMode] = useState('today'); // 'today' or 'full'
//   const [chatVisible, setChatVisible] = useState(false);
//   const [chatMessages, setChatMessages] = useState(initialChatMessages);
//   const [chatInput, setChatInput] = useState('');
//   const [previousItinerary, setPreviousItinerary] = useState(null);

//   // Get today's data
//   const today = new_itinerary?.days?.find((d) => d.dayNumber === current_day) || {
//     places: [],
//   };

//   // Current/next place logic
//   const nowMinutes = timeToMinutes(current_time);
//   const currentOrNext = today.places.find(p =>
//     timeToMinutes(p.startTime) <= nowMinutes && timeToMinutes(p.endTime) >= nowMinutes
//   ) || today.places[0] || null;

//   const hasReplan = event_type !== null;
//   const lastReplan = {
//     event_type,
//     changes,
//     severity,
//   };

//   // ── Load scenario ───────────────────────────────────────────────
//   const loadScenario = async (scenarioName) => {
//     try {
//       let scenario;
//       switch (scenarioName) {
//         case 'normal-start':
//           scenario = require('./demo-scenarios/normal-start.json');
//           break;
//         case 'delay-90min':
//           scenario = require('./demo_scenarios/delay90min.json');
//           console.log('Loaded scenario:', scenario);
//           break;
//         case 'rain-heavy':
//           scenario = require('./demo_scenarios/heavy_rain.json');
//           break;
//         // add more cases
//         default:
//           console.warn(`Unknown scenario: ${scenarioName}`);
//           return;
//       }
//       console.log(`Loading scenario: ${scenarioName}`, scenario);
//       setPreviousItinerary(scenario['new_itinerary']);
//       await replanTrip(scenario);
//       console.log(`Scenario ${scenarioName} loaded and replan triggered.`, useTripStore.getState().previous_itinerary);
//       setPreviousItinerary(useTripStore.getState().previous_itinerary);
//     } catch (err) {
//       console.error('Scenario load failed:', err);
//     } finally {
//       useTripStore.getState().setLoading(false);
//     }
//   };

//   // ── Trigger replan function ─────────────────────────────────────
//   const triggerReplan = async () => {
//     console.log('Triggering replan...');
//     try {
//       useTripStore.getState().setLoading(true);
//       await replanTrip(useTripStore.getState());
//       const current = useTripStore.getState().new_itinerary;
//       const previous = useTripStore.getState().previous_itinerary;
//       console.log('Replan successful. Current itinerary:', current, 'Previous itinerary:', previous);
//       if (previous) {
//         setPreviousItinerary(previous);
//       }
//     } catch (err) {
//       console.warn('Replan failed:', err);
//     }
//   };

//   // Poll every X seconds
//   useInterval(triggerReplan, POLL_INTERVAL_MS);

//   // Initial load
//   useEffect(() => {
//     if (!new_itinerary) {
//       triggerReplan();
//     }
//   }, [new_itinerary]);

//   // ── Chat functions ──────────────────────────────────────────────
//   const sendChatMessage = async () => {
//     if (!chatInput.trim()) return;
//     const userMessage = { id: Date.now().toString(), text: chatInput, isUser: true };
//     setChatMessages([...chatMessages, userMessage]);
//     setChatInput('');

//     // Simulate AI response or integrate with real API
//     // For example: if message includes 'skip', trigger replan with skip logic
//     if (chatInput.toLowerCase().includes('skip')) {
//       // Mock: Add AI response and trigger replan
//       const aiResponse = { id: (Date.now() + 1).toString(), text: 'Skipping POI as requested. Replanning...', isUser: false };
//       setChatMessages(prev => [...prev, aiResponse]);
//       await triggerReplan(); // Integrate real skip logic here
//     } else {
//       const aiResponse = { id: (Date.now() + 1).toString(), text: 'Got it! Any more changes?', isUser: false };
//       setChatMessages(prev => [...prev, aiResponse]);
//     }
//   };

//   // ── Render ──────────────────────────────────────────────────────
//   if (isLoading && !new_itinerary) {
//     return (
//       <View style={styles.loadingContainer}>
//         <ActivityIndicator size="large" color={COLORS.primary} />
//         <Text style={styles.loadingText}>Loading your trip...</Text>
//       </View>
//     );
//   }

//   return (
//     <View style={styles.container}>
//       {/* Top App Bar */}
//       <View style={styles.topBar}>
//         <Text style={styles.tripTitle}>Manali Adventure</Text>
//         <Text style={styles.dayInfo}>
//           Day {current_day} of {new_itinerary?.summary?.totalDays || '?'}
//         </Text>
//         <Text style={styles.currentTime}>Current time: {current_time}</Text>
//       </View>

//       {/* View Mode Toggle */}
//       <View style={styles.toggleContainer}>
//         <TouchableOpacity
//           style={[styles.toggleButton, viewMode === 'today' && styles.activeToggle]}
//           onPress={() => setViewMode('today')}
//         >
//           <Text style={[styles.toggleText, viewMode === 'today' && styles.activeToggleText]}>Today</Text>
//         </TouchableOpacity>
//         <TouchableOpacity
//           style={[styles.toggleButton, viewMode === 'full' && styles.activeToggle]}
//           onPress={() => setViewMode('full')}
//         >
//           <Text style={[styles.toggleText, viewMode === 'full' && styles.activeToggleText]}>Full Plan</Text>
//         </TouchableOpacity>
//       </View>

//       {/* Main Content */}
//       <ScrollView style={styles.content}>
//         {/* Replan / Delay Banner */}
//         {hasReplan && (
//           <View style={styles.statusBanner}>
//             <Text style={styles.bannerTitle}>
//               {lastReplan.event_type === 'delay' ? 'Delay Detected' : 'Schedule Updated'}
//             </Text>
//             <Text style={styles.bannerSubtitle}>
//               {lastReplan.severity} • {lastReplan.action?.replace(/_/g, ' ') || 'Adjusted'}
//             </Text>
//             {lastReplan.changes?.reason && (
//               <Text style={styles.reason}>Reason: {lastReplan.changes.reason}</Text>
//             )}
//             {lastReplan.changes?.delay_minutes && (
//               <Text style={styles.reason}>
//                 ≈ {Math.round(lastReplan.changes.delay_minutes)} min delay
//               </Text>
//             )}
//           </View>
//         )}

//         {viewMode === 'today' ? (
//           <>
//             {/* Current / Next */}
//             <View style={styles.section}>
//               <Text style={styles.sectionTitle}>Now / Next</Text>
//               {currentOrNext ? (
//                 <PlaceCard
//                   place={currentOrNext}
//                   isCurrent={true}
//                   wasChanged={
//                     currentOrNext.rescheduled ||
//                     currentOrNext.compressed ||
//                     currentOrNext.pulled_forward
//                   }
//                 />
//               ) : (
//                 <Text style={styles.emptyText}>No activity scheduled right now</Text>
//               )}
//             </View>

//             {/* Today's full schedule */}
//             <View style={styles.section}>
//               <Text style={styles.sectionTitle}>Today – Day {current_day}</Text>
//               {today.places.length > 0 ? (
//                 today.places.map((place) => (
//                   <PlaceCard
//                     key={place.name}
//                     place={place}
//                     isCurrent={place === currentOrNext}
//                     wasChanged={
//                       place.rescheduled || place.compressed || place.pulled_forward
//                     }
//                   />
//                 ))
//               ) : (
//                 <Text style={styles.emptyText}>Nothing planned for today yet</Text>
//               )}
//             </View>
//           </>
//         ) : (
//           <>
//             {/* Full Itinerary */}
//             <View style={styles.header}>
//               <Text style={styles.title}>Full Itinerary</Text>
//               <Text style={styles.summary}>
//                 {new_itinerary.summary.totalDays} days • {new_itinerary.summary.totalPlaces} places
//               </Text>
//             </View>

//             {new_itinerary.days.map((day) => (
//               <View key={day.dayNumber} style={styles.dayContainer}>
//                 <View style={[
//                   styles.dayHeader,
//                   day.dayNumber === current_day && styles.todayHeader
//                 ]}>
//                   <Text style={styles.dayTitle}>
//                     Day {day.dayNumber}
//                     {day.dayNumber === current_day && ' • Today'}
//                   </Text>
//                   <Text style={styles.dayMeta}>
//                     {day.places.length} places • {day.summary?.totalTime || '?'}h
//                   </Text>
//                 </View>

//                 {day.places.map((place) => (
//                   <PlaceCard
//                     key={place.name}
//                     place={place}
//                     isCurrent={day.dayNumber === current_day && place === day.places[0]}
//                     wasChanged={place.rescheduled || place.compressed || place.pulled_forward}
//                   />
//                 ))}
//               </View>
//             ))}
//           </>
//         )}

//         {/* Original vs Final Comparison (if available) */}
//         {previousItinerary && new_itinerary && (
//           <View style={styles.comparisonContainer}>
//             <View style={styles.comparisonHeader}>
//               <Text style={{ flex: 1, textAlign: 'center', fontWeight: 'bold' }}>Before Replan</Text>
//               <View style={styles.divider} />
//               <Text style={{ flex: 1, textAlign: 'center', fontWeight: 'bold' }}>After Replan</Text>
//             </View>

//             <View style={styles.comparisonContent}>
//               {/* Left - Before */}
//               <View style={styles.comparisonSide}>
//                 {previousItinerary.days.map(day => (
//                   <View key={day.dayNumber}>
//                     <Text style={styles.dayLabel}>Day {day.dayNumber}</Text>
//                     {day.places.map(p => (
//                       <Text key={p.name} style={styles.placeText}>
//                         {p.startTime} – {p.name || p.poi_name}
//                       </Text>
//                     ))}
//                   </View>
//                 ))}
//               </View>

//               {/* Divider */}
//               <View style={styles.divider} />

//               {/* Right - After */}
//               <View style={styles.comparisonSide}>
//                 {new_itinerary.days.map(day => (
//                   <View key={day.dayNumber}>
//                     <Text style={styles.dayLabel}>Day {day.dayNumber}</Text>
//                     {day.places.map(p => (
//                       <Text key={p.name} style={styles.placeText}>
//                         {p.startTime} – {p.name}
//                         {(p.rescheduled || p.compressed || p.pulled_forward) && " ★ changed"}
//                       </Text>
//                     ))}
//                   </View>
//                 ))}
//               </View>
//             </View>
//           </View>
//         )}

//         {/* Quick actions */}
//         <View style={styles.actions}>
//           <TouchableOpacity style={styles.button} onPress={triggerReplan}>
//             <Text style={styles.buttonText}>Refresh Plan</Text>
//           </TouchableOpacity>
//           <TouchableOpacity style={[styles.button, styles.secondary]}>
//             <Text style={styles.secondaryText}>Report Issue</Text>
//           </TouchableOpacity>
//         </View>

//         {/* Scenario Buttons */}
//         <View style={styles.scenarioContainer}>
//           <TouchableOpacity
//             style={styles.scenarioButton}
//             onPress={() => loadScenario('normal-start')}
//           >
//             <Text style={styles.buttonText}>Normal Start</Text>
//           </TouchableOpacity>
//           <TouchableOpacity
//             style={[styles.scenarioButton, { backgroundColor: '#FF9500' }]}
//             onPress={() => loadScenario('delay-90min')}
//           >
//             <Text style={styles.buttonText}>90 min Traffic Delay</Text>
//           </TouchableOpacity>
//           <TouchableOpacity
//             style={[styles.scenarioButton, { backgroundColor: '#5856D6' }]}
//             onPress={() => loadScenario('rain-heavy')}
//           >
//             <Text style={styles.buttonText}>Heavy Rain</Text>
//           </TouchableOpacity>
//         </View>

//         {error && (
//           <View style={styles.errorBanner}>
//             <Text style={styles.errorText}>Error: {error}</Text>
//           </View>
//         )}
//       </ScrollView>

//       {/* Floating Chat Button */}
//       <TouchableOpacity style={styles.chatFab} onPress={() => setChatVisible(true)}>
//         <Text style={styles.chatFabText}>💬</Text>
//       </TouchableOpacity>

//       {/* Chat Modal */}
//       <Modal visible={chatVisible} animationType="slide" onRequestClose={() => setChatVisible(false)}>
//         <View style={styles.chatContainer}>
//           <View style={styles.chatHeader}>
//             <Text style={styles.chatTitle}>Replanning Chat</Text>
//             <TouchableOpacity onPress={() => setChatVisible(false)}>
//               <Text style={styles.closeText}>Close</Text>
//             </TouchableOpacity>
//           </View>
//           <FlatList
//             data={chatMessages}
//             keyExtractor={item => item.id}
//             renderItem={({ item }) => (
//               <View style={[styles.messageBubble, item.isUser ? styles.userBubble : styles.aiBubble]}>
//                 <Text style={styles.messageText}>{item.text}</Text>
//               </View>
//             )}
//             style={styles.chatList}
//           />
//           <View style={styles.inputContainer}>
//             <TextInput
//               style={styles.chatInput}
//               value={chatInput}
//               onChangeText={setChatInput}
//               placeholder="Type your message... (e.g., skip POI)"
//             />
//             <TouchableOpacity style={styles.sendButton} onPress={sendChatMessage}>
//               <Text style={styles.sendText}>Send</Text>
//             </TouchableOpacity>
//           </View>
//         </View>
//       </Modal>
//     </View>
//   );
// }

// // ── Helper function ─────────────────────────────────────────────────
// function timeToMinutes(timeStr) {
//   if (!timeStr || typeof timeStr !== 'string') return 0;
//   const [hours, minutes] = timeStr.split(':').map(Number);
//   return (hours || 0) * 60 + (minutes || 0);
// }

// // ── Styles ──────────────────────────────────────────────────────────
// const styles = StyleSheet.create({
//   container: {
//     flex: 1,
//     backgroundColor: COLORS.lightGray,
//   },
//   topBar: {
//     padding: 20,
//     backgroundColor: COLORS.primary,
//     alignItems: 'center',
//   },
//   tripTitle: {
//     color: 'white',
//     fontSize: 22,
//     fontWeight: 'bold',
//   },
//   dayInfo: {
//     color: 'white',
//     fontSize: 16,
//     marginTop: 4,
//   },
//   currentTime: {
//     color: 'rgba(255,255,255,0.9)',
//     fontSize: 15,
//     marginTop: 6,
//   },
//   toggleContainer: {
//     flexDirection: 'row',
//     backgroundColor: '#FFFFFF',
//     borderBottomWidth: 1,
//     borderBottomColor: '#E5E5EA',
//   },
//   toggleButton: {
//     flex: 1,
//     padding: 16,
//     alignItems: 'center',
//   },
//   activeToggle: {
//     borderBottomWidth: 3,
//     borderBottomColor: COLORS.primary,
//   },
//   toggleText: {
//     fontSize: 16,
//     color: COLORS.gray,
//     fontWeight: '600',
//   },
//   activeToggleText: {
//     color: COLORS.primary,
//   },
//   content: {
//     flex: 1,
//   },
//   loadingContainer: {
//     flex: 1,
//     justifyContent: 'center',
//     alignItems: 'center',
//     backgroundColor: COLORS.lightGray,
//   },
//   loadingText: {
//     marginTop: 16,
//     fontSize: 16,
//     color: COLORS.gray,
//   },
//   statusBanner: {
//     backgroundColor: '#FFF3E0',
//     padding: 16,
//     margin: 16,
//     borderRadius: 12,
//     borderLeftWidth: 5,
//     borderLeftColor: COLORS.accent,
//   },
//   bannerTitle: {
//     fontSize: 18,
//     fontWeight: 'bold',
//     color: '#D2691E',
//   },
//   bannerSubtitle: {
//     fontSize: 14,
//     color: '#666',
//     marginTop: 4,
//   },
//   reason: {
//     marginTop: 8,
//     fontSize: 14,
//     color: '#444',
//   },
//   section: {
//     paddingHorizontal: 16,
//     marginBottom: 16,
//   },
//   sectionTitle: {
//     fontSize: 18,
//     fontWeight: '600',
//     marginBottom: 12,
//     color: COLORS.dark,
//   },
//   emptyText: {
//     color: COLORS.gray,
//     fontSize: 16,
//     textAlign: 'center',
//     padding: 20,
//   },
//   header: {
//     padding: 20,
//     backgroundColor: COLORS.primary,
//     alignItems: 'center',
//   },
//   title: {
//     color: 'white',
//     fontSize: 24,
//     fontWeight: 'bold',
//   },
//   summary: {
//     color: 'rgba(255,255,255,0.9)',
//     fontSize: 16,
//     marginTop: 6,
//   },
//   dayContainer: {
//     marginBottom: 16,
//   },
//   dayHeader: {
//     backgroundColor: '#FFFFFF',
//     padding: 16,
//     borderBottomWidth: 1,
//     borderBottomColor: '#E5E5EA',
//   },
//   todayHeader: {
//     backgroundColor: '#E8F4FF',
//   },
//   dayTitle: {
//     fontSize: 20,
//     fontWeight: 'bold',
//     color: COLORS.dark,
//   },
//   dayMeta: {
//     fontSize: 14,
//     color: COLORS.gray,
//     marginTop: 4,
//   },
//   comparisonContainer: {
//     margin: 16,
//     borderWidth: 1,
//     borderColor: '#ddd',
//     borderRadius: 12,
//     overflow: 'hidden',
//   },
//   comparisonHeader: {
//     flexDirection: 'row',
//     backgroundColor: '#f0f0f0',
//     padding: 12,
//   },
//   divider: {
//     width: 1,
//     backgroundColor: '#ddd',
//   },
//   comparisonContent: {
//     flexDirection: 'row',
//   },
//   comparisonSide: {
//     flex: 1,
//     padding: 12,
//   },
//   dayLabel: {
//     fontWeight: '600',
//   },
//   placeText: {
//     fontSize: 13,
//     color: '#555',
//   },
//   actions: {
//     flexDirection: 'row',
//     padding: 16,
//     justifyContent: 'space-between',
//   },
//   button: {
//     flex: 1,
//     backgroundColor: COLORS.primary,
//     paddingVertical: 14,
//     borderRadius: 12,
//     alignItems: 'center',
//     marginHorizontal: 6,
//   },
//   secondary: {
//     backgroundColor: '#E5E5EA',
//   },
//   buttonText: {
//     color: 'white',
//     fontWeight: '600',
//     fontSize: 16,
//   },
//   secondaryText: {
//     color: COLORS.dark,
//     fontWeight: '600',
//     fontSize: 16,
//   },
//   scenarioContainer: {
//     flexDirection: 'row',
//     flexWrap: 'wrap',
//     padding: 16,
//     gap: 12,
//   },
//   scenarioButton: {
//     flex: 1,
//     backgroundColor: COLORS.accent,
//     paddingVertical: 14,
//     borderRadius: 12,
//     alignItems: 'center',
//     marginHorizontal: 6,
//   },
//   errorBanner: {
//     backgroundColor: '#ffebee',
//     padding: 12,
//     margin: 16,
//     borderRadius: 8,
//   },
//   errorText: {
//     color: '#c62828',
//     textAlign: 'center',
//   },
//   chatFab: {
//     position: 'absolute',
//     bottom: 20,
//     right: 20,
//     backgroundColor: COLORS.primary,
//     width: 56,
//     height: 56,
//     borderRadius: 28,
//     justifyContent: 'center',
//     alignItems: 'center',
//     elevation: 4,
//     shadowColor: '#000',
//     shadowOffset: { width: 0, height: 2 },
//     shadowOpacity: 0.25,
//     shadowRadius: 3.84,
//   },
//   chatFabText: {
//     fontSize: 24,
//     color: 'white',
//   },
//   chatContainer: {
//     flex: 1,
//     backgroundColor: '#fff',
//   },
//   chatHeader: {
//     flexDirection: 'row',
//     justifyContent: 'space-between',
//     alignItems: 'center',
//     padding: 16,
//     borderBottomWidth: 1,
//     borderBottomColor: '#eee',
//   },
//   chatTitle: {
//     fontSize: 18,
//     fontWeight: 'bold',
//   },
//   closeText: {
//     fontSize: 16,
//     color: COLORS.primary,
//   },
//   chatList: {
//     flex: 1,
//     padding: 16,
//   },
//   messageBubble: {
//     maxWidth: '80%',
//     padding: 12,
//     borderRadius: 20,
//     marginBottom: 8,
//   },
//   userBubble: {
//     alignSelf: 'flex-end',
//     backgroundColor: COLORS.primary,
//   },
//   aiBubble: {
//     alignSelf: 'flex-start',
//     backgroundColor: '#E5E5EA',
//   },
//   messageText: {
//     color: '#fff',
//   },
//   inputContainer: {
//     flexDirection: 'row',
//     padding: 16,
//     borderTopWidth: 1,
//     borderTopColor: '#eee',
//   },
//   chatInput: {
//     flex: 1,
//     borderWidth: 1,
//     borderColor: '#ddd',
//     borderRadius: 20,
//     padding: 12,
//     marginRight: 8,
//   },
//   sendButton: {
//     justifyContent: 'center',
//     alignItems: 'center',
//     backgroundColor: COLORS.primary,
//     borderRadius: 20,
//     paddingHorizontal: 16,
//   },
//   sendText: {
//     color: 'white',
//     fontWeight: 'bold',
//   },
// });

// screens/IntegratedTripScreen.js
import { useLocalSearchParams } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  Modal,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { COLORS } from './colors'; // your color file
import LiveLocationTracker from './components/LiveLocationTracker';
import { replanTrip, sendReplanMessage } from './lib/api'; // adjust path if needed
import { supabase } from './lib/supabaseClient'; // adjust path if needed
import PlaceCard from './PlaceCard'; // your reusable card
import { useTripStore } from './store/TripStore'; // zustand store


// Polling interval
const POLL_INTERVAL_MS = 60000;

export default function IntegratedTripScreen() {
  const { planId } = useLocalSearchParams();
  const {
    current_day,
    current_time,
    new_itinerary,
    previous_itinerary,
    current_location,
    isLoading,
    error,
    event_type,
    changes,
    severity,
    remaining_pois,
  } = useTripStore();

  const [viewMode, setViewMode] = useState('today'); // 'today' or 'full'
  const [chatVisible, setChatVisible] = useState(false);
  const {
    chatMessages,
    addChatMessage,
    interrupt,
    setInterrupt,
    // ... other needed fields
  } = useTripStore();
  const [chatInput, setChatInput] = useState('');
  const [previousItineraryLocal, setPreviousItineraryLocal] = useState(null);
  const { last_replan_time } = useTripStore();

  const [detectedEvent, setDetectedEvent] = useState(null);

  // Interrupt state (for when agent needs user input)
  // const [interrupt, setInterrupt] = useState(null);
  const [interruptInput, setInterruptInput] = useState('');

  // Ref for auto-scrolling chat
  const flatListRef = useRef(null);

  // Get today's data
  const today = new_itinerary?.days?.find((d) => d.dayNumber === current_day) || {
    places: [],
  };

  // ── Smart Navigator State Machine ──────────────────────────────────
  const [currentLegIndex, setCurrentLegIndex] = useState(0);
  const [hasArrivedCurrentLeg, setHasArrivedCurrentLeg] = useState(false);

  // The active target is solely determined by GPS progression, not time!
  const currentOrNext = today.places.length > 0
    ? today.places[Math.min(currentLegIndex, today.places.length - 1)]
    : null;

  // ── Auto-Replanner Anomaly Watcher ────────────────────────────────
  useEffect(() => {
    if (!currentOrNext || !currentOrNext.startTime || hasArrivedCurrentLeg) return;

    const nowMinutes = timeToMinutes(current_time);
    const scheduledStartMins = timeToMinutes(currentOrNext.startTime);

    // Grace period: If we are 15 minutes late and still haven't arrived, trigger exactly like a traffic delay!
    if (nowMinutes > scheduledStartMins + 15) {
      console.log(`[Auto-Replanner] Detected you are late to ${currentOrNext.name}. Firing backend event...`);

      // Calculate latency duration (how late are we?)
      const delayMins = nowMinutes - scheduledStartMins;

      // Stop the watcher from firing endlessly by pretending we arrived 
      // (or state will reset when re-render happens with new schedule)
      setHasArrivedCurrentLeg(true);

      // Auto-fire the traffic payload to the backend
      simulateEventDetection('traffic', delayMins);
    }
  }, [current_time, currentOrNext, hasArrivedCurrentLeg]);


  const hasReplan = event_type !== null;
  const lastReplan = { event_type, changes, severity };

  useEffect(() => {
    if (!planId) {
      console.log("No planId → probably in demo mode");
      return;
    }

    async function loadSelectedPlan() {
      try {
        // Optional: show loading
        useTripStore.getState().setLoading(true);

        const { data, error } = await supabase
          .from('travel_plans')
          .select('*')
          .eq('id', planId)
          .single();

        if (error) {
          console.error("Failed to load plan:", error.message);
          // Optional: show error banner
          return;
        }

        if (!data) {
          console.warn("Plan not found for id:", planId);
          return;
        }

        // ── This is the critical part ──
        // Put the real plan data into your Zustand store

        const currentItinerary = data.current_itinerary || data.initial_plan || null;
        let defaultLocationName = "Locating...";
        let defaultStartTime = "09:00";
        if (currentItinerary && currentItinerary.days) {
          const dayData = currentItinerary.days.find(d => d.dayNumber === (data.current_day || 1));
          if (dayData && dayData.places && dayData.places.length > 0) {
            defaultLocationName = dayData.places[0].name;
            defaultStartTime = dayData.places[0].startTime;
          }
        }

        useTripStore.setState({
          trip_name: data.trip_name || data.destination || "My Trip",
          new_itinerary: currentItinerary,
          previous_itinerary: data.previous_itinerary || null,
          current_location: {
            name: defaultLocationName,
            lat: 0,
            lon: 0,
          },
          isLoading: false,
          event_type: null,           // reset demo flags
          changes: null,
          severity: null,
          // ... reset other demo-related fields if needed
        });

        console.log("Loaded real plan into store:", data.trip_name);

      } catch (err) {
        console.error("Unexpected error loading plan:", err);
        useTripStore.getState().setLoading(false);
      }
    }

    loadSelectedPlan();

    // Optional cleanup (rarely needed here)
    return () => {
      // maybe reset store to demo/default state if desired
    };
  }, [planId]);
  // ── Chat helpers ────────────────────────────────────────────────
  // const addChatMessage = (msg) => {
  //   setChatMessages((prev) => [
  //     ...prev,
  //     { ...msg, id: Date.now().toString() },
  //   ]);
  // };

  const sendChatMessage = async () => {
    if (!chatInput.trim()) return;

    const userText = chatInput.trim();
    const userMsg = { text: chatInput, isUser: true };
    // addChatMessage(userMsg);
    // Instead of local setChatMessages
    addChatMessage({ text: chatInput, isUser: true });
    setChatInput('');

    // Simulate or call real API
    // For demo: simple keyword-based response
    await sendReplanMessage(userText);

    // Auto-scroll
    setTimeout(() => flatListRef.current?.scrollToEnd({ animated: true }), 100);
  };

  const handleUserChoice = (choice) => {
    addChatMessage({ text: `I chose: ${choice}`, isUser: true });
    sendReplanMessage("", choice);   // ← real backend call
    setInterrupt(null);
  };

  const handleInterruptSend = () => {
    if (!interruptInput.trim()) return;
    addChatMessage({ text: interruptInput, isUser: true });
    sendReplanMessage("", interruptInput);  // ← real backend call
    setInterruptInput('');
    setInterrupt(null);
  };

  const simulateEventDetection = async (type, dynamicDelayMins = null) => {
    // Step 1: Show "detecting..." 
    setDetectedEvent({ type, status: 'detecting' });
    await new Promise(r => setTimeout(r, 2000));

    // Step 2: Show "event found"
    setDetectedEvent({ type, status: 'found' });
    await new Promise(r => setTimeout(r, 1500));

    // Step 3: Show "replanning..."
    setDetectedEvent({ type, status: 'replanning' });
    useTripStore.getState().setLoading(true);

    // Step 4: Inject event and trigger replan
    // const eventPayload =
    //   type === 'weather'
    //     ? {
    //       "event_type": "weather_change",
    //       "severity": "high",
    //       "action": "weather_swap_outdoor_indoor",
    //       "changes": {
    //         "reason": "Heavy rain detected in Manali area"
    //       },
    //       "current_location": {
    //         "name": "Manali Mall Road",
    //         "lat": 17.42,
    //         "lon": 77.15
    //       },
    //       "weather_check_result":
    //       {
    //         "lat": 17.42,
    //         "lon": 78.45,
    //         "radius_km": 5,
    //         "start_time": "10:00",
    //         "end_time": "18:00",
    //         "severity": "heavy_rain"
    //       },
    //       "current_time": "10:00"
    //     }
    //     : {
    //       "event_type": "delay",
    //       "event_data": {
    //         "delay_minutes": 90,
    //         "reason": "Heavy traffic"
    //       },
    //       "traffic_check_result": {
    //         "traffic_condition": "severe",
    //         "delay_minutes": 75,
    //         "normal_duration_minutes": 25,
    //         "traffic_duration_minutes": 100
    //       }
    //     };

    const eventPayload =
      type === 'weather'
        ? {
          "event_type": "weather_change",
          "severity": "high",
          "action": "weather_swap_outdoor_indoor",
          "changes": {
            "reason": "Unexpected pop-up thunderstorm specifically over NTR Amusement Park"
          },
          "weather_check_result": {
            "radius_km": 1, // Reduced to 1km so it doesn't flag other outdoor POIs
            "start_time": "13:00", // Start right as you get to NTR
            "end_time": "14:00",   // Stop raining before the next place
            "severity": "heavy_rain"
          },
          "current_time": "13:02" // Trigger this 5 mins before arrival
        }

        : {
          "event_type": "delay",
          "event_data": {
            "delay_minutes": dynamicDelayMins || 30, // Use the real anomaly delay if provided
            "reason": "Traffic / Delayed Arrival"
          },
          "traffic_check_result": {
            "traffic_condition": "heavy",
            "delay_minutes": dynamicDelayMins || 30,
            "normal_duration_minutes": 8,
            "traffic_duration_minutes": 8 + (dynamicDelayMins || 30)
          }
        };

    // useTripStore.setState((state) => ({ ...state, ...eventPayload }));
    // console.log("State after event injection:", useTripStore.getState());
    // await replanTrip(useTripStore.getState());

    // // Step 5: Done
    // setDetectedEvent({ type, status: 'done' });
    // setTimeout(() => setDetectedEvent(null), 3000);

    // Inject into store
    useTripStore.setState((state) => ({ ...state, ...eventPayload }));

    setChatVisible(true);           // ← always open chat for disruptions during testing
    setDetectedEvent({ type, status: 'analyzing' });

    // Let chat agent handle everything
    // await sendReplanMessage(
    //   `Detected ${type} issue. ` +
    //   `Please analyze current conditions, run coordinator if needed, ` +
    //   `and if any POI is affected propose alternatives and ask for confirmation.`,
    //   null
    // );

    await sendReplanMessage(
      null, null
    );
  };

  // ── Load scenario ───────────────────────────────────────────────
  // const loadScenario = async (scenarioName) => {
  //   try {
  //     let scenario;
  //     switch (scenarioName) {
  //       case 'normal-start':
  //         scenario = require('./demo-scenarios/normal-start.json');
  //         break;
  //       case 'delay-90min':
  //         scenario = require('./demo_scenarios/delay90min.json');
  //         break;
  //       case 'rain-heavy':
  //         scenario = require('./demo_scenarios/heavy_rain.json');
  //         break;
  //       default:
  //         console.warn(`Unknown scenario: ${scenarioName}`);
  //         return;
  //     }
  //     setPreviousItineraryLocal(scenario['new_itinerary'] || null);
  //     useTripStore.setState(scenario)
  //     console.log(scenario)
  //     await replanTrip(scenario);
  //     setPreviousItineraryLocal(useTripStore.getState().previous_itinerary);

  //     const currentState = useTripStore.getState();
  //     await replanTrip(useTripStore.getState());
  //   } catch (err) {
  //     console.error('Scenario load failed:', err);
  //   } finally {
  //     useTripStore.getState().setLoading(false);
  //   }
  // };

  const loadScenario = async (scenarioName) => {
    try {
      let scenario;
      switch (scenarioName) {
        case 'normal-start':
          scenario = require('./demo-scenarios/normal-start.json');
          break;
        case 'delay-90min':
          scenario = require('./demo_scenarios/delay90min.json');
          break;
        case 'rain-heavy':
          scenario = require('./demo_scenarios/heavy_rain.json');
          break;
        default:
          console.warn(`Unknown scenario: ${scenarioName}`);
          return;
      }

      // Snapshot the current real itinerary as "before"
      const currentItinerary = useTripStore.getState().new_itinerary;
      setPreviousItineraryLocal(currentItinerary);

      // Only inject event fields, preserve everything else from DB
      useTripStore.setState((state) => ({
        ...state,
        event_type: scenario.event_type,
        event_data: scenario.event_data,
        severity: scenario.severity ?? null,
        action: scenario.action ?? null,
      }));

      // Pass current store state (with real itinerary + new event) to replan
      await replanTrip(useTripStore.getState());

      setPreviousItineraryLocal(useTripStore.getState().previous_itinerary);
    } catch (err) {
      console.error('Scenario load failed:', err);
    } finally {
      useTripStore.getState().setLoading(false);
    }
  };

  // ── Trigger replan ──────────────────────────────────────────────
  const triggerReplan = async () => {
    try {
      useTripStore.getState().setLoading(true);
      await replanTrip(useTripStore.getState());
      const current = useTripStore.getState().new_itinerary;
      const previous = useTripStore.getState().previous_itinerary;
      if (previous) setPreviousItineraryLocal(previous);
    } catch (err) {
      console.warn('Replan failed:', err);
    }
  };

  // useInterval(triggerReplan, POLL_INTERVAL_MS);

  // 1. VIRTUAL CLOCK - Make time tick automatically so it feels real!
  useEffect(() => {
    // This adds 1 virtual minute. 
    // Set to 60000ms (1 min) for real-time tracking, or 2000ms (2 sec) for a fast-forward demo!
    const TICK_SPEED_MS = 6000;
    const virtualTick = setInterval(() => {
      useTripStore.setState((state) => {
        if (!state.current_time) return state;
        let [h, m] = state.current_time.split(':').map(Number);
        m += 1;
        if (m >= 60) {
          m -= 60;
          h = (h + 1) % 24;
        }
        return {
          ...state,
          current_time: `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`
        };
      });
    }, TICK_SPEED_MS);
    return () => clearInterval(virtualTick);
  }, []);

  // Pin location to the current/next place based on real device clock (demo-friendly)
  // useEffect(() => {
  //   if (!today?.places?.length) return;

  //   // Use real device clock to find which place is current/upcoming
  //   const now = new Date();
  //   const realTimeStr = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  //   const nowMins = timeToMinutes(realTimeStr);

  //   // Find the place that is currently active or the next upcoming one
  //   const activePlace =
  //     today.places.find(
  //       (p) => timeToMinutes(p.startTime) <= nowMins && timeToMinutes(p.endTime) >= nowMins
  //     ) ||
  //     today.places.find((p) => timeToMinutes(p.startTime) > nowMins) ||
  //     today.places[0];

  //   if (activePlace) {
  //     useTripStore.setState((state) => ({
  //       ...state,
  //       current_location: {
  //         name: activePlace.name,
  //         lat: activePlace.lat ?? 32.2432,
  //         lon: activePlace.lon ?? 77.1892,
  //       },
  //       // Keep current_time as real clock so Now/Next works correctly
  //       current_time: realTimeStr,
  //     }));
  //   }
  // }, [today?.places]);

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
    <View style={styles.container}>
      {/* Top App Bar */}
      <View style={styles.topBar}>
        <Text style={styles.tripTitle}>{useTripStore.getState().trip_name || 'My Trip'}</Text>
        <Text style={styles.dayInfo}>
          Day {current_day} of {new_itinerary?.summary?.totalDays ?? '?'}
        </Text>
        <Text style={styles.currentTime}>Current time: {current_time}</Text>
      </View>

      {/* Live Location, Geofencing, and Telemetry Progress Bar */}
      <LiveLocationTracker
        nextPoiName={currentOrNext?.name}
        tripId={planId}
        places={today.places}
        currentLegIndex={currentLegIndex}
        onArrive={() => setHasArrivedCurrentLeg(true)}
        onLegTransition={(newIndex) => {
          setCurrentLegIndex(newIndex);
          setHasArrivedCurrentLeg(false);
          console.log(`[State Machine] Transit to Leg Index ${newIndex}`);
        }}
      />

      {/* View Mode Toggle */}
      <View style={styles.toggleContainer}>
        <TouchableOpacity
          style={[styles.toggleButton, viewMode === 'today' && styles.activeToggle]}
          onPress={() => setViewMode('today')}
        >
          <Text style={[styles.toggleText, viewMode === 'today' && styles.activeToggleText]}>
            Today
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.toggleButton, viewMode === 'full' && styles.activeToggle]}
          onPress={() => setViewMode('full')}
        >
          <Text style={[styles.toggleText, viewMode === 'full' && styles.activeToggleText]}>
            Full Plan
          </Text>
        </TouchableOpacity>
      </View>

      {/* Main Content */}
      <ScrollView style={styles.content}>
        {detectedEvent && (
          <View style={[styles.detectionBanner,
          detectedEvent.status === 'found' && styles.detectionFound,
          detectedEvent.status === 'replanning' && styles.detectionReplanning,
          detectedEvent.status === 'done' && styles.detectionDone,
          ]}>
            <ActivityIndicator
              size="small"
              color="white"
              style={{ marginRight: 8 }}
              animating={detectedEvent.status !== 'done'}
            />
            <Text style={styles.detectionText}>
              {detectedEvent.status === 'detecting' && `🔍 Scanning for ${detectedEvent.type} events...`}
              {detectedEvent.status === 'found' && `⚠️ ${detectedEvent.type === 'weather' ? 'Heavy rain' : 'Traffic delay'} detected near your route!`}
              {detectedEvent.status === 'replanning' && `🔄 Replanning your itinerary...`}
              {detectedEvent.status === 'done' && `✅ Itinerary updated successfully`}
            </Text>
          </View>
        )}
        {/* Replan Banner */}
        {hasReplan && (
          <View style={styles.statusBanner}>
            {last_replan_time && (
              <Text style={styles.bannerSubtitle}>Last updated at {last_replan_time}</Text>
            )}
            <Text style={styles.bannerTitle}>
              {lastReplan.event_type === 'delay' ? 'Delay Detected' : 'Schedule Updated'}
            </Text>
            <Text style={styles.bannerSubtitle}>
              {lastReplan.severity} • {lastReplan.action?.replace(/_/g, ' ') || 'Adjusted'}
            </Text>
            {lastReplan.changes?.reason && (
              <Text style={styles.reason}>Reason: {lastReplan.changes.reason}</Text>
            )}
          </View>
        )}

        {/* View content */}
        {viewMode === 'today' ? (
          <>
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Now / Next</Text>
              {currentOrNext ? (
                <PlaceCard
                  place={currentOrNext}
                  isCurrent={true}
                  wasChanged={
                    currentOrNext.rescheduled ||
                    currentOrNext.compressed ||
                    currentOrNext.pulled_forward
                  }
                />
              ) : (
                <Text style={styles.emptyText}>No activity right now</Text>
              )}
            </View>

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
                <Text style={styles.emptyText}>Nothing planned for today</Text>
              )}
            </View>
          </>
        ) : (
          <>
            <View style={styles.header}>
              <Text style={styles.title}>Full Itinerary</Text>
              <Text style={styles.summary}>
                {new_itinerary?.summary?.totalDays ?? 0} days •{' '}
                {new_itinerary?.summary?.totalPlaces ?? 0} places
              </Text>
            </View>

            {new_itinerary?.days?.map((day) => (
              <View key={day.dayNumber} style={styles.dayContainer}>
                <View
                  style={[
                    styles.dayHeader,
                    day.dayNumber === current_day && styles.todayHeader,
                  ]}
                >
                  <Text style={styles.dayTitle}>
                    Day {day.dayNumber}
                    {day.dayNumber === current_day && ' • Today'}
                  </Text>
                  <Text style={styles.dayMeta}>
                    {day.places.length} places • {day.summary?.totalTime ?? '?'}h
                  </Text>
                </View>

                {day.places.map((place) => (
                  <PlaceCard
                    key={place.name}
                    place={place}
                    isCurrent={day.dayNumber === current_day && place === day.places[0]}
                    wasChanged={place.rescheduled || place.compressed || place.pulled_forward}
                  />
                ))}
              </View>
            ))}
          </>
        )}

        {/* Original vs Final Comparison */}
        {previousItineraryLocal && new_itinerary && (
          <View style={styles.comparisonContainer}>
            <View style={styles.comparisonHeader}>
              <Text style={{ flex: 1, textAlign: 'center', fontWeight: 'bold' }}>
                Before Replan
              </Text>
              <View style={styles.divider} />
              <Text style={{ flex: 1, textAlign: 'center', fontWeight: 'bold' }}>
                After Replan
              </Text>
            </View>

            <View style={styles.comparisonContent}>
              <View style={styles.comparisonSide}>
                {previousItineraryLocal.days?.map((day) => (
                  <View key={day.dayNumber}>
                    <Text style={styles.dayLabel}>Day {day.dayNumber}</Text>
                    {day.places.map((p) => (
                      <Text key={p.name} style={styles.placeText}>
                        {p.startTime} – {p.name || p.poi_name}
                      </Text>
                    ))}
                  </View>
                ))}
              </View>

              <View style={styles.divider} />

              <View style={styles.comparisonSide}>
                {new_itinerary.days?.map((day) => (
                  <View key={day.dayNumber}>
                    <Text style={styles.dayLabel}>Day {day.dayNumber}</Text>
                    {day.places.map((p) => (
                      <Text key={p.name} style={styles.placeText}>
                        {p.startTime} – {p.name}
                        {(p.rescheduled || p.compressed || p.pulled_forward) && ' ★ changed'}
                      </Text>
                    ))}
                  </View>
                ))}
              </View>
            </View>
          </View>
        )}

        {/* Quick actions & scenarios */}
        <View style={styles.actions}>
          <TouchableOpacity style={styles.button} onPress={triggerReplan}>
            <Text style={styles.buttonText}>Refresh Plan</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.button, styles.secondary]}
            onPress={() => useTripStore.setState({ current_time: "09:50" })}
          >
            <Text style={styles.secondaryText}>Reset to 09:50</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.scenarioContainer}>
          <TouchableOpacity
            style={[styles.scenarioButton, { backgroundColor: '#1565c0' }]}
            onPress={() => simulateEventDetection('weather')}
          >
            <Text style={styles.buttonText}>🌧️ Simulate Rain</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[styles.scenarioButton, { backgroundColor: '#e65100' }]}
            onPress={() => simulateEventDetection('traffic')}
          >
            <Text style={styles.buttonText}>🚗 Simulate Delay</Text>
          </TouchableOpacity>
        </View>

        {error && (
          <View style={styles.errorBanner}>
            <Text style={styles.errorText}>Error: {error}</Text>
          </View>
        )}
      </ScrollView>

      {/* Floating Chat Button */}
      <TouchableOpacity style={styles.chatFab} onPress={() => setChatVisible(true)}>
        <Text style={styles.chatFabText}>💬</Text>
      </TouchableOpacity>

      {/* Chat Modal */}
      <Modal visible={chatVisible} animationType="slide" onRequestClose={() => setChatVisible(false)}>
        <View style={styles.chatContainer}>
          {/* Header */}
          <View style={styles.chatHeader}>
            <Text style={styles.chatTitle}>Replanning Chat</Text>
            <TouchableOpacity onPress={() => setChatVisible(false)}>
              <Text style={styles.closeText}>Close</Text>
            </TouchableOpacity>
          </View>

          {/* Messages */}
          <FlatList
            ref={flatListRef}
            data={chatMessages}
            keyExtractor={(item) => item.id}
            renderItem={({ item }) => (
              <View style={[styles.messageBubble, item.isUser ? styles.userBubble : styles.aiBubble]}>
                <Text style={[styles.messageText, { color: item.isUser ? '#fff' : '#000' }]}>{item.text}</Text>
              </View>
            )}
            style={styles.chatList}
            onContentSizeChange={() => flatListRef.current?.scrollToEnd({ animated: true })}
            onLayout={() => flatListRef.current?.scrollToEnd({ animated: true })}
          />

          {/* Interrupt UI (appears when agent needs input) */}
          {interrupt && (
            <View style={styles.interruptContainer}>
              <Text style={styles.interruptQuestion}>
                {interrupt.question || 'Please provide your decision'}
              </Text>

              {interrupt.choices?.length > 0 && (
                <View style={styles.choicesContainer}>
                  {interrupt.choices.map((choice, idx) => (
                    <TouchableOpacity
                      key={idx}
                      style={styles.choiceButton}
                      onPress={() => handleUserChoice(choice)}
                    >
                      <Text style={styles.choiceText}>{choice}</Text>
                    </TouchableOpacity>
                  ))}
                </View>
              )}

              {interrupt.allow_free_text !== false && (
                <View style={styles.interruptInputRow}>
                  <TextInput
                    style={styles.interruptInput}
                    placeholder="Type your answer..."
                    value={interruptInput}
                    onChangeText={setInterruptInput}
                    multiline
                  />
                  <TouchableOpacity style={styles.interruptSendButton} onPress={handleInterruptSend}>
                    <Text style={styles.interruptSendText}>Send</Text>
                  </TouchableOpacity>
                </View>
              )}

              <Text style={styles.interruptNote}>
                Agent is waiting for your input...
              </Text>
            </View>
          )}

          {/* Normal input – hidden during interrupt */}
          {!interrupt && (
            <View style={styles.inputContainer}>
              <TextInput
                style={styles.chatInput}
                value={chatInput}
                onChangeText={setChatInput}
                placeholder="Type your message... (e.g., skip POI)"
              />
              <TouchableOpacity style={styles.sendButton} onPress={sendChatMessage}>
                <Text style={styles.sendText}>Send</Text>
              </TouchableOpacity>
            </View>
          )}
        </View>
      </Modal>
    </View>
  );
}

// Helper
function timeToMinutes(timeStr) {
  if (!timeStr || typeof timeStr !== 'string') return 0;
  const [h, m] = timeStr.split(':').map(Number);
  return (h || 0) * 60 + (m || 0);
}

// ── Styles ──────────────────────────────────────────────────────────
const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.lightGray },
  topBar: { padding: 20, backgroundColor: COLORS.primary, alignItems: 'center' },
  tripTitle: { color: 'white', fontSize: 22, fontWeight: 'bold' },
  dayInfo: { color: 'white', fontSize: 16, marginTop: 4 },
  currentTime: { color: 'rgba(255,255,255,0.9)', fontSize: 15, marginTop: 6 },

  toggleContainer: {
    flexDirection: 'row',
    backgroundColor: '#FFFFFF',
    borderBottomWidth: 1,
    borderBottomColor: '#E5E5EA',
  },
  toggleButton: { flex: 1, padding: 16, alignItems: 'center' },
  activeToggle: { borderBottomWidth: 3, borderBottomColor: COLORS.primary },
  toggleText: { fontSize: 16, color: COLORS.gray, fontWeight: '600' },
  activeToggleText: { color: COLORS.primary },

  content: { flex: 1 },

  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: COLORS.lightGray,
  },
  loadingText: { marginTop: 16, fontSize: 16, color: COLORS.gray },

  statusBanner: {
    backgroundColor: '#FFF3E0',
    padding: 16,
    margin: 16,
    borderRadius: 12,
    borderLeftWidth: 5,
    borderLeftColor: COLORS.accent,
  },
  bannerTitle: { fontSize: 18, fontWeight: 'bold', color: '#D2691E' },
  bannerSubtitle: { fontSize: 14, color: '#666', marginTop: 4 },
  reason: { marginTop: 8, fontSize: 14, color: '#444' },

  section: { paddingHorizontal: 16, marginBottom: 16 },
  sectionTitle: { fontSize: 18, fontWeight: '600', marginBottom: 12, color: COLORS.dark },
  emptyText: { color: COLORS.gray, fontSize: 16, textAlign: 'center', padding: 20 },

  header: { padding: 20, backgroundColor: COLORS.primary, alignItems: 'center' },
  title: { color: 'white', fontSize: 24, fontWeight: 'bold' },
  summary: { color: 'rgba(255,255,255,0.9)', fontSize: 16, marginTop: 6 },

  dayContainer: { marginBottom: 16 },
  dayHeader: {
    backgroundColor: '#FFFFFF',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#E5E5EA',
  },
  todayHeader: { backgroundColor: '#E8F4FF' },
  dayTitle: { fontSize: 20, fontWeight: 'bold', color: COLORS.dark },
  dayMeta: { fontSize: 14, color: COLORS.gray, marginTop: 4 },

  comparisonContainer: {
    margin: 16,
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 12,
    overflow: 'hidden',
  },
  comparisonHeader: { flexDirection: 'row', backgroundColor: '#f0f0f0', padding: 12 },
  divider: { width: 1, backgroundColor: '#ddd' },
  comparisonContent: { flexDirection: 'row' },
  comparisonSide: { flex: 1, padding: 12 },
  dayLabel: { fontWeight: '600' },
  placeText: { fontSize: 13, color: '#555' },

  actions: { flexDirection: 'row', padding: 16, justifyContent: 'space-between' },
  button: {
    flex: 1,
    backgroundColor: COLORS.primary,
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
    marginHorizontal: 6,
  },
  secondary: { backgroundColor: '#E5E5EA' },
  buttonText: { color: 'white', fontWeight: '600', fontSize: 16 },
  secondaryText: { color: COLORS.dark, fontWeight: '600', fontSize: 16 },

  scenarioContainer: { flexDirection: 'row', flexWrap: 'wrap', padding: 16, gap: 12 },
  scenarioButton: {
    flex: 1,
    backgroundColor: COLORS.accent,
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
    marginHorizontal: 6,
  },

  errorBanner: { backgroundColor: '#ffebee', padding: 12, margin: 16, borderRadius: 8 },
  errorText: { color: '#c62828', textAlign: 'center' },

  chatFab: {
    position: 'absolute',
    bottom: 20,
    right: 20,
    backgroundColor: COLORS.primary,
    width: 56,
    height: 56,
    borderRadius: 28,
    justifyContent: 'center',
    alignItems: 'center',
    elevation: 4,
  },
  chatFabText: { fontSize: 24, color: 'white' },

  chatContainer: { flex: 1, backgroundColor: '#fff' },
  chatHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#eee',
  },
  chatTitle: { fontSize: 18, fontWeight: 'bold' },
  closeText: { fontSize: 16, color: COLORS.primary },

  chatList: { flex: 1, padding: 16 },

  messageBubble: {
    maxWidth: '80%',
    padding: 12,
    borderRadius: 20,
    marginBottom: 8,
  },
  userBubble: { alignSelf: 'flex-end', backgroundColor: COLORS.primary },
  aiBubble: { alignSelf: 'flex-start', backgroundColor: '#E5E5EA' },
  messageText: { color: '#fff' },

  inputContainer: {
    flexDirection: 'row',
    padding: 16,
    borderTopWidth: 1,
    borderTopColor: '#eee',
  },
  chatInput: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 20,
    padding: 12,
    marginRight: 8,
  },
  sendButton: {
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: COLORS.primary,
    borderRadius: 20,
    paddingHorizontal: 16,
  },
  sendText: { color: 'white', fontWeight: 'bold' },

  interruptContainer: {
    backgroundColor: '#f0f8ff',
    padding: 16,
    borderTopWidth: 1,
    borderTopColor: '#ddd',
  },
  interruptQuestion: {
    fontSize: 16,
    fontWeight: '600',
    marginBottom: 12,
    color: '#333',
  },
  choicesContainer: { marginBottom: 16, gap: 8 },
  choiceButton: {
    backgroundColor: '#e3f2fd',
    padding: 12,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#90caf9',
  },
  choiceText: { color: '#1976d2', fontWeight: '500' },
  interruptInputRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 8,
  },
  interruptInput: {
    flex: 1,
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 8,
    padding: 10,
    marginRight: 8,
    minHeight: 40,
  },
  interruptSendButton: {
    backgroundColor: '#1976d2',
    paddingVertical: 12,
    paddingHorizontal: 20,
    borderRadius: 8,
  },
  interruptSendText: { color: 'white', fontWeight: 'bold' },
  interruptNote: {
    fontSize: 12,
    color: '#777',
    marginTop: 8,
    fontStyle: 'italic',
    textAlign: 'center',
  },
  trackingBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#e8f5e9',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: '#c8e6c9',
  },
  trackingDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: '#4caf50',
    marginRight: 8,
  },
  trackingText: {
    fontSize: 13,
    color: '#2e7d32',
    fontWeight: '500',
  },
});