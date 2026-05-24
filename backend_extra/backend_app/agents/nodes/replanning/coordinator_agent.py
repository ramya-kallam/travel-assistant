# ============================================
# ENHANCED COORDINATOR AGENT
# ============================================

from datetime import datetime
from backend_app.agents.state.replanning_state import ReplanningState
from backend_app.agents.tools.weather_tool import check_weather
from backend_app.agents.tools.traffic_tool import check_traffic

class CoordinatorAgent:
    """
    Coordinator that handles ALL replanning scenarios:
    - User actions: skip, extend, delay, add, remove
    - External conditions: weather, traffic
    """

    def __init__(self):
        self.tools = {
            'check_weather': check_weather,
            'check_traffic': check_traffic
        }


    def coordinate(self, state: ReplanningState):
        """
        Main coordination logic - routes to appropriate handler
        """
        print(f"\n{'='*60}")
        print(f"🤖 COORDINATOR AGENT - Event: {state['event_type']}")
        print(f"{'='*60}")

        event_type = state['event_type']
        print(f"Event type: {event_type}")
        # Route to appropriate handler
        if event_type == 'skip_poi':
            return self._handle_skip_poi(state)

        elif event_type == 'extend_visit':
            return self._handle_extend_visit(state)

        elif event_type == 'delay':
            return self._handle_delay(state)

        elif event_type == 'add_poi':
            return self._handle_add_poi(state)

        elif event_type == 'remove_poi':
            return self._handle_remove_poi(state)

        elif event_type == 'weather_change':
            return self._handle_weather_change(state)

        elif event_type == 'traffic_detected':
            return self._handle_traffic(state)

        elif event_type == 'check_conditions':
            return self._handle_check_conditions(state)

        else:
            print(f"❌ Unknown event type: {event_type}")
            state['severity'] = 'MINOR'
            state['action'] = 'no_change'
            return state


    # ========================================
    # USER ACTION HANDLERS
    # ========================================

    def _handle_skip_poi(self, state: ReplanningState):
        """
        User skips a POI
        """
        print("handling skip poi")
        poi_name = state['event_data'].get('poi_name')
        print(f"\n🚫 User skipping POI: {poi_name}")

        # Find and remove POI
        remaining_pois = state['remaining_pois']
        skipped_poi = None

        for poi in remaining_pois:
            if poi['poi_name'] == poi_name:
                skipped_poi = poi
                break

        if skipped_poi:
            remaining_pois.remove(skipped_poi)
            state['dropped_pois'].append(skipped_poi)

            # Calculate time saved
            time_saved = skipped_poi.get('duration', 3.0)
            travel_time = 0.5  # Approximate
            total_saved = time_saved + travel_time

            print(f"✓ Time saved: {total_saved} hours")

            # Check if we can pull POI from tomorrow
            can_pull_forward = total_saved >= 3.0  # Need 3+ hours

            if can_pull_forward and len(remaining_pois) > 0:
                # Check weather before pulling outdoor POI
                weather = self._check_weather_for_location(state['current_location'])

                if weather and not weather['is_outdoor_friendly']:
                    print("⚠️ Bad weather - only pulling indoor POIs")
                    # Filter for indoor POIs
                    state['weather_check_result'] = weather
                    state['severity'] = 'MODERATE'
                    state['action'] = 'skip_and_weather_adjust'
                else:
                    state['severity'] = 'MODERATE'
                    state['action'] = 'skip_and_pull_forward'
            else:
                state['severity'] = 'MINOR'
                state['action'] = 'skip_and_resequence'

            state['reason'] = f"Skipped {poi_name}, saved {total_saved}h"
            state['changes'] = {
                'pois_dropped': [poi_name],
                'time_saved': total_saved
            }
        else:
            print(f"❌ POI not found: {poi_name}")
            state['severity'] = 'MINOR'
            state['action'] = 'no_change'

        return state


    def _handle_extend_visit(self, state: ReplanningState):
        """
        User wants to extend current visit
        """
        poi_name = state['event_data'].get('poi_name')
        extra_time = state['event_data'].get('extra_hours', 1.0)

        print(f"\n⏱️ User extending visit at {poi_name} by {extra_time}h")

        time_left = state['time_left_today']

        if extra_time > time_left:
            print(f"⚠️ Not enough time today ({time_left}h left)")
            state['severity'] = 'MAJOR'
            state['action'] = 'extend_and_drop_pois'
            state['reason'] = f"Extended {poi_name} by {extra_time}h, need to drop POIs"
        elif extra_time > (time_left * 0.5):
            print(f"⚠️ Using {(extra_time/time_left)*100:.0f}% of remaining time")
            state['severity'] = 'MODERATE'
            state['action'] = 'extend_and_compress'
            state['reason'] = f"Extended {poi_name} by {extra_time}h, compressing schedule"
        else:
            print(f"✓ Extension fits in schedule")
            state['severity'] = 'MINOR'
            state['action'] = 'extend_and_resequence'
            state['reason'] = f"Extended {poi_name} by {extra_time}h"

        # Update time left
        state['time_left_today'] -= extra_time
        state['changes'] = {
            'poi_extended': poi_name,
            'extra_time': extra_time,
            'time_remaining': state['time_left_today']
        }

        return state


    # def _handle_delay(self, state: ReplanningState):
    #     """
    #     User is delayed (generic delay, not traffic-specific)
    #     """
    #     delay_minutes = state['event_data'].get('delay_minutes', 30)
    #     delay_hours = delay_minutes / 60.0
    #     reason = state['event_data'].get('reason', 'Unknown delay')

    #     print(f"\n⏰ User delayed by {delay_minutes} minutes ({reason})")

    #     # Check if delay is due to traffic
    #     if 'traffic' in reason.lower():
    #         print("🚗 Delay is traffic-related, checking traffic conditions...")
    #         return self._handle_traffic(state)

    #     time_left = state['time_left_today']
    #     impact_ratio = delay_hours / time_left if time_left > 0 else 1.0

    #     if impact_ratio > 0.4:  # Delay is 40%+ of remaining time
    #         print(f"⚠️ MAJOR delay: {impact_ratio*100:.0f}% of remaining time")
    #         state['severity'] = 'MAJOR'
    #         state['action'] = 'delay_and_drop_last_poi'
    #     elif impact_ratio > 0.2:  # 20-40% impact
    #         print(f"⚠️ MODERATE delay: {impact_ratio*100:.0f}% of remaining time")
    #         state['severity'] = 'MODERATE'
    #         state['action'] = 'delay_and_compress'
    #     else:
    #         print(f"✓ MINOR delay: {impact_ratio*100:.0f}% of remaining time")
    #         state['severity'] = 'MINOR'
    #         state['action'] = 'delay_and_adjust_times'

    #     state['time_left_today'] -= delay_hours
    #     state['changes'] = {
    #         'delay_minutes': delay_minutes,
    #         'time_remaining': state['time_left_today'],
    #         'reason': reason
    #     }

    #     return state

    def _handle_delay(self, state: ReplanningState):
        delay_minutes = state['event_data'].get('delay_minutes', 30)
        delay_hours = delay_minutes / 60.0
        reason = state['event_data'].get('reason', 'Unknown delay')

        print(f"\n⏰ User delayed by {delay_minutes} minutes ({reason})")

        # Human-readable message
        state['user_message'] = f"You were delayed by {delay_minutes} minutes due to {reason.lower()}."

        # If traffic-related, delegate
        if 'traffic' in reason.lower():
            print("🚗 Delay is traffic-related, checking traffic conditions...")
            return self._handle_traffic(state)

        time_left = state['time_left_today']
        impact_ratio = delay_hours / time_left if time_left > 0 else 1.0

        if impact_ratio > 0.4:
            state['severity'] = 'MAJOR'
            state['action'] = 'delay_and_drop_last_poi'
            state['system_action_message'] = (
                "This delay significantly impacts your day. "
                "The last activity has been removed to keep your schedule realistic."
            )
        elif impact_ratio > 0.2:
            state['severity'] = 'MODERATE'
            state['action'] = 'delay_and_compress'
            state['system_action_message'] = (
                "Your schedule has been compressed to accommodate the delay."
            )
        else:
            state['severity'] = 'MINOR'
            state['action'] = 'delay_and_adjust_times'
            state['system_action_message'] = (
                "Your timings have been slightly adjusted to account for the delay."
            )

        state['time_left_today'] -= delay_hours
        state['changes'] = {
            'delay_minutes': delay_minutes,
            'time_remaining': state['time_left_today'],
            'reason': reason
        }

        return state

    def _handle_add_poi(self, state: ReplanningState):
        """
        User wants to add a new POI
        """
        new_poi = state['event_data'].get('new_poi')

        print(f"\n➕ User adding POI: {new_poi.get('poi_name')}")

        poi_duration = new_poi.get('duration', 2.0)
        time_left = state['time_left_today']

        # Check if POI fits today
        if poi_duration <= time_left:
            print(f"✓ POI fits in today's schedule ({poi_duration}h needed, {time_left}h available)")

            # Check weather if outdoor POI
            if self._is_outdoor_poi(new_poi):
                weather = self._check_weather_for_location(state['current_location'])
                if weather and not weather['is_outdoor_friendly']:
                    print(f"⚠️ Warning: {new_poi['poi_name']} is outdoor but weather is {weather['condition']}")
                    state['weather_check_result'] = weather
                    state['action'] = 'add_poi_with_weather_warning'
                    state['severity'] = 'MODERATE'
                else:
                    state['action'] = 'add_and_resequence'
                    state['severity'] = 'MINOR'
            else:
                state['action'] = 'add_and_resequence'
                state['severity'] = 'MINOR'

            # Add to remaining POIs
            state['remaining_pois'].insert(0, new_poi)  # Add at front
            state['time_left_today'] -= poi_duration

        else:
            print(f"⚠️ POI doesn't fit today ({poi_duration}h needed, {time_left}h available)")
            print(f"   Will schedule for tomorrow")
            state['severity'] = 'MODERATE'
            state['action'] = 'add_to_next_day'

            # Add to next day
            new_poi['day'] = state['current_day'] + 1
            state['remaining_pois'].append(new_poi)

        state['changes'] = {
            'poi_added': new_poi['poi_name'],
            'duration': poi_duration,
            'scheduled_day': new_poi.get('day', state['current_day'])
        }

        return state


    def _handle_remove_poi(self, state: ReplanningState):
        """
        User wants to remove a POI from future schedule
        """
        poi_name = state['event_data'].get('poi_name')

        print(f"\n🗑️ User removing POI: {poi_name}")

        # Similar to skip, but proactive
        remaining_pois = state['remaining_pois']
        removed_poi = None

        for poi in remaining_pois:
            if poi['poi_name'] == poi_name:
                removed_poi = poi
                break

        if removed_poi:
            remaining_pois.remove(removed_poi)
            state['dropped_pois'].append(removed_poi)

            time_freed = removed_poi.get('duration', 3.0)

            print(f"✓ Removed {poi_name}, freed {time_freed}h")

            state['severity'] = 'MINOR'
            state['action'] = 'remove_and_rebalance'
            state['changes'] = {
                'pois_removed': [poi_name],
                'time_freed': time_freed
            }
        else:
            print(f"❌ POI not found: {poi_name}")
            state['severity'] = 'MINOR'
            state['action'] = 'no_change'

        return state


    # ========================================
    # EXTERNAL CONDITION HANDLERS
    # ========================================

    # def _handle_weather_change(self, state: ReplanningState):
    #     """
    #     Weather has changed (automatic or manual trigger)
    #     """
    #     print(f"\n🌦️ Weather change detected")

    #     # Check weather at current location
    #     weather = self._check_weather_for_location(state['current_location'])

    #     print(weather)
    #     if not weather:
    #         print("❌ Could not get weather data")
    #         state['severity'] = 'MINOR'
    #         state['action'] = 'no_change'
    #         return state

    #     state['weather_check_result'] = weather
    #     state['weather'] = weather

    #     print(f"   Condition: {weather['condition']}")
    #     print(f"   Temperature: {weather['temperature']}°C")
    #     print(f"   Outdoor friendly: {weather['is_outdoor_friendly']}")

    #     is_outdoor_friendly = weather['is_outdoor_friendly']

    #     if not is_outdoor_friendly:
    #         # Bad weather - need to adjust outdoor POIs
    #         outdoor_pois_today = [
    #             poi for poi in state['remaining_pois']
    #             if poi.get('day', state['current_day']) == state['current_day']
    #             and self._is_outdoor_poi(poi)
    #         ]

    #         if outdoor_pois_today:
    #             print(f"⚠️ Found {len(outdoor_pois_today)} outdoor POIs scheduled for today")
    #             state['severity'] = 'MAJOR'
    #             state['action'] = 'weather_swap_outdoor_indoor'
    #             state['reason'] = f"Bad weather ({weather['condition']}), swapping outdoor POIs"
    #             state['changes'] = {
    #                 'outdoor_pois_affected': [p['poi_name'] for p in outdoor_pois_today],
    #                 'weather_condition': weather['condition']
    #             }
    #         else:
    #             print(f"✓ No outdoor POIs affected")
    #             state['severity'] = 'MINOR'
    #             state['action'] = 'no_change'
    #     else:
    #         print(f"✓ Weather is good")
    #         state['severity'] = 'MINOR'
    #         state['action'] = 'no_change'

    #     return state
    def _handle_weather_change(self, state: ReplanningState):
        print(f"\n🌦️ Weather change detected")

        # ── Use injected demo event data if present ──
        event_data = state.get('weather_check_result', {})
        weatherr = state.get('weather')  # Check if weather data is already in state (from event injection)
        print(f"Event data for weather change: {event_data}")
        print(f"Existing weather in state: {weatherr}")
        if event_data and event_data.get('severity'):
            condition = event_data['severity'] 
            intensity = event_data.get('intensity', 'moderate')
            
            bad_conditions = ['heavy_rain', 'rain', 'storm', 'snow', 'thunderstorm', 'hail']
            is_outdoor_friendly = condition not in bad_conditions
            
            weather = {
                'condition': condition,
                'temperature': event_data.get('temperature', 15),
                'is_outdoor_friendly': is_outdoor_friendly,
                'description': condition.replace('_', ' '),
                'humidity': event_data.get('humidity', 80),
            }
            print(f"   Using injected event data: {condition}")
        else:
            # ── Fall back to real API ──
            weather = self._check_weather_for_location(state['current_location'])
            if not weather:
                print("❌ Could not get weather data")
                state['severity'] = 'MINOR'
                state['action'] = 'no_change'
                return state

        print(weather)

        state['weather_check_result'].update(weather)
        state['weather_events'] = state.get('weather_events', []) + [event_data]  # Append to weather events list

        print(f"   Condition: {weather['condition']}")
        print(f"   Temperature: {weather['temperature']}°C")
        print(f"   Outdoor friendly: {weather['is_outdoor_friendly']}")

        is_outdoor_friendly = weather['is_outdoor_friendly']

        if not is_outdoor_friendly:
            # Bad weather - need to adjust outdoor POIs
            outdoor_pois_today = [
                poi for poi in state['remaining_pois']
                if poi.get('day', state['current_day']) == state['current_day']
                and self._is_outdoor_poi(poi)
            ]

            if outdoor_pois_today:
                print(f"⚠️ Found {len(outdoor_pois_today)} outdoor POIs scheduled for today")
                state['severity'] = 'MAJOR'
                state['action'] = 'weather_swap_outdoor_indoor'
                state['reason'] = f"Bad weather ({weather['condition']}), swapping outdoor POIs"
                state['changes'] = {
                    'outdoor_pois_affected': [p['poi_name'] for p in outdoor_pois_today],
                    'weather_condition': weather['condition']
                }
            else:
                print(f"✓ No outdoor POIs affected")
                state['severity'] = 'MINOR'
                state['action'] = 'no_change'
        else:
            print(f"✓ Weather is good")
            state['severity'] = 'MINOR'
            state['action'] = 'no_change'

        return state


    # rest of the method stays exactly the same...

    # def _handle_traffic(self, state: ReplanningState):
    #     """
    #     Traffic delay detected
    #     """
    #     print(f"\n🚗 Traffic check requested")

    #     remaining_pois = state['remaining_pois']

    #     if not remaining_pois:
    #         print("❌ No remaining POIs to check traffic for")
    #         state['severity'] = 'MINOR'
    #         state['action'] = 'no_change'
    #         return state

    #     # Get next POI
    #     next_poi = remaining_pois[0]

    #     # Check traffic to next POI
    #     traffic = self._check_traffic_to_poi(
    #         state['current_location'],
    #         next_poi
    #     )

    #     if not traffic:
    #         print("❌ Could not get traffic data")
    #         state['severity'] = 'MINOR'
    #         state['action'] = 'no_change'
    #         return state

    #     state['traffic_check_result'] = traffic
    #     state['traffic'] = traffic

    #     print(f"   Condition: {traffic['traffic_condition']}")
    #     print(f"   Delay: {traffic['delay_minutes']} minutes")
    #     print(f"   Normal time: {traffic['normal_duration_minutes']} min")
    #     print(f"   With traffic: {traffic['traffic_duration_minutes']} min")

    #     delay_minutes = traffic['delay_minutes']
    #     traffic_condition = traffic['traffic_condition']

    #     if traffic_condition in ['severe', 'heavy']:
    #         if delay_minutes > 45:
    #             print(f"⚠️ MAJOR traffic delay: {delay_minutes} minutes")
    #             state['severity'] = 'MAJOR'
    #             state['action'] = 'traffic_find_alternative_or_skip'
    #             state['reason'] = f"Severe traffic ({delay_minutes} min delay)"
    #         else:
    #             print(f"⚠️ MODERATE traffic delay: {delay_minutes} minutes")
    #             state['severity'] = 'MODERATE'
    #             state['action'] = 'traffic_adjust_times'
    #             state['reason'] = f"Heavy traffic ({delay_minutes} min delay)"

    #         # Update time left
    #         state['time_left_today'] -= (delay_minutes / 60.0)

    #         state['changes'] = {
    #             'traffic_condition': traffic_condition,
    #             'delay_minutes': delay_minutes,
    #             'affected_poi': next_poi['poi_name']
    #         }
    #     else:
    #         print(f"✓ Traffic is acceptable")
    #         state['severity'] = 'MINOR'
    #         state['action'] = 'no_change'

    #     return state

    def _handle_traffic(self, state: ReplanningState):
        print(f"\n🚗 Traffic check requested")

        # ── USE MOCK DATA IF PROVIDED ──
        injected_traffic = state.get("traffic_check_result")
        remaining_pois = state['remaining_pois']
        next_poi = remaining_pois[0]

        event_data = state.get('event_data', {})
        departure_time = event_data.get('departure_time', 'now')

        if injected_traffic and injected_traffic.get("traffic_condition"):
            print("   Using injected traffic data (mock)")
            traffic = injected_traffic
        else:
            # ── FALL BACK TO REAL API ──
            if not remaining_pois:
                state['severity'] = 'MINOR'
                state['action'] = 'no_change'
                return state

            traffic = self._check_traffic_to_poi(
                state['current_location'],
                next_poi,
                departure_time=departure_time
            )

            if not traffic:
                state['severity'] = 'MINOR'
                state['action'] = 'no_change'
                return state
            
        state['traffic'] = traffic

        delay_minutes = traffic['delay_minutes']
        traffic_condition = traffic['traffic_condition']

        state['user_message'] = (
            f"There is {traffic_condition} traffic on the way to {next_poi['poi_name']} "
            f"causing a {delay_minutes} minute delay."
        )

        if traffic_condition in ['severe', 'heavy']:
            if delay_minutes > 45:
                state['severity'] = 'MAJOR'
                state['action'] = 'traffic_find_alternative_or_skip'
                state['system_action_message'] = (
                    "Due to severe traffic, an alternative route or activity will be selected."
                )
            else:
                state['severity'] = 'MODERATE'
                state['action'] = 'traffic_adjust_times'
                state['system_action_message'] = (
                    "Your schedule has been adjusted to account for traffic delays."
                )
                
                # Apply time compression to remaining POIs to absorb the delay
                delay_hours = delay_minutes / 60.0
                flexible_pois = [p for p in state['remaining_pois'] if not p.get('locked')]
                if flexible_pois and delay_hours > 0:
                    total_duration = sum(p.get('duration', 3.0) for p in flexible_pois)
                    for poi in flexible_pois:
                        orig_dur = poi.get('duration', 3.0)
                        # Proportional deduction, e.g. a 4h POI loses more than a 2h POI
                        deduction = delay_hours * (orig_dur / total_duration)
                        # Don't compress more than 30% of original time
                        if deduction > orig_dur * 0.3:
                            deduction = orig_dur * 0.3
                        poi['duration'] = round(orig_dur - deduction, 1)
                        poi['compressed'] = True

            state['time_left_today'] -= (delay_minutes / 60.0)
            state['changes'] = {
                'traffic_condition': traffic_condition,
                'delay_minutes': delay_minutes,
                'affected_poi': next_poi['poi_name']
            }
        else:
            state['severity'] = 'MINOR'
            state['action'] = 'no_change'
            state['system_action_message'] = "Traffic is normal. No changes were made."

        return state

    def _handle_check_conditions(self, state: ReplanningState):
        """
        Proactive check of both weather and traffic
        """
        print(f"\n🔍 Checking all conditions (weather + traffic)")

        # Check weather
        weather = self._check_weather_for_location(state['current_location'])
        state['weather_check_result'] = weather
        state['weather'] = weather

        # Check traffic to next POI
        if state['remaining_pois']:
            traffic = self._check_traffic_to_poi(
                state['current_location'],
                state['remaining_pois'][0]
            )
            state['traffic_check_result'] = traffic
            state['traffic'] = traffic
        else:
            traffic = None

        # Analyze combined impact
        is_bad_weather = weather and not weather['is_outdoor_friendly']
        is_bad_traffic = traffic and traffic['traffic_condition'] in ['heavy', 'severe']

        if is_bad_weather and is_bad_traffic:
            print(f"⚠️ CRITICAL: Bad weather AND heavy traffic")
            state['severity'] = 'MAJOR'
            state['action'] = 'full_replan_weather_and_traffic'
            state['reason'] = f"Bad weather ({weather['condition']}) + heavy traffic"
        elif is_bad_weather:
            print(f"⚠️ Bad weather detected")
            state['severity'] = 'MODERATE'
            state['action'] = 'weather_swap_outdoor_indoor'
        elif is_bad_traffic:
            print(f"⚠️ Heavy traffic detected")
            state['severity'] = 'MODERATE'
            state['action'] = 'traffic_adjust_times'
        else:
            print(f"✓ All conditions good")
            state['severity'] = 'MINOR'
            state['action'] = 'no_change'

        return state


    # ========================================
    # HELPER METHODS
    # ========================================

    def _check_weather_for_location(self, location):
        """Check weather at a location"""
        try:
            result = check_weather.invoke({
                'latitude': location['lat'],
                'longitude': location['lon']
            })
            return result
        except Exception as e:
            print(f"⚠️ Weather check failed: {e}")
            return None


    def _check_traffic_to_poi(self, origin, destination, departure_time='now'):
        """Check traffic to a POI"""
        try:
            result = check_traffic.invoke({
                'origin_lat': origin['lat'],
                'origin_lon': origin['lon'],
                'dest_lat': destination.get('lat', 32.25),
                'dest_lon': destination.get('lon', 77.20),
                'departure_time': departure_time
            })
            return result
        except Exception as e:
            print(f"⚠️ Traffic check failed: {e}")
            return None


    def _is_outdoor_poi(self, poi):
        """Check if POI is outdoor"""
        outdoor_keywords = ['waterfall', 'trek', 'park', 'beach', 'hiking', 'outdoor', 'garden', 'view']

        name = poi.get('poi_name', '').lower()
        category = poi.get('category', '').lower()

        for keyword in outdoor_keywords:
            if keyword in name or keyword in category:
                return True

        return False