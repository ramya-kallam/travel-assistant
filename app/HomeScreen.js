// screens/HomeScreen.jsx  or  screens/MainScreen.jsx
import { useNavigation } from '@react-navigation/native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { SafeAreaView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';

export default function HomeScreen() {
    const router = useRouter();
    const params = useLocalSearchParams();
  const navigation = useNavigation();
  console.log("HomeScreen route params:", params);
    const userId = params?.userId;
    console.log("HomeScreen userId:", userId);
  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.content}>
        <Text style={styles.title}>Welcome back!</Text>
        <Text style={styles.subtitle}>What would you like to do?</Text>

        <View style={styles.buttonContainer}>
          {/* Button 1 */}
          <TouchableOpacity
            style={[styles.button, styles.buttonPrimary]}
            onPress={() => router.push({
        pathname: '/ConversationScreen',params: { userId },
      })} // ← change screen name
            activeOpacity={0.8}
          >
            <Text style={styles.buttonText}>Create new Itinerary</Text>
          </TouchableOpacity>

          {/* Button 2 */}
          <TouchableOpacity
            style={[styles.button, styles.buttonSecondary]}
            onPress={() =>router.push({
        pathname: '/ReplanningScreen',params: { userId },
      })} // ← change screen name
            activeOpacity={0.8}
          >
            <Text style={styles.buttonTextSecondary}>View My Plans</Text>
          </TouchableOpacity>

          {/* Optional third subtle action */}
          <TouchableOpacity
            style={styles.textLink}
            onPress={() => router.push({
        pathname: '/PlanScreen',params: { userId },
      })}
          >
            <Text style={styles.linkText}>Go to Profile →</Text>
          </TouchableOpacity>
        </View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f8f9fc',
  },
  content: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 24,
  },
  title: {
    fontSize: 32,
    fontWeight: '700',
    color: '#1a1a2e',
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 17,
    color: '#6b7280',
    marginBottom: 48,
  },
  buttonContainer: {
    width: '100%',
    gap: 16,
    maxWidth: 340,
  },
  button: {
    width: '100%',
    height: 58,
    borderRadius: 16,
    justifyContent: 'center',
    alignItems: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 6,
    elevation: 3,
  },
  buttonPrimary: {
    backgroundColor: '#6366f1', // indigo-500
  },
  buttonSecondary: {
    backgroundColor: '#ffffff',
    borderWidth: 1.5,
    borderColor: '#e2e8f0',
  },
  buttonText: {
    color: 'white',
    fontSize: 18,
    fontWeight: '600',
    letterSpacing: 0.3,
  },
  buttonTextSecondary: {
    color: '#1e293b',
    fontSize: 18,
    fontWeight: '600',
    letterSpacing: 0.3,
  },
  textLink: {
    alignSelf: 'center',
    marginTop: 24,
    padding: 8,
  },
  linkText: {
    color: '#64748b',
    fontSize: 16,
    fontWeight: '500',
  },
});