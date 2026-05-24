from backend_app.agents.state.replanning_state import ReplanningState
from backend_app.agents.nodes.replanning.dayassignment_agent import DayAssignmentAgent
from backend_app.agents.nodes.replanning.coordinator_agent import CoordinatorAgent
from datetime import datetime

class RouteOptimizerAgent:
    """
    Optimizes routes for each day
    """

    def optimize(self, state: ReplanningState):
        """
        Optimize routes for all days
        """
        now = state.get('current_time')
        print(f"\n{'='*60}")
        print(f"🗺️ ROUTE OPTIMIZER AGENT")
        print(f"{'='*60}")

        # Group POIs by day
        pois_by_day = {}
        for poi in state['remaining_pois']:
            day = poi.get('day', state['current_day'])
            if day not in pois_by_day:
                pois_by_day[day] = []
            pois_by_day[day].append(poi)

        # Optimize each day
        optimized_days = []
        for day, pois in sorted(pois_by_day.items()):
            print(f"\n📍 Optimizing Day {day} ({len(pois)} POIs)")

            if not pois:
                continue

            # Pass current_location only for the current day
            start_loc = state.get('current_location') if day == state.get('current_day') else None
            
            # Geographic optimization
            locked_pois = [p for p in pois if p.get('locked')]
            flexible_pois = [p for p in pois if not p.get('locked')]

            # PRESERVE ORDER FOR TRAFFIC ADJUSTMENTS
            if 'adjust_times' in state.get('action', ''):
                optimized_flexible = flexible_pois
            else:
                optimized_flexible = self._greedy_optimize(flexible_pois, start_loc)
                
            optimized_sequence = locked_pois + optimized_flexible

            # Create day structure
            day_structure = {
                'dayNumber': day,
                'places': self._format_pois(optimized_sequence, day, state),
                'summary': {
                    'totalPlaces': len(optimized_sequence),
                    'totalDistance': self._calculate_total_distance(optimized_sequence),
                    'totalTime': sum(p.get('duration', 3.0) for p in optimized_sequence)
                }
            }

            optimized_days.append(day_structure)

            for poi in optimized_sequence:
                print(f"   ✓ {poi['poi_name']} ({poi.get('duration', 3.0)}h)")

        # Create new itinerary
        state['new_itinerary'] = {
            'days': optimized_days,
            'summary': {
                'totalDays': len(optimized_days),
                'totalPlaces': sum(len(d['places']) for d in optimized_days),
                'optimized': True
            }
        }

        state['replanning_timestamp'] = datetime.now().isoformat()

        print(f"\n✅ Route optimization complete")

        return state


    def _haversine_distance(self, lat1, lon1, lat2, lon2):
        import math
        R = 6371  # Earth radius in km
        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        return R * c

    def _greedy_optimize(self, pois, current_location=None):
        """Optimize route using Nearest Neighbor algorithm based on geographic distance."""
        if not pois:
            return []

        # Ensure we have a valid starting point
        start_lat, start_lon = None, None
        if current_location and 'lat' in current_location and 'lon' in current_location:
            start_lat = current_location.get('lat')
            start_lon = current_location.get('lon')

        unvisited = list(pois)
        route = []

        # Start from the current location if available, otherwise use the first POI
        if start_lat is not None and start_lon is not None:
            current_lat, current_lon = start_lat, start_lon
        else:
            first_poi = unvisited.pop(0)
            route.append(first_poi)
            current_lat = first_poi.get('lat', 0)
            current_lon = first_poi.get('lon', 0)

        # Nearest neighbor loop
        while unvisited:
            best_idx = -1
            best_dist = float('inf')
            
            for i, poi in enumerate(unvisited):
                poi_lat = poi.get('lat', 0)
                poi_lon = poi.get('lon', 0)
                
                if poi_lat == 0 and poi_lon == 0:
                    # Missing coordinates, push to end
                    dist = 9999.0
                else:
                    dist = self._haversine_distance(current_lat, current_lon, poi_lat, poi_lon)
                
                if dist < best_dist:
                    best_dist = dist
                    best_idx = i
            
            next_poi = unvisited.pop(best_idx)
            route.append(next_poi)
            
            # Update current coordinates
            current_lat = next_poi.get('lat', current_lat)
            current_lon = next_poi.get('lon', current_lon)

        return route


    def _format_pois(self, pois, day, state):
        formatted = []

        if day == state.get('current_day') and 'current_time' in state:
            current_time = self._parse_time_to_float(state['current_time'])
        else:
            current_time = 9.0

        for poi in pois:
            if poi.get('locked') and poi.get('original_start_time') and poi.get('original_end_time'):
                formatted.append({
                    'name': poi['poi_name'],
                    'category': poi.get('category', 'attraction'),
                    'startTime': poi['original_start_time'],
                    'endTime': poi['original_end_time'],
                    'duration': poi.get('duration', 3.0),
                    'rating': poi.get('rating', 4.0),
                    'is_past': poi.get('is_past', False),
                    'is_active': poi.get('is_active', False),
                    'compressed': poi.get('compressed', False),
                    'pulled_forward': poi.get('pulled_forward', False),
                    'rescheduled': poi.get('rescheduled', False)
                })
                end_time_float = self._parse_time_to_float(poi['original_end_time'])
                if end_time_float > current_time:
                    current_time = end_time_float + 0.5
                continue

            duration = poi.get('duration', 3.0)

            formatted.append({
                'name': poi['poi_name'],
                'category': poi.get('category', 'attraction'),
                'startTime': self._float_to_time(current_time),
                'endTime': self._float_to_time(current_time + duration),
                'duration': duration,
                'rating': poi.get('rating', 4.0),
                'compressed': poi.get('compressed', False),
                'pulled_forward': poi.get('pulled_forward', False),
                'rescheduled': poi.get('rescheduled', False)
            })

            current_time += duration + 0.5

        return formatted

    def _parse_time_to_float(self, t):
        """
        Converts datetime | 'YYYY-MM-DDTHH:MM' | 'HH:MM' → float hour
        """
        if isinstance(t, datetime):
            return t.hour + t.minute / 60

        if isinstance(t, str):
            # HH:MM format
            if ":" in t and "T" not in t:
                h, m = t.split(":")
                return int(h) + int(m) / 60

            # ISO format
            try:
                dt = datetime.fromisoformat(t)
                return dt.hour + dt.minute / 60
            except ValueError:
                pass

        # fallback
        return 9.0

    def _float_to_time(self, t):
        h = int(t)
        m = int((t % 1) * 60)
        return f"{h:02d}:{m:02d}"


    def _calculate_total_distance(self, pois):
        """Calculate total distance using actual coordinates"""
        if len(pois) <= 1:
            return 0.0
        
        total_dist = 0.0
        for i in range(1, len(pois)):
            p1 = pois[i-1]
            p2 = pois[i]
            lat1, lon1 = p1.get('lat', 0), p1.get('lon', 0)
            lat2, lon2 = p2.get('lat', 0), p2.get('lon', 0)
            
            if (lat1 != 0 or lon1 != 0) and (lat2 != 0 or lon2 != 0):
                total_dist += self._haversine_distance(lat1, lon1, lat2, lon2)
            else:
                total_dist += 3.5  # Fallback
                
        return round(total_dist, 2)

from langgraph.graph import StateGraph, END

def create_complete_replanning_workflow():
    """
    Create complete replanning workflow
    """

    # Initialize agents
    coordinator = CoordinatorAgent()
    day_assigner = DayAssignmentAgent()
    route_optimizer = RouteOptimizerAgent()

    # Create graph
    workflow = StateGraph(ReplanningState)

    # Add nodes
    workflow.add_node("coordinator", coordinator.coordinate)
    workflow.add_node("assign_days", day_assigner.assign)
    workflow.add_node("optimize_routes", route_optimizer.optimize)

    # Set entry point
    workflow.set_entry_point("coordinator")

    # Conditional routing
    def should_replan(state: ReplanningState):
        """Decide if replanning is needed"""
        if state.get('action') == 'no_change':
            return "end"
        else:
            return "assign_days"

    workflow.add_conditional_edges(
        "coordinator",
        should_replan,
        {
            "assign_days": "assign_days",
            "end": END
        }
    )

    workflow.add_edge("assign_days", "optimize_routes")
    workflow.add_edge("optimize_routes", END)

    return workflow.compile()

print("✅ Complete workflow defined")
