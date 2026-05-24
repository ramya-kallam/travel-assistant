import { Stack } from "expo-router";

export default function RootLayout() {
  return (
    <Stack
      screenOptions={{ headerShown: false }}
    >
      <Stack.Screen name="LoginScreen" options={{ title: 'Login' }} />
      <Stack.Screen name="RegisterScreen" options={{ title: 'Register' }} />
      <Stack.Screen name="ConversationScreen" options={{ title: 'Plan' }} />
      <Stack.Screen name="LiveTripScreen" options={{ title: 'Live Trip' }} />
      <Stack.Screen name="ItineraryScreen" options={{ title: 'Itinerary' }} />
      <Stack.Screen name="TodayScreen" options={{ title: 'Today' }} />
      <Stack.Screen name="HomeScreen" options={{ title: 'Home' }} />
      <Stack.Screen name="ReplanningScreen" options={{ title: 'Replanning' }} />
      <Stack.Screen name="IntegratedTripScreen" options={{ title: 'Integration' }} />
    </Stack>
  );
}