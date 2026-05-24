import axios from 'axios';
import { API_BASE_URL } from '../config/config';
import { useTripStore } from '../store/TripStore';

const API_URL = API_BASE_URL;

export const replanTrip = async (currentState) => {
  const store = useTripStore.getState();
  console.log("state from replan trip", store)
  try {
    store.setLoading(true);
    // ✅ Snapshot BEFORE replan — only if exists
    const currentItinerary = currentState.new_itinerary;
    console.log("📌 Current itinerary before replan:", currentItinerary);

    if (currentItinerary) {
      store.setPreviousItinerary(JSON.parse(JSON.stringify(currentItinerary)));
    }

    console.log("📤 Sending replan request:", currentState);

    // ✅ Call backend
    const response = await axios.post(`${API_URL}/replan`, currentState, {
      headers: { 'Content-Type': 'application/json' },
    });
    console.log("state from replan trip", store)
    console.log("📌 Current itinerary before replan:", currentItinerary);
    console.log("📥 Replan response:", response.data);

    // ✅ Apply backend response
    store.updateFromReplan(response.data);

    console.log("✅ Updated new_itinerary:", useTripStore.getState().new_itinerary);
    console.log("📦 Previous itinerary:", useTripStore.getState().previous_itinerary);

    return response.data;
  } catch (err) {
    console.error('Replan failed:', err);
    store.setError(err.message || 'Failed to replan');
    throw err;
  } finally {
    store.setLoading(false);
  }
};

// export const sendReplanMessage = async (text = "", userAnswer = null) => {
//   const { sessionId, setSessionId, addChatMessage, setInterrupt } = useTripStore.getState();
//   console.log("in send message")
//   console.log(useTripStore.getState())
//   try {
//     const payload = {
//       message: text || undefined,
//       user_answer: userAnswer || undefined,
//       session_id: sessionId || undefined,
//     };

//     const { data } = await axios.post(`${API_URL}/chat`, payload);
//     console.log(data)
//     console.log("messages",data.messages)
//     // Save session id if new
//     if (data.session_id && !sessionId) {
//       setSessionId(data.session_id);
//     }

//     // Add messages to chat
//     // data.messages.forEach((m) => {
//     //   if (!useTripStore.getState().chatMessages.some((cm) => cm.id === m.id)) {
//     //     addChatMessage({
//     //       id: `${Date.now()}-${Math.random()}`,
//     //       role: m.role,
//     //       content: m.content,
//     //       timestamp: new Date(),
//     //     });
//     //   }
//     // });

//     // const store = useTripStore.getState()
//     // if (data.messages && Array.isArray(data.messages)) {
//     //   data.messages.forEach((msg) => {
//     //     console.log("[DEBUG] Adding message:", msg);

//     //     // Add even if duplicate (for testing) – remove duplicate check temporarily
//     //     store.addChatMessage({
//     //       id: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
//     //       text: msg.content || msg.text || "(no content)",
//     //       isUser: msg.role === "user" || msg.isUser,
//     //       role: msg.role || (msg.isUser ? "user" : "assistant"),
//     //     });
//     //   });
//     // } else {
//     //   console.warn("[DEBUG] No messages array in response", data);
//     // }

//     data.messages?.forEach((msg) => {
//       console.log("[DEBUG] Raw backend msg:", msg);

//       // Clean up LangChain-style content wrappers
//       let cleanContent = msg.content || msg.text || "(empty)";
//       if (typeof cleanContent === 'string' && cleanContent.startsWith("content='")) {
//         cleanContent = cleanContent.replace(/^content='(.*)' additional_kwargs=.*$/s, '$1').trim();
//       }

//       const newMsg = {
//         id: crypto.randomUUID() || `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`,
//         text: cleanContent,
//         isUser: msg.role === 'user' || msg.isUser === true,
//         role: msg.role || (msg.isUser ? 'user' : 'assistant'),
//       };

//       // Avoid exact duplicates
//       const exists = store.chatMessages.some(m => m.text === newMsg.text && m.isUser === newMsg.isUser);
//       if (!exists) {
//         store.addChatMessage(newMsg);
//         console.log("[DEBUG] Added cleaned msg:", newMsg);
//       } else {
//         console.log("[DEBUG] Skipped duplicate:", newMsg.text);
//       }
//     });

//     // Handle interrupt
//     if (data.interrupt?.waiting) {
//       setInterrupt(data.interrupt);
//     } else {
//       setInterrupt(null);
//     }

//     // Update itinerary if present
//     if (data.new_itinerary) {
//       useTripStore.setState({
//         new_itinerary: data.new_itinerary,
//         previous_itinerary: useTripStore.getState().new_itinerary,
//         event_type: data.event_type,
//         severity: data.severity,
//         action: data.action,
//         changes: data.changes,
//       });
//     }

//   } catch (err) {
//     console.error("Replan failed", err);
//   }
// };

export const sendReplanMessage = async (content = "", userResponse = null) => {
  // Get the store instance HERE (this is the missing part!)
  const state = useTripStore.getState();
  if ((!state.remaining_pois || state.remaining_pois.length === 0) && state.new_itinerary) {

    const currentDay = state.current_day || 1;
    const allPois = [];

    const days = state.new_itinerary?.days || [];

    days.forEach(day => {
      const dayNumber = day.dayNumber || 1;

      // Only today and future days
      if (dayNumber >= currentDay) {
        (day.places || []).forEach(place => {
          const isPastPlace = dayNumber === currentDay && place.endTime && state.current_time && place.endTime <= state.current_time;
          const isActivePlace = dayNumber === currentDay && place.startTime && place.endTime && state.current_time && place.startTime <= state.current_time && place.endTime > state.current_time;

          // Always add to allPois so they appear in new itinerary, but mark past/active as locked
          allPois.push({
            poi_name: place.name,
            duration: place.duration ?? 3,
            rating: place.rating ?? 4.0,
            day: dayNumber,
            category: place.category ?? "establishment",
            lat: place.coordinates?.[0] ?? 0,
            lon: place.coordinates?.[1] ?? 0,
            locked: isPastPlace || isActivePlace,
            is_active: isActivePlace,
            is_past: isPastPlace,
            original_start_time: place.startTime,
            original_end_time: place.endTime
          });

          if (isPastPlace) {
            if (!state.visited_pois) state.visited_pois = [];
            if (!state.visited_pois.includes(place.name)) {
              state.visited_pois.push(place.name);
            }
          }
        });
      }
    });

    state.remaining_pois = allPois;

    console.log(`✅ Auto-populated ${allPois.length} remaining_pois from itinerary`);
  }

  console.log("store in send replan message", state)
  const sessionId = state.sessionId;

  const payload = {
    content: content || undefined,
    user_response: userResponse || undefined,
    session_id: sessionId || undefined,
    initial_state: state
  };

  try {
    state.setLoading(true);
    console.log("[API] Payload for backend:", payload);
    console.log("[API] Sending to backend:", payload);

    const { data } = await axios.post(
      `${API_BASE_URL}/chat`,
      payload,
      { headers: { 'Content-Type': 'application/json' } }
    );

    console.log("[API] Backend response:", data);

    // Save session ID if new
    if (data.session_id && !sessionId) {
      state.setSessionId(data.session_id);
    }

    // Add messages from backend
    if (data.messages && Array.isArray(data.messages)) {
      data.messages.forEach((msg) => {
        console.log("[DEBUG] Processing backend msg:", msg);

        let cleanText = msg.content || msg.text || "(no content)";
        // Clean up LangChain weird formatting if present
        if (typeof cleanText === 'string' && cleanText.includes("content='")) {
          cleanText = cleanText.replace(/^content='(.*)' additional_kwargs=.*$/s, '$1').trim();
        }

        const newMsg = {
          id: `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`,
          text: cleanText,
          isUser: msg.role === 'user' || msg.isUser === true,
          role: msg.role || (msg.isUser ? 'user' : 'assistant'),
        };

        // Avoid exact duplicates
        // const exists = state.chatMessages.some(
        //   (m) => m.text === newMsg.text && m.isUser === newMsg.isUser
        // );

        const currentMessages = useTripStore.getState().chatMessages;

        const exists = currentMessages.some(
          (m) => m.text === newMsg.text && m.isUser === newMsg.isUser
        );

        if (!exists) {
          state.addChatMessage(newMsg);
          console.log("[DEBUG] Added to chat:", newMsg.text);
        }
      });
    }

    // Handle interrupt if present
    if (data.interrupt?.waiting) {
      state.setInterrupt(data.interrupt);
    } else {
      state.setInterrupt(null);
    }

    // Update itinerary if backend sent it
    if (data.new_itinerary) {
      state.updateFromReplan({
        new_itinerary: data.new_itinerary,
        event_type: data.event_type,
        severity: data.severity,
        action: data.action,
        changes: data.changes,
        previous_itinerary: state.new_itinerary,
        last_replan_time: new Date().toLocaleTimeString(),
      });
    }

  } catch (err) {
    console.error("[API] Replan failed:", err.response?.data || err.message);
    state.setError(err.message || "Failed to reach backend");
  } finally {
    state.setLoading(false);
  }
};

export const submitFeedback = async (tripId, placeId, feedbackType, comment = null, userId) => {
  try {
    const payload = {
      trip_id: tripId,
      place_id: placeId,
      feedback_type: feedbackType,
      comment: comment
    };
    
    const response = await axios.post(`${API_BASE_URL}/api/feedback?user_id=${userId}`, payload, {
      headers: { 'Content-Type': 'application/json' },
    });
    console.log("[API] Feedback submitted:", response.data);
    return response.data;
  } catch (err) {
    console.error("[API] Failed to submit feedback:", err.response?.data || err.message);
    throw err;
  }
};

export const triggerFeedbackLearning = async (userId, tripId) => {
  const store = useTripStore.getState();
  try {
    store.setLoading(true);
    const payload = {
      user_id: userId,
      trip_id: tripId
    };
    
    console.log("[API] Triggering feedback learning optimization:", payload);
    const response = await axios.post(`${API_BASE_URL}/feedback/learn`, payload, {
      headers: { 'Content-Type': 'application/json' },
    });
    
    console.log("[API] Learning complete:", response.data);
    
    if (response.data && response.data.new_itinerary) {
      store.updateFromReplan({
        new_itinerary: response.data.new_itinerary,
        previous_itinerary: store.new_itinerary,
        last_replan_time: new Date().toLocaleTimeString(),
      });
    }
    
    return response.data;
  } catch (err) {
    console.error("[API] Failed to trigger learning:", err.response?.data || err.message);
    store.setError(err.message || "Failed to trigger optimization");
    throw err;
  } finally {
    store.setLoading(false);
  }
};