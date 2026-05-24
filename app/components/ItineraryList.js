// ...existing code...
import React, { useState } from 'react';
import { ScrollView, StyleSheet, Text, View, TouchableOpacity, ActivityIndicator } from 'react-native';
import { submitFeedback } from '../lib/api';

const getTransportEmoji = (mode) => {
  if (!mode) return '🚗';
  const m = mode.toLowerCase();
  if (m.includes('taxi') || m.includes('cab')) return '🚖';
  if (m.includes('auto')) return '🛺';
  if (m.includes('metro') || m.includes('subway')) return '🚇';
  if (m.includes('bus')) return '🚌';
  if (m.includes('walk')) return '🚶';
  if (m.includes('bike') || m.includes('scooter')) return '🛵';
  return '🚗';
};

const ItineraryPlaceItem = ({ place, tripId, userId }) => {
  const [feedbackState, setFeedbackState] = useState(null); // 'like', 'dislike', 'skip', or null
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleFeedback = async (type) => {
    if (!tripId || !userId) {
      console.warn('Cannot auto-submit feedback: Missing tripId or userId', {tripId, userId});
      setFeedbackState(type); 
      return;
    }

    try {
      setIsSubmitting(true);
      await submitFeedback(tripId, place.poi_id || place.name, type, null, userId);
      setFeedbackState(type);
    } catch (err) {
      console.error('Feedback submission failed', err);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <View style={styles.placeItem}>
      {/* Travel Info */}
      {place.travelDistance > 0 && place.transportMode && (
          <View style={styles.travelInfo}>
            <Text style={styles.infoText}>
              {getTransportEmoji(place.transportMode)} {place.transportMode.toUpperCase()} 
              {' • '}
              {place.travelDistance} km • ~{place.travelTime} min • ₹{Math.round(place.transportCost || 0)}
              {place.routeSummary && `  (${place.routeSummary})`}
            </Text>
          </View>
        )}
      
      {/* Wait Time */}
      {place.waitTime > 0 && (
        <View style={styles.waitInfo}>
          <Text style={styles.infoText}>
            ⏰ Wait {place.waitTime} min (opens {place.openingTime})
          </Text>
        </View>
      )}
      
      {/* Place Details */}
      <View style={styles.placeDetails}>
        <Text style={styles.placeTime}>
          {place.startTime} - {place.endTime}
        </Text>
        <Text style={styles.placeName}>{place.name}</Text>
        <Text style={styles.placeInfo}>
          📍 {place.category} | ⭐ {place.rating}/10 | ⏱️ {place.duration}h
        </Text>
        <Text style={styles.placeHours}>
          🕐 {place.openingTime}-{place.closingTime} | 🎯 {place.optimalTime}
        </Text>
        <Text style={styles.placeCost}>
          💰 Entry: ₹{place.entryCost} | Total: ₹{place.runningTotal}
        </Text>
      </View>

      {/* Inline Feedback Buttons */}
      <View style={styles.feedbackRow}>
        <TouchableOpacity 
          style={[styles.feedbackButton, feedbackState === 'like' && styles.feedbackActiveLike]}
          onPress={() => handleFeedback('like')}
          disabled={isSubmitting}
        >
          <Text style={[styles.feedbackIcon, feedbackState === 'like' && styles.feedbackTextActive]}>👍</Text>
        </TouchableOpacity>
        
        <TouchableOpacity 
          style={[styles.feedbackButton, feedbackState === 'dislike' && styles.feedbackActiveDislike]}
          onPress={() => handleFeedback('dislike')}
          disabled={isSubmitting}
        >
          <Text style={[styles.feedbackIcon, feedbackState === 'dislike' && styles.feedbackTextActive]}>👎</Text>
        </TouchableOpacity>
        
        <TouchableOpacity 
          style={[styles.feedbackButton, styles.feedbackSkip, feedbackState === 'skip' && styles.feedbackActiveSkip]}
          onPress={() => handleFeedback('skip')}
          disabled={isSubmitting}
        >
          {isSubmitting && feedbackState === 'skip' ? (
            <ActivityIndicator size="small" color="#fff" />
          ) : (
            <Text style={[styles.feedbackText, feedbackState === 'skip' && styles.feedbackTextActive]}>Skip</Text>
          )}
        </TouchableOpacity>
        
        {isSubmitting && feedbackState !== 'skip' && (
           <ActivityIndicator size="small" color="#007AFF" style={{marginLeft: 8}} />
        )}
      </View>
    </View>
  );
};

const ItineraryList = ({ itinerary, tripId, userId }) => {
  console.log('ItineraryList prop:', itinerary, 'tripId:', tripId, 'userId:', userId);

  // Handle null/undefined
  if (!itinerary) return <Text style={styles.error}>No itinerary available</Text>;
  
  // Handle error response
  if (itinerary.success === false) {
    return <Text style={styles.error}>{itinerary.error || 'No itinerary available'}</Text>;
  }

  // Extract days array from various possible structures
  let days = itinerary.days;
  if (!days && itinerary.itinerary?.days) {
    days = itinerary.itinerary.days;
  }

  if (!days || days.length === 0) {
    return <Text style={styles.error}>No places found in itinerary</Text>;
  }

  return (
    <ScrollView style={styles.container}>
      {/* Header with validation */}
      {itinerary.validation?.hasDuplicates && (
        <View style={styles.warning}>
          <Text style={styles.warningText}>⚠️ Warning: Duplicate places detected</Text>
        </View>
      )}

      {/* Days */}
      {days.map((day, idx) => (
        <View key={idx} style={styles.dayCard}>
          <Text style={styles.dayTitle}>📅 Day {day.dayNumber || day.day || idx + 1}</Text>
          
          {day.isEmpty ? (
            <Text style={styles.emptyDay}>No places scheduled for this day</Text>
          ) : (
            <>
              {/* Places */}
              {(day.places || []).map((place, pidx) => (
                <ItineraryPlaceItem 
                  key={pidx} 
                  place={place} 
                  tripId={tripId || itinerary.itinerary_id || itinerary.id || '2b271d18-9de1-4f18-becb-67a07ba3abfe'} 
                  userId={userId || 'b7291a27-a065-4f7f-8c34-8c81cb5182cf'} 
                />
              ))}

              {/* Meal Breaks */}
              {day.mealBreaks?.length > 0 && (
                <View style={styles.mealBreaks}>
                  <Text style={styles.mealTitle}>🍽️ Suggested Meal Breaks:</Text>
                  {day.mealBreaks.map((meal, midx) => (
                    <Text key={midx} style={styles.mealText}>
                      • {meal.type}: {meal.suggestedTime}
                    </Text>
                  ))}
                </View>
              )}

              {/* Day Summary */}
              {day.summary && (
                <View style={styles.daySummary}>
                  <Text style={styles.summaryTitle}>📊 Day Summary</Text>
                  <Text style={styles.summaryText}>
                    {day.summary.totalPlaces} places | {day.summary.totalDistance} km | Ends: {day.summary.endTime}
                  </Text>
                  <Text style={styles.summaryText}>
                    💰 ₹{day.summary.dayCost} (Entry: ₹{day.summary.attractionCost} + Travel: ₹{day.summary.transportCost})
                  </Text>
                  <Text style={styles.summaryText}>
                    Time: {day.summary.timeUtilization}% ({day.summary.timeUsed}h / {day.summary.timeAvailable}h)
                  </Text>
                </View>
              )}
            </>
          )}
        </View>
      ))}

      {/* Trip Summary */}
      {itinerary.summary && (
        <View style={styles.tripSummary}>
          <Text style={styles.tripTitle}>🎯 Trip Summary</Text>
          <Text style={styles.summaryText}>
            {itinerary.summary.totalPlaces} places | {itinerary.summary.totalDistance} km
          </Text>
          <Text style={styles.budgetTitle}>
            💰 ₹{itinerary.summary.totalCost} / ₹{itinerary.summary.budget}
          </Text>
          <Text style={styles.summaryText}>
            Budget: {itinerary.summary.budgetUtilizedPct}% used
          </Text>
          <Text style={styles.summaryText}>
            Attractions: ₹{itinerary.summary.attractionCost} | Transport: ₹{itinerary.summary.transportCost}
          </Text>
          {itinerary.summary.overBudget ? (
            <Text style={styles.overBudget}>
              ⚠️ Over by ₹{Math.abs(itinerary.summary.remainingBudget)}
            </Text>
          ) : (
            <Text style={styles.withinBudget}>
              ✓ ₹{itinerary.summary.remainingBudget} remaining
            </Text>
          )}
        </View>
      )}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f5f5f5' },
  warning: { backgroundColor: '#ff9800', padding: 12, margin: 10, borderRadius: 8 },
  warningText: { color: 'white', fontWeight: 'bold', textAlign: 'center' },
  dayCard: { 
    backgroundColor: 'white', 
    margin: 10, 
    padding: 15, 
    borderRadius: 10,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  dayTitle: { fontSize: 20, fontWeight: 'bold', marginBottom: 12, color: '#333' },
  emptyDay: { color: '#888', fontStyle: 'italic' },
  placeItem: { 
    marginBottom: 15, 
    padding: 10, 
    backgroundColor: '#f9f9f9', 
    borderRadius: 8,
    borderLeftWidth: 4,
    borderLeftColor: '#4CAF50',
  },
  travelInfo: { backgroundColor: '#e3f2fd', padding: 8, borderRadius: 5, marginBottom: 5 },
  waitInfo: { backgroundColor: '#fff3e0', padding: 8, borderRadius: 5, marginBottom: 5 },
  infoText: { fontSize: 12, color: '#555' },
  placeDetails: { marginTop: 5 },
  placeTime: { fontSize: 16, fontWeight: 'bold', color: '#4CAF50' },
  placeName: { fontSize: 18, fontWeight: 'bold', color: '#333', marginVertical: 5 },
  placeInfo: { fontSize: 14, color: '#666', marginVertical: 2 },
  placeHours: { fontSize: 12, color: '#888', marginVertical: 2 },
  placeCost: { fontSize: 14, fontWeight: 'bold', color: '#ff9800', marginTop: 5 },
  mealBreaks: { 
    backgroundColor: '#fffde7', 
    padding: 12, 
    borderRadius: 8, 
    marginTop: 10 
  },
  mealTitle: { fontSize: 14, fontWeight: 'bold', marginBottom: 5 },
  mealText: { fontSize: 13, color: '#666', marginVertical: 2 },
  daySummary: { 
    backgroundColor: '#e8f5e9', 
    padding: 12, 
    borderRadius: 8, 
    marginTop: 10 
  },
  summaryTitle: { fontSize: 14, fontWeight: 'bold', marginBottom: 5 },
  summaryText: { fontSize: 13, color: '#333', marginVertical: 1 },
  tripSummary: { 
    backgroundColor: 'white', 
    margin: 10, 
    padding: 15, 
    borderRadius: 10,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
    marginBottom: 20,
  },
  tripTitle: { fontSize: 20, fontWeight: 'bold', marginBottom: 10, color: '#333' },
  budgetTitle: { fontSize: 16, fontWeight: 'bold', color: '#333', marginVertical: 5 },
  overBudget: { fontSize: 14, fontWeight: 'bold', color: '#f44336', marginTop: 8 },
  withinBudget: { fontSize: 14, fontWeight: 'bold', color: '#4CAF50', marginTop: 8 },
  error: { color: 'red', padding: 16, textAlign: 'center', fontSize: 16 },
  
  /* Feedback Styles */
  feedbackRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#ebebeb',
  },
  feedbackButton: {
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 20,
    backgroundColor: '#f0f0f0',
    marginRight: 8,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minWidth: 50,
  },
  feedbackSkip: {
    paddingHorizontal: 16,
  },
  feedbackActiveLike: {
    backgroundColor: '#007AFF',
  },
  feedbackActiveDislike: {
    backgroundColor: '#FF3B30',
  },
  feedbackActiveSkip: {
    backgroundColor: '#8E8E93',
  },
  feedbackIcon: {
    fontSize: 14,
  },
  feedbackText: {
    fontSize: 13,
    fontWeight: '600',
    color: '#555',
  },
  feedbackTextActive: {
    color: '#fff',
  },
});

export default ItineraryList;
// ...existing code...
