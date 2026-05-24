import math
from backend_app.agents.state.replanning_state import ReplanningState

class DayAssignmentAgent:
    """


    Assigns POIs to days based on coordinator's decision
    """
    def _distance_km(self, lat1, lon1, lat2, lon2):
        R = 6371  # Earth radius in km
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)

        a = (math.sin(dlat / 2) ** 2 +
            math.cos(math.radians(lat1)) *
            math.cos(math.radians(lat2)) *
            math.sin(dlon / 2) ** 2)

        return 2 * R * math.asin(math.sqrt(a))

    def _time_overlaps(self, start1, end1, start2, end2):
        return max(start1, start2) < min(end1, end2)

    def _is_weather_affecting_poi(self, poi, weather_events, poi_start_time):
        if "lat" not in poi or "lon" not in poi:
            return False

        poi_end_time = poi_start_time + poi.get("duration", 2.0)

        for w in weather_events:
            distance = self._distance_km(
                poi["lat"], poi["lon"],
                w["lat"], w["lon"]
            )

            if distance <= w["radius_km"]:
                if self._time_overlaps(
                    poi_start_time,
                    poi_end_time,
                    self._time_to_float(w["start_time"]),
                    self._time_to_float(w["end_time"])
                ):
                    return True

        return False

    def _time_to_float(self, time_str):
        h, m = map(int, time_str.split(":"))
        return h + m / 60
    def assign(self, state: ReplanningState):
        """
        Main assignment logic
        """
        print(f"\n{'='*60}")
        print(f"📅 DAY ASSIGNMENT AGENT - Action: {state['action']}")
        print(f"{'='*60}")

        action = state['action']

        # Route to appropriate handler
        if action == 'skip_and_pull_forward':
            return self._pull_poi_from_tomorrow(state)

        elif action == 'skip_and_weather_adjust':
            return self._pull_indoor_poi_from_tomorrow(state)

        elif action == 'extend_and_drop_pois':
            return self._drop_last_poi_today(state)

        elif action == 'extend_and_compress':
            return self._compress_remaining_pois(state)

        elif action == 'delay_and_drop_last_poi':
            return self._drop_last_poi_today(state)

        elif action == 'weather_swap_outdoor_indoor':
            return self._swap_outdoor_to_indoor(state)

        elif action == 'traffic_find_alternative_or_skip':
            return self._handle_traffic_alternative(state)

        elif action == 'full_replan_weather_and_traffic':
            return self._full_replan(state)

        elif action in ['no_change', 'skip_and_resequence', 'add_and_resequence',
                       'remove_and_rebalance', 'extend_and_resequence',
                       'delay_and_adjust_times', 'traffic_adjust_times']:
            # These actions don't need day reassignment, just resequencing
            print("✓ No day reassignment needed, will optimize routes")
            return state

        else:
            print(f"⚠️ Unknown action: {action}, no changes made")
            return state


    def _pull_poi_from_tomorrow(self, state: ReplanningState):
        """Pull any POI from tomorrow to fill today's gap"""
        print("\n📌 Pulling POI from tomorrow to today")

        future_pois = [
            p for p in state['remaining_pois']
            if p.get('day', state['current_day'] + 1) > state['current_day']
        ]

        if future_pois:
            target_poi_name = state.get('target_poi_name')
            best_poi = None
            
            if target_poi_name:
                matches = [p for p in future_pois if p['poi_name'].lower().strip() == target_poi_name.lower().strip()]
                if matches:
                    best_poi = matches[0]
                else:
                    # target was specified but not found in remaining_pois → it's a NEW external POI
                    # do NOT fall back to pulling a random high-rated POI
                    print(f"⚠️ target_poi_name '{target_poi_name}' not found in future POIs — skipping pull forward (new POI will be added via add_poi)")
                    return state
            
            if not best_poi:
                # No specific target requested → fallback to highest-rated from tomorrow
                tomorrow_pois = [p for p in future_pois if p.get('day') == state['current_day'] + 1]
                if tomorrow_pois:
                    best_poi = max(tomorrow_pois, key=lambda p: p.get('rating', 0))
                else:
                    best_poi = max(future_pois, key=lambda p: p.get('rating', 0))
                
            best_poi['day'] = state['current_day']
            best_poi['pulled_forward'] = True

            print(f"✓ Pulled '{best_poi['poi_name']}' to today")

            if 'changes' not in state:
                state['changes'] = {}
            state['changes']['pois_pulled_forward'] = [best_poi['poi_name']]
        else:
            print("⚠️ No POIs available in future schedule")

        return state


    def _pull_indoor_poi_from_tomorrow(self, state: ReplanningState):
        """Pull indoor POI from tomorrow (bad weather)"""
        print("\n🏠 Pulling INDOOR POI from tomorrow (bad weather)")

        future_pois = [
            p for p in state['remaining_pois']
            if p.get('day', state['current_day'] + 1) > state['current_day']
        ]

        # Filter for indoor POIs
        indoor_pois = [
            p for p in future_pois
            if not self._is_outdoor_poi(p)
        ]

        if indoor_pois:
            target_poi_name = state.get('target_poi_name')
            best_poi = None
            
            if target_poi_name:
                matches = [p for p in indoor_pois if p['poi_name'].lower().strip() == target_poi_name.lower().strip()]
                if matches:
                    best_poi = matches[0]
                else:
                    # target was specified but not found → it's a NEW external POI
                    # do NOT fall back to pulling a random high-rated indoor POI
                    print(f"⚠️ target_poi_name '{target_poi_name}' not found in indoor POIs — skipping pull forward (new POI will be added via add_poi)")
                    return state
                    
            if not best_poi:
                # No specific target requested → fallback to highest-rated indoor from tomorrow
                tomorrow_indoor = [p for p in indoor_pois if p.get('day') == state['current_day'] + 1]
                if tomorrow_indoor:
                    best_poi = max(tomorrow_indoor, key=lambda p: p.get('rating', 0))
                else:
                    best_poi = max(indoor_pois, key=lambda p: p.get('rating', 0))
                
            best_poi['day'] = state['current_day']
            best_poi['pulled_forward'] = True

            print(f"✓ Pulled indoor POI '{best_poi['poi_name']}' to today")

            if 'changes' not in state:
                state['changes'] = {}
            state['changes']['pois_pulled_forward'] = [best_poi['poi_name']]
        else:
            print("⚠️ No indoor POIs available")

        return state


    def _drop_last_poi_today(self, state: ReplanningState):
        """Drop the last (lowest priority) POI from today"""
        print("\n🗑️ Dropping lowest priority POI from today")

        today_pois = [
            p for p in state['remaining_pois']
            if p.get('day', state['current_day']) == state['current_day']
        ]

        if today_pois:
            # Find lowest rated POI
            lowest_poi = min(today_pois, key=lambda p: p.get('rating', 5.0))
            state['remaining_pois'].remove(lowest_poi)
            state['dropped_pois'].append(lowest_poi)

            print(f"✓ Dropped '{lowest_poi['poi_name']}' (rating: {lowest_poi.get('rating')})")

            if 'pois_dropped' not in state['changes']:
                state['changes']['pois_dropped'] = []
            state['changes']['pois_dropped'].append(lowest_poi['poi_name'])
        else:
            print("⚠️ No POIs to drop today")

        return state


    def _compress_remaining_pois(self, state: ReplanningState):
        """Compress visit durations for remaining POIs"""
        print("\n⏱️ Compressing visit durations")

        today_pois = [
            p for p in state['remaining_pois']
            if p.get('day', state['current_day']) == state['current_day']
        ]

        compression_factor = 0.8  # Reduce each visit by 20%

        for poi in today_pois:
            original_duration = poi.get('duration', 3.0)
            compressed_duration = original_duration * compression_factor
            poi['duration'] = compressed_duration
            poi['compressed'] = True

            print(f"✓ {poi['poi_name']}: {original_duration}h → {compressed_duration}h")

        state['changes']['compression_applied'] = True
        state['changes']['compression_factor'] = compression_factor

        return state


    # def _swap_outdoor_to_indoor(self, state: ReplanningState):
    #     """Swap outdoor POIs with indoor alternatives"""
    #     print("\n🔄 Swapping outdoor POIs to indoor alternatives")

    #     today_pois = [
    #         p for p in state['remaining_pois']
    #         if p.get('day', state['current_day']) == state['current_day']
    #     ]

    #     #outdoor_pois = [p for p in today_pois if self._is_outdoor_poi(p)]
    #     weather_events = state.get("weather_events", [])
    #     print("weather events",weather_events)
    #     for poi in today_pois:
    #       if self._is_outdoor_poi(poi):
    #           poi_start_time = self._time_to_float(
    #               poi.get("expected_start_time", state["current_time"])
    #           )

    #           if self._is_weather_affecting_poi(
    #               poi,
    #               weather_events,
    #               poi_start_time
    #           ):
    #               affected_outdoor_pois.append(poi)


    #     affected_outdoor_pois = []

    #     for poi in today_pois:
    #         if self._is_outdoor_poi(poi):
    #             if self._is_weather_affecting_poi(
    #                 poi,
    #                 weather_events,
    #                 self._time_to_float(
    #               poi.get("expected_start_time", state["current_time"])
    #           )
    #             ):
    #                 affected_outdoor_pois.append(poi)

    #     print("affected outdoor pois", affected_outdoor_pois)
    #     for poi in affected_outdoor_pois:
    #         poi["day"] = state["current_day"] + 1
    #         poi["rescheduled_due_to_weather"] = True

    #         print(f"✓ Weather-affected POI moved: {poi['poi_name']}")

    #     # Try to pull indoor POIs from tomorrow
    #     if affected_outdoor_pois:
    #         self._pull_indoor_poi_from_tomorrow(state)

    #     state['changes']['outdoor_pois_rescheduled'] = [p['poi_name'] for p in affected_outdoor_pois]

    #     return state

    def _swap_outdoor_to_indoor(self, state: ReplanningState):
        """Swap only WEATHER-AFFECTED outdoor POIs with indoor alternatives"""

        print("\n🔄 Swapping outdoor POIs to indoor alternatives")

        today_pois = [
            p for p in state["remaining_pois"]
            if p.get("day") == state["current_day"]
        ]

        # print(state)
        weather_events = state.get("weather_events", [])
        affected_outdoor_pois = []

        print("🌧 Weather events:", weather_events)

        for poi in today_pois:
            if not self._is_outdoor_poi(poi):
                continue

            # Determine POI visit start time
            poi_start_time = self._time_to_float(
                poi.get("expected_start_time", state["current_time"])
            )

            if self._is_weather_affecting_poi(
                poi,
                weather_events,
                poi_start_time
            ):
                affected_outdoor_pois.append(poi)

        print("⚠️ Affected outdoor POIs:",
              [p["poi_name"] for p in affected_outdoor_pois])

        # Move affected outdoor POIs to tomorrow
        for poi in affected_outdoor_pois:
            poi["day"] = state["current_day"] + 1
            poi["rescheduled_due_to_weather"] = True
            print(f"✓ Weather-affected POI moved: {poi['poi_name']}")

        # Pull indoor POI from tomorrow if needed
        if affected_outdoor_pois:
            self._pull_indoor_poi_from_tomorrow(state)

        state["changes"]["outdoor_pois_rescheduled"] = [
            p["poi_name"] for p in affected_outdoor_pois
        ]

        print("State after outdoor-indoor swap:")
        return state



    def _handle_traffic_alternative(self, state: ReplanningState):
        """Handle severe traffic - skip or find alternative"""
        print("\n🚦 Handling severe traffic")

        if state['remaining_pois']:
            next_poi = state['remaining_pois'][0]

            # Option 1: Skip this POI
            print(f"   Option: Skip '{next_poi['poi_name']}' due to traffic")
            state['remaining_pois'].remove(next_poi)
            state['dropped_pois'].append(next_poi)
            next_poi['dropped_reason'] = 'severe_traffic'

            if 'pois_dropped' not in state['changes']:
                state['changes']['pois_dropped'] = []
            state['changes']['pois_dropped'].append(next_poi['poi_name'])

            # Option 2: Find nearby alternative (in real implementation)
            print(f"   TODO: Find nearby alternative POI")

        return state


    def _full_replan(self, state: ReplanningState):
        """Complete replanning for major disruptions"""
        print("\n🔄 FULL REPLANNING triggered")

        # Move all outdoor POIs to future days
        remaining_pois = state['remaining_pois']

        for poi in remaining_pois:
            if poi.get('day', state['current_day']) == state['current_day']:
                if self._is_outdoor_poi(poi):
                    poi['day'] = state['current_day'] + 1
                    poi['rescheduled'] = True

        # Compress indoor POIs for today
        today_indoor = [
            p for p in remaining_pois
            if p.get('day', state['current_day']) == state['current_day']
            and not self._is_outdoor_poi(p)
        ]

        for poi in today_indoor:
            poi['duration'] = poi.get('duration', 3.0) * 0.7  # 30% compression
            poi['compressed'] = True

        state['changes']['full_replan'] = True

        return state


    def _is_outdoor_poi(self, poi):
        """Check if POI is outdoor"""
        outdoor_keywords = ['waterfall', 'trek', 'park', 'beach', 'hiking', 'outdoor', 'garden', 'view']
        name = poi.get('poi_name', '').lower()
        category = poi.get('category', '').lower()

        for keyword in outdoor_keywords:
            if keyword in name or keyword in category:
                return True

        return False