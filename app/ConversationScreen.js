// import { Ionicons } from '@expo/vector-icons';
// import { useCallback, useEffect, useState } from 'react';
// import {
//   KeyboardAvoidingView,
//   Platform,
//   SafeAreaView,
//   StyleSheet,
//   View,
// } from 'react-native';
// import { Bubble, GiftedChat, InputToolbar, Send } from 'react-native-gifted-chat';

// import ItineraryList from './components/ItineraryList'; // ← adjust path to match your folder structure

// const ConversationScreen = () => {
//   const [messages, setMessages] = useState([]);
//   const [isTyping, setIsTyping] = useState(false);
//   const [lastItinerary, setLastItinerary] = useState(null);

//   // Initial welcome message
//   useEffect(() => {
//     setMessages([
//       {
//         _id: 1,
//         text: "Hi! I'm your travel assistant. Where would you like to go? Tell me your preferences, dates, budget, etc.",
//         createdAt: new Date(),
//         user: {
//           _id: 2,
//           name: 'TravelBot',
//           avatar: 'https://via.placeholder.com/150/007AFF/FFFFFF?text=Travel',
//         },
//       },
//     ]);
//   }, []);

//   const onSend = useCallback(async (newMessages = []) => {
//     const userMessage = newMessages[0];

//     // Add user message immediately
//     setMessages((previousMessages) => GiftedChat.append(previousMessages, newMessages));
//     // Inside onSend, after setMessages(...)
//     // setMessages((prev) => {
//     //   console.log('Messages after update:', prev);
//     //   return GiftedChat.append(prev, newMessages);
//     // });

//     // // Also log when receiving
//     // setMessages((prev) => {
//     //   console.log('Adding assistant message:', assistantMessage);
//     //   return GiftedChat.append(prev, [assistantMessage]);
//     // });
//     setIsTyping(true);

//     try {
//       const response = await fetch('http://localhost:5000/send_message', {
//         method: 'POST',
//         headers: { 'Content-Type': 'application/json' },
//         body: JSON.stringify({
//           message: userMessage.text,
//           thread_id: 'your-conversation-thread-iddd', // ← ideally store & reuse real thread_id
//         }),
//       });

//       if (!response.ok) throw new Error('Network response was not ok');

//       const data = await response.json();

//       // Prepare assistant response
//       const assistantText = data.message || 'Let me think about that...';

//       const assistantMessage = {
//         _id: Date.now(),
//         text: assistantText,
//         createdAt: new Date(),
//         user: {
//           _id: 2,
//           name: 'TravelBot',
//         },
//       };

//       // Check for itinerary in the state
//       const currentItinerary = data?.state?.itinerary || data?.itinerary;

//       // First append the text response
//       setMessages((prev) => GiftedChat.append(prev, [assistantMessage]));

//       // Then append itinerary if it exists
//       if (currentItinerary && typeof currentItinerary === 'object' && Object.keys(currentItinerary).length > 0 &&  JSON.stringify(currentItinerary) !== JSON.stringify(lastItinerary)) {
//         console.log("Appending itinerary to chat:", currentItinerary);
//         const itineraryMsg = {
//           _id: `itinerary-${Date.now()}`,
//           createdAt: new Date(),
//           text: "Here's your planned itinerary! ✈️",
//           user: { _id: 2, name: 'TravelBot' },
//           type: 'itinerary',
//           itineraryData: currentItinerary,
//         };
//         setMessages((prev) => GiftedChat.append(prev, [itineraryMsg]));
//         setLastItinerary(currentItinerary);
//       }
//     } catch (error) {
//       console.error('API Error:', error);
//       const errorMsg = {
//         _id: Date.now() + 1,
//         text: 'Sorry, something went wrong. Please try again.',
//         createdAt: new Date(),
//         user: { _id: 2 },
//       };
//       setMessages((prev) => GiftedChat.append(prev, [errorMsg]));
//     } finally {
//       setIsTyping(false);
//     }
//   }, []);

//   // ── Custom rendering for itinerary messages ────────────────────────────────
//   const renderMessage = useCallback((props) => {
//     const { currentMessage } = props;

//     if (currentMessage.type === 'itinerary') {
//       return (
//         <View style={{ paddingHorizontal: 8, paddingBottom: 24 }}>
//           <Bubble
//             {...props}
//             wrapperStyle={{
//               left: { backgroundColor: '#e8f5e9', maxWidth: '82%' },
//             }}
//           />
//           <ItineraryList itinerary={currentMessage.itineraryData} />
//         </View>
//       );
//     }

//     // ← Important: Render normal text messages using Bubble
//     return <Bubble {...props} />;
//   }, []);

//   const renderBubble = (props) => (
//     <Bubble
//       {...props}
//       wrapperStyle={{
//         left: { backgroundColor: '#f0f9ff' },
//         right: { backgroundColor: '#007AFF' },
//       }}
//       textStyle={{
//         left: { color: '#000' },
//         right: { color: '#fff' },
//       }}
//     />
//   );

//   const renderInputToolbar = (props) => (
//     <InputToolbar
//       {...props}
//       containerStyle={{
//         backgroundColor: '#fff',
//         borderTopWidth: 1,
//         borderTopColor: '#e0e0e0',
//         paddingHorizontal: 8,
//       }}
//     />
//   );

//   const renderSend = (props) => (
//     <Send {...props}>
//       <View style={{ marginBottom: 10, marginRight: 10 }}>
//         <Ionicons name="send" size={28} color="#007AFF" />
//       </View>
//     </Send>
//   );

//   return (
//     <SafeAreaView style={styles.container}>
//       <KeyboardAvoidingView
//         style={styles.container}
//         behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
//         keyboardVerticalOffset={Platform.OS === 'ios' ? 90 : 0}
//       >
//         <GiftedChat
//           messages={messages}
//           onSend={onSend}
//           user={{ _id: 1 }}
//           isTyping={isTyping}
//           renderMessage={renderMessage}          // ← important!
//           renderBubble={renderBubble}
//           renderInputToolbar={renderInputToolbar}
//           renderSend={renderSend}
//           placeholder="Type your travel details..."
//           alwaysShowSend
//           scrollToBottom
//         />
//       </KeyboardAvoidingView>
//     </SafeAreaView>
//   );
// };

// const styles = StyleSheet.create({
//   container: {
//     flex: 1,
//     backgroundColor: '#fff',
//   },
// });

// export default ConversationScreen;

import { Ionicons } from '@expo/vector-icons';
import { useLocalSearchParams } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  SafeAreaView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View
} from 'react-native';
import { Bubble, GiftedChat, InputToolbar, Send } from 'react-native-gifted-chat';
import ItineraryList from './components/ItineraryList';
import { API_BASE_URL } from './config/config';
import { triggerFeedbackLearning } from './lib/api';
import { supabase } from './lib/supabaseClient';

const ConversationScreen = () => {
  const { planId, userId } = useLocalSearchParams();
  console.log("planId", planId);
  console.log("userId", userId);
  const [messages, setMessages] = useState([]);
  const [isTyping, setIsTyping] = useState(false);
  const [lastItinerary, setLastItinerary] = useState(null);
  const threadIdRef = useRef('initial-thread-' + Date.now()); // persistent across renders
  const tripIdRef = useRef(null); // tracks the real trip_id from the trips table (NOT planId)
  //const API_BASE_URL = 'http://localhost:5000'; // ← ideally import from config

  // Initial welcome message or loaded plan
  useEffect(() => {
    const initChat = async () => {
      // If continuing an existing plan, fetch it and place it into the chat messages
      if (planId) {
        try {
          const { data, error } = await supabase
            .from('travel_plans')
            .select('*')
            .eq('id', planId)
            .single();

          if (data && data.initial_plan) {
            // data.trip_id is the foreign key into the trips table — use it for all backend calls
            if (data.trip_id) {
              tripIdRef.current = data.trip_id;
              console.log('Loaded plan, set tripIdRef to:', data.trip_id);
            }
            const itineraryMsg = {
              _id: `itinerary-loaded-${Date.now()}`,
              createdAt: new Date(data.created_at || Date.now()),
              text: "Here's your previously planned itinerary. How would you like to update it? ✈️",
              user: { _id: 2, name: 'TravelBot' },
              type: 'itinerary',
              itineraryData: data.initial_plan,
              tripId: data.trip_id,
            };
            setMessages([itineraryMsg]);
            setLastItinerary(data.initial_plan);
            return;
          }
        } catch (err) {
          console.error('Failed to load plan for chat:', err);
        }
      }

      // Default welcome message for new trips
      setMessages([
        {
          _id: 1,
          text: "Hi! I'm your travel assistant. Where would you like to go? Tell me your preferences, dates, budget, etc.",
          createdAt: new Date(),
          user: {
            _id: 2,
            name: 'TravelBot',
            avatar: 'https://via.placeholder.com/150/007AFF/FFFFFF?text=Travel',
          },
        },
      ]);
    };
    initChat();
  }, [planId]);

  const onSend = useCallback(async (newMessages = []) => {
    if (!newMessages.length) return;

    const userMessage = newMessages[0];

    // Show user message immediately
    setMessages((previousMessages) => GiftedChat.append(previousMessages, newMessages));

    setIsTyping(true);

    let progressMessageId = null;
    let finalMessageId = null;
    let accumulatedText = '';

    try {
      await new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open('POST', `${API_BASE_URL}/send_message`);
        xhr.setRequestHeader('Content-Type', 'application/json');

        let processedLines = 0;

        xhr.onreadystatechange = () => {
          if (xhr.readyState === XMLHttpRequest.LOADING || xhr.readyState === XMLHttpRequest.DONE) {
            if (xhr.status >= 200 && xhr.status < 300) {
              const text = xhr.responseText;
              if (text) {
                const lines = text.split('\n');
                // Process all lines except the last one if it's not DONE, as the last one might be incomplete
                const linesToProcess = xhr.readyState === XMLHttpRequest.DONE ? lines.length : lines.length - 1;

                for (let i = processedLines; i < linesToProcess; i++) {
                  const line = lines[i].trim();
                  if (!line) continue;

                  try {
                    const data = JSON.parse(line);

                    // ── Progress / Node updates ───────────────────────────────────────
                    if (data.type === 'node_start' || data.type === 'node_end') {
                      const displayText = data.message || `${data.node} ${data.type === 'node_start' ? 'started' : 'finished'}`;

                      // Create or update one progress message
                      const progressMsg = {
                        _id: progressMessageId || (progressMessageId = `progress-${Date.now()}`),
                        text: displayText,
                        createdAt: new Date(),
                        user: { _id: 2, name: 'TravelBot' },
                        isStreaming: true, // can be used for styling (dots, etc.)
                      };

                      setMessages((prev) => {
                        // Remove old version if exists, add/update new one
                        const filtered = prev.filter((m) => m._id !== progressMessageId);
                        return GiftedChat.append(filtered, [progressMsg]);
                      });
                    }

                    // ── Final response ─────────────────────────────────────────────────
                    else if (data.type === 'final') {
                      accumulatedText = data.message || 'No response received';

                      const assistantMessage = {
                        _id: finalMessageId || (finalMessageId = Date.now()),
                        text: accumulatedText,
                        createdAt: new Date(),
                        user: { _id: 2, name: 'TravelBot' },
                      };

                      setMessages((prev) => {
                        let updated = prev;

                        // Remove progress message if it exists
                        if (progressMessageId) {
                          updated = updated.filter((m) => m._id !== progressMessageId);
                        }

                        // Add or replace final message
                        const withoutTempFinal = updated.filter((m) => m._id !== finalMessageId);
                        return GiftedChat.append(withoutTempFinal, [assistantMessage]);
                      });

                      // Handle itinerary if present
                      const currentItinerary = data?.state?.itinerary || data?.itinerary;

                      if (
                        currentItinerary &&
                        typeof currentItinerary === 'object' &&
                        Object.keys(currentItinerary).length > 0 &&
                        JSON.stringify(currentItinerary) !== JSON.stringify(lastItinerary)
                      ) {
                        console.log('Appending new itinerary:', currentItinerary);

                        const itineraryMsg = {
                          _id: `itinerary-${Date.now()}`,
                          createdAt: new Date(),
                          text: "Here's your planned itinerary! ✈️",
                          user: { _id: 2, name: 'TravelBot' },
                          type: 'itinerary',
                          itineraryData: currentItinerary,
                          tripId: data?.state?.trip_id,
                        };

                        setMessages((prev) => GiftedChat.append(prev, [itineraryMsg]));
                        setLastItinerary(currentItinerary);
                      }

                      // Capture the real trip_id from the trips table for future requests
                      if (data?.state?.trip_id) {
                        tripIdRef.current = data.state.trip_id;
                        console.log('Updated tripIdRef to:', tripIdRef.current);
                      }

                      // Update thread_id if server sent a new one (optional safety)
                      if (data.thread_id && data.thread_id !== threadIdRef.current) {
                        threadIdRef.current = data.thread_id;
                      }
                    }

                    // ── Error from backend ─────────────────────────────────────────────
                    else if (data.type === 'error') {
                      const errorMsg = {
                        _id: Date.now() + '-error',
                        text: data.message || 'Sorry, something went wrong on the server.',
                        createdAt: new Date(),
                        user: { _id: 2, name: 'TravelBot' },
                        system: true,
                      };
                      setMessages((prev) => GiftedChat.append(prev, [errorMsg]));
                    }
                  } catch (parseErr) {
                    console.warn('Failed to parse streaming chunk:', line, parseErr);
                  }
                }
                processedLines = linesToProcess;
              }
            }
          }
          if (xhr.readyState === XMLHttpRequest.DONE) {
            if (xhr.status >= 200 && xhr.status < 300) {
              resolve();
            } else {
              reject(new Error(`Server responded with status ${xhr.status}`));
            }
          }
        };

        xhr.onerror = () => reject(new Error('Network request failed'));

        xhr.send(
          JSON.stringify({
            message: userMessage.text,
            thread_id: threadIdRef.current,
            user_id: userId || 'b7291a27-a065-4f7f-8c34-8c81cb5182cf', // fallback or real
            trip_id: tripIdRef.current,
          })
        );
      });
    } catch (error) {
      console.error('Streaming fetch error:', error);

      const errorMessage = {
        _id: Date.now() + 1,
        text: 'Sorry, there was a connection problem. Please try again.',
        createdAt: new Date(),
        user: { _id: 2, name: 'TravelBot' },
        system: true,
      };

      setMessages((prev) => GiftedChat.append(prev, [errorMessage]));
    } finally {
      setIsTyping(false);
    }
  }, [lastItinerary]);

  const renderMessage = useCallback((props) => {
    const { currentMessage } = props;
    console.log(currentMessage)
    if (currentMessage.type === 'itinerary') {
      const tripData = currentMessage.itineraryData;
      // Use the actual trip_id returned from the backend conversational state,
      // fallback to planId, then itinerary_id, then id
      const tId = currentMessage.tripId || planId || tripData?.itinerary_id || tripData?.id || '2b271d18-9de1-4f18-becb-67a07ba3abfe';

      return (
        <View style={{ paddingHorizontal: 8, paddingBottom: 24 }}>
          <Bubble
            {...props}
            wrapperStyle={{
              left: { backgroundColor: '#e8f5e9', maxWidth: '82%' },
            }}
          />
          <ItineraryList itinerary={tripData} tripId={tId} userId={userId} />
          <TouchableOpacity
            style={{
              backgroundColor: '#4caf50',
              padding: 12,
              borderRadius: 8,
              marginTop: 10,
              alignItems: 'center',
              alignSelf: 'center',
              width: '90%'
            }}
            onPress={async () => {
              try {
                // Using valid fallback UUID or the actual user ID from params
                const effectiveTripId = tripIdRef.current || tId;
                await triggerFeedbackLearning(userId || 'b7291a27-a065-4f7f-8c34-8c81cb5182cf', effectiveTripId);
                // Send a message to get new plan
                onSend([{
                  text: "Please optimize my trip based on the feedback I just provided.",
                  user: { _id: 1 },
                  createdAt: new Date(),
                  _id: Date.now()
                }]);
              } catch (e) {
                console.error("Optimization failed:", e);
              }
            }}
          >
            <Text style={{ color: 'white', fontWeight: 'bold' }}>Optimize with Feedback 🪄</Text>
          </TouchableOpacity>
        </View>
      );
    }

    // Optional: style streaming progress messages differently
    if (currentMessage.isStreaming) {
      return (
        <Bubble
          {...props}
          wrapperStyle={{
            left: { backgroundColor: '#f0f8ff', borderColor: '#b3d4fc', borderWidth: 1 },
          }}
          textStyle={{
            left: { color: '#555', fontStyle: 'italic' },
          }}
        />
      );
    }

    return <Bubble {...props} />;
  }, []);

  const renderBubble = (props) => (
    <Bubble
      {...props}
      wrapperStyle={{
        left: { backgroundColor: '#f0f9ff' },
        right: { backgroundColor: '#007AFF' },
      }}
      textStyle={{
        left: { color: '#000' },
        right: { color: '#fff' },
      }}
    />
  );

  const renderInputToolbar = (props) => (
    <InputToolbar
      {...props}
      containerStyle={{
        backgroundColor: '#fff',
        borderTopWidth: 1,
        borderTopColor: '#e0e0e0',
        paddingHorizontal: 8,
      }}
    />
  );

  const renderSend = (props) => (
    <Send {...props}>
      <View style={{ marginBottom: 10, marginRight: 10 }}>
        <Ionicons name="send" size={28} color="#007AFF" />
      </View>
    </Send>
  );

  return (
    <SafeAreaView style={styles.container}>
      <KeyboardAvoidingView
        style={styles.container}
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        keyboardVerticalOffset={Platform.OS === 'ios' ? 90 : 0}
      >
        <GiftedChat
          messages={messages}
          onSend={onSend}
          user={{ _id: 1 }}
          isTyping={isTyping}
          renderMessage={renderMessage}
          renderBubble={renderBubble}
          renderInputToolbar={renderInputToolbar}
          renderSend={renderSend}
          placeholder="Type your travel details..."
          alwaysShowSend
          scrollToBottom
          textInputStyle={{ color: '#000' }}
          textInputProps={{ style: { color: '#000' }, placeholderTextColor: '#666' }}
        />
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#fff',
  },
});

export default ConversationScreen;