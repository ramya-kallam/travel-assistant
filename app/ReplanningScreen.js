// app/ReplanningScreen.jsx   (or .tsx if using TypeScript)
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  SafeAreaView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { supabase } from './lib/supabaseClient'; // adjust path as needed

export default function ReplanningScreen() {
  const router = useRouter();
  const { userId } = useLocalSearchParams();

  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchPlans() {
      if (!userId) {
        console.error('No userId provided');
        setLoading(false);
        // Optional: router.replace('/LoginScreen');
        return;
      }

      try {
        const { data, error } = await supabase
          .from('travel_plans')
          .select('*')
          .eq('user_id', userId)
          .eq('status', 'active')
          .order('created_at', { ascending: false });

        if (error) {
          console.error('Supabase fetch error:', error.message);
        } else {
          setPlans(data || []);
        }
      } catch (err) {
        console.error('Unexpected error:', err);
      } finally {
        setLoading(false);
      }
    }

    fetchPlans();
  }, [userId]);

  const handleStartReplanning = (plan) => {
    // Navigate to IntegratedTripScreen and pass the selected plan's ID
    router.push({
      pathname: '/IntegratedTripScreen',
      params: {
        planId: plan.id,
      },
    });
  };

  const handleContinuePlanning = (plan) => {
    router.push({
      pathname: '/ConversationScreen',
      params: { 
        planId: plan.id,
        userId: userId 
      },
    });
  };

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#6366f1" />
        <Text style={styles.loadingText}>Loading your plans...</Text>
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <Text style={styles.title}>Your Active Travel Plans</Text>

      {plans.length === 0 ? (
        <View style={styles.emptyContainer}>
          <Text style={styles.emptyText}>No active plans found</Text>
          <Text style={styles.emptySubText}>
            Create a new itinerary to get started
          </Text>
        </View>
      ) : (
        <FlatList
          data={plans}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.listContent}
          renderItem={({ item }) => (
            <View style={styles.planCard}>
              <Text style={styles.planName}>
                {item.trip_name || 'Untitled Trip'}
              </Text>
              <Text style={styles.planMeta}>
                Created: {new Date(item.created_at).toLocaleDateString()}
              </Text>
              <Text style={styles.planMeta}>
                Days: {item.initial_plan?.summary?.totalDays ?? '—'}
              </Text>

              <TouchableOpacity
                style={styles.startButton}
                onPress={() => handleStartReplanning(item)}
              >
                <Text style={styles.startButtonText}>Start / Continue Trip</Text>
              </TouchableOpacity>
              
              <TouchableOpacity
                style={[styles.startButton, { backgroundColor: '#4caf50', marginTop: 8 }]}
                onPress={() => handleContinuePlanning(item)}
              >
                <Text style={styles.startButtonText}>Continue Planning (Chat)</Text>
              </TouchableOpacity>
            </View>
          )}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f8f9fc' },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  title: {
    fontSize: 28,
    fontWeight: '700',
    color: '#1a1a2e',
    paddingHorizontal: 24,
    paddingTop: 32,
    paddingBottom: 16,
  },
  listContent: {
    paddingHorizontal: 16,
    paddingBottom: 40,
  },
  planCard: {
    backgroundColor: '#ffffff',
    borderRadius: 16,
    padding: 20,
    marginBottom: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 3,
  },
  planName: {
    fontSize: 20,
    fontWeight: '600',
    color: '#1e293b',
    marginBottom: 6,
  },
  planMeta: {
    fontSize: 15,
    color: '#64748b',
    marginBottom: 4,
  },
  startButton: {
    marginTop: 12,
    backgroundColor: '#6366f1',
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
  },
  startButtonText: {
    color: 'white',
    fontSize: 16,
    fontWeight: '600',
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: 40,
  },
  emptyText: {
    fontSize: 20,
    fontWeight: '600',
    color: '#475569',
    marginBottom: 8,
  },
  emptySubText: {
    fontSize: 16,
    color: '#94a3b8',
    textAlign: 'center',
  },
  loadingText: {
    marginTop: 16,
    fontSize: 16,
    color: '#64748b',
  },
});