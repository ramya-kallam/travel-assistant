// // components/PlaceCard.js
// import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
// import { COLORS } from './colors';

// export default function PlaceCard({ place, isCurrent = false, wasChanged = false }) {
//   const { poi_name, startTime, endTime, duration, rating, category, compressed, pulled_forward, rescheduled } = place;
//   // Temporary debug in PlaceCard
//   console.log('PlaceCard received:', JSON.stringify(place, null, 2));
//   const changed = wasChanged || compressed || pulled_forward || rescheduled;

//   return (
//     <TouchableOpacity
//       style={[
//         styles.container,
//         isCurrent && styles.current,
//         changed && styles.changed,
//       ]}
//     >
//       <View style={styles.timeColumn}>
//         <Text style={styles.time}>{startTime} – {endTime}</Text>
//         <Text style={styles.duration}>{duration}h</Text>
//       </View>

//       <View style={styles.infoColumn}>
//         <Text style={[styles.name, isCurrent && styles.currentName]}>{poi_name}</Text>
        
//         <View style={styles.meta}>
//           {/* <Text style={styles.rating}>⭐ {rating.toFixed(1)}</Text> */}
//           <Text style={styles.category}> • {category}</Text>
//         </View>

//         {changed && <Text style={styles.changedText}>Updated</Text>}
//       </View>
//     </TouchableOpacity>
//   );
// }

// const styles = StyleSheet.create({
//   container: {
//     flexDirection: 'row',
//     backgroundColor: '#FFFFFF',
//     borderRadius: 12,
//     padding: 16,
//     marginVertical: 6,
//     borderWidth: 1,
//     borderColor: '#E5E5EA',
//   },
//   current: {
//     borderColor: COLORS.primary,
//     borderWidth: 2,
//     backgroundColor: '#F0F8FF',
//   },
//   changed: {
//     borderColor: COLORS.accent,
//     backgroundColor: '#FFF9F0',
//   },
//   timeColumn: {
//     width: 80,
//     alignItems: 'center',
//   },
//   time: {
//     fontWeight: '600',
//     fontSize: 15,
//   },
//   duration: {
//     fontSize: 13,
//     color: COLORS.gray,
//     marginTop: 2,
//   },
//   infoColumn: {
//     flex: 1,
//     marginLeft: 16,
//   },
//   name: {
//     fontSize: 17,
//     fontWeight: '600',
//     marginBottom: 4,
//   },
//   currentName: {
//     color: COLORS.primary,
//   },
//   meta: {
//     flexDirection: 'row',
//     alignItems: 'center',
//   },
//   rating: {
//     fontSize: 14,
//     color: '#FF9500',
//   },
//   category: {
//     fontSize: 14,
//     color: COLORS.gray,
//   },
//   changedText: {
//     fontSize: 12,
//     color: COLORS.accent,
//     marginTop: 6,
//     fontWeight: '500',
//   },
// });

// PlaceCard.js
import { StyleSheet, Text, View, TouchableOpacity, ActivityIndicator } from 'react-native';
import { useState } from 'react';
import { COLORS } from './colors'; // adjust path
import { submitFeedback } from './lib/api';

const PlaceCard = ({ place, isCurrent = false, wasChanged = false, tripId, userId }) => {
  const [feedbackState, setFeedbackState] = useState(null); // 'like', 'dislike', 'skip', or null
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Guard against missing/invalid place
  if (!place || typeof place !== 'object') {
    return (
      <View style={styles.fallbackCard}>
        <Text style={styles.fallbackText}>Invalid place data</Text>
      </View>
    );
  }

  // Normalize keys – support both "name" and "poi_name"
  const displayName = place.name || place.poi_name || 'Unnamed Place';
  
  // Safely convert numbers (fallback to 0 or '—')
  const duration = Number(place.duration) || 0;
  const rating   = Number(place.rating)   || 0;

  // Flags – default to false if missing
  const isCompressed    = !!place.compressed;
  const isPulledForward = !!place.pulled_forward;
  const isRescheduled   = !!place.rescheduled;
  const isChanged       = wasChanged || isCompressed || isPulledForward || isRescheduled;

  const handleFeedback = async (type) => {
    if (!tripId || !userId) {
      console.warn('Cannot auto-submit feedback: Missing tripId or userId', {tripId, userId});
      setFeedbackState(type); // just UI state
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
    <View style={[
      styles.card,
      isCurrent && styles.currentCard,
      isChanged && styles.changedCard,
    ]}>
      {/* Name */}
      <Text style={styles.name}>{displayName}</Text>

      {/* Time range */}
      <Text style={styles.time}>
        {place.startTime || '—'} – {place.endTime || '—'}
      </Text>

      {/* Duration & Rating */}
      <View style={styles.detailsRow}>
        <Text style={styles.detail}>
          {duration > 0 ? `${duration.toFixed(1)} h` : '—'}
        </Text>
        <Text style={styles.detail}>
          Rating: {rating > 0 ? `${rating.toFixed(1)} ★` : '—'}
        </Text>
      </View>

      {/* Category if present */}
      {place.category && (
        <Text style={styles.category}>{place.category}</Text>
      )}

      {/* Change indicator */}
      {isChanged && (
        <View style={styles.changedBadge}>
          <Text style={styles.badgeText}>
            {isRescheduled ? 'Rescheduled' : isPulledForward ? 'Pulled Forward' : 'Changed'}
          </Text>
        </View>
      )}

      {/* Feedback Row */}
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
           <ActivityIndicator size="small" color={COLORS.primary} style={{marginLeft: 8}} />
        )}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    marginVertical: 8,
    borderWidth: 1,
    borderColor: '#eee',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 4,
    elevation: 2,
  },
  currentCard: {
    borderColor: COLORS.primary,
    borderWidth: 2,
  },
  changedCard: {
    backgroundColor: '#fff8e1',
    borderColor: '#ffb74d',
  },
  name: {
    fontSize: 18,
    fontWeight: 'bold',
    color: COLORS.dark,
    marginBottom: 6,
  },
  time: {
    fontSize: 15,
    color: COLORS.gray,
    marginBottom: 6,
  },
  detailsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginVertical: 4,
  },
  detail: {
    fontSize: 14,
    color: COLORS.dark,
  },
  category: {
    fontSize: 13,
    color: COLORS.gray,
    marginTop: 6,
    fontStyle: 'italic',
  },
  changedBadge: {
    position: 'absolute',
    top: 12,
    right: 12,
    backgroundColor: '#ffb74d',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
  },
  badgeText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: '600',
  },
  fallbackCard: {
    backgroundColor: '#ffebee',
    padding: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  fallbackText: {
    color: '#c62828',
    fontWeight: '500',
  },
  feedbackRow: {
    flexDirection: 'row',
    marginTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#f0f0f0',
    paddingTop: 12,
    alignItems: 'center',
  },
  feedbackButton: {
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 16,
    backgroundColor: '#f5f5f5',
    marginRight: 8,
    flexDirection: 'row',
    alignItems: 'center',
  },
  feedbackSkip: {
    marginLeft: 'auto',
    marginRight: 0,
    backgroundColor: '#e0e0e0',
  },
  feedbackIcon: {
    fontSize: 16,
  },
  feedbackText: {
    fontSize: 14,
    fontWeight: '500',
    color: '#555',
  },
  feedbackTextActive: {
    color: '#fff',
  },
  feedbackActiveLike: {
    backgroundColor: '#4caf50',
  },
  feedbackActiveDislike: {
    backgroundColor: '#f44336',
  },
  feedbackActiveSkip: {
    backgroundColor: '#757575',
  },
});

export default PlaceCard;