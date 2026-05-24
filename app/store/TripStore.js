import { create } from 'zustand';

export const initialChatMessages = [
  { id: '1', text: 'Hi! Need any changes to your plan?', isUser: false },
];

export const useTripStore = create((set, get) => ({
  trip_id: "weather_stress_001",
  trip_name: "My Trip",
  current_day: 1,
  current_time: "09:50",
  time_left_today: 6,
  total_days: 3,

  current_location: {
    name: "NTR Amusement Park",
    lat: 32.2432,
    lon: 77.1892
  },

  visited_pois: [],
  remaining_pois: [],
  dropped_pois: [],
  weather_check_result: {},

  event_type: null,
  severity: null,
  action: null,
  changes: {},

  new_itinerary: null,
  previous_itinerary: null,

  isLoading: false,
  error: null,

  setLoading: (value) => set({ isLoading: value }),
  setError: (error) => set({ error }),

  // ✅ NEW — clean setter
  setPreviousItinerary: (itinerary) =>
    set({ previous_itinerary: itinerary }),

  // ✅ FIXED — only overwrite when backend sends it
  // updateFromReplan: (response) =>
  //   set((state) => ({
  //     previous_itinerary: state.previous_itinerary ?? state.new_itinerary,
  //     new_itinerary: response.new_itinerary ?? state.new_itinerary,
  //     event_type: response.event_type,
  //     severity: response.severity,
  //     action: response.action,
  //     changes: response.changes || {},
  //     dropped_pois: response.dropped_pois || [],
  //     isLoading: false,
  //     error: null,
  //   })),
  updateFromReplan: (response) =>
    set((state) => ({
      previous_itinerary: state.previous_itinerary ?? state.new_itinerary,
      new_itinerary: response.new_itinerary ?? state.new_itinerary,
      event_type: response.event_type,
      severity: response.severity,
      action: response.action,
      changes: response.changes || {},
      dropped_pois: response.dropped_pois || [],
      last_replan_time: new Date().toLocaleTimeString(),  // ← add this
      isLoading: false,
      error: null,
    })),
  setTripState: (payload) => set((state) => ({
    ...state,
    ...payload,
  })),
  sessionId: null,
  chatMessages: initialChatMessages, // or load from storage
  interrupt: null,

  setSessionId: (id) => set({ sessionId: id }),
  setInterrupt: (interrupt) => set({ interrupt }),
  addChatMessage: (msg) => set(state => ({
    chatMessages: [...state.chatMessages, { ...msg, id: Date.now().toString() }],
  })),
  clearChat: () => set({ chatMessages: initialChatMessages }),

  // Optional: clear interrupt when chat closes
  resetInterrupt: () => set({ interrupt: null }),
}));