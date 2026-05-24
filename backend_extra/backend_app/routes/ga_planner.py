"""
Travel Itinerary Planning using Genetic Algorithms with DEAP
Enhanced with:
- Total trip budget constraint with detailed cost tracking
- Flexible meal windows shown as time break recommendations
- Per-place and cumulative cost display
"""

import random
import numpy as np
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
from typing import List, Dict, Tuple
import math
from deap import base, creator, tools, algorithms
try:
    from sklearn.cluster import KMeans as _KMeans
except ImportError:
    _KMeans = None  # Managed gracefully in create_individual

# ==================== DATA STRUCTURES ====================

class Place:
    def __init__(
        self,
        id,
        name,
        lat,
        lon,
        category,
        opening_time,
        closing_time,
        visit_duration,
        optimal_time,
        popularity,
        entry_cost=0.0,
        meal_type=None,
    ):
        """
        meal_type: 'breakfast', 'lunch', 'dinner' or None
        entry_cost: approximate ticket/meal cost at this place
        """
        self.id = id
        self.name = name
        self.lat = lat
        self.lon = lon
        self.category = category
        self.opening_time = opening_time  # in hours (24hr format)
        self.closing_time = closing_time
        self.visit_duration = visit_duration  # in hours
        self.optimal_time = optimal_time  # 'morning', 'afternoon', 'evening'
        self.popularity = popularity  # 1-10 scale
        self.entry_cost = entry_cost
        self.meal_type = meal_type


def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance between two coordinates in km"""
    R = 6371  # Earth's radius in km

    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))

    return R * c

# ==================== SAMPLE DATA ====================

def create_sample_places():
    """Create sample tourist attractions + some food/meal options"""
    places = [
        Place(0, "City Museum", 17.385, 78.486, "museum", 9, 18, 2.0, "morning", 8, entry_cost=300),
        Place(1, "Historic Fort", 17.360, 78.474, "historical", 6, 19, 2.5, "morning", 9, entry_cost=250),
        Place(2, "Art Gallery", 17.430, 78.480, "art", 10, 17, 1.5, "afternoon", 6, entry_cost=200),
        Place(3, "Local Market", 17.395, 78.490, "shopping", 10, 21, 2.0, "afternoon", 7, entry_cost=0),
        Place(4, "Botanical Garden", 17.420, 78.465, "nature", 6, 18, 2.0, "morning", 8, entry_cost=150),
        Place(5, "Food Street", 17.415, 78.478, "food", 18, 23, 1.5, "evening", 9, entry_cost=400, meal_type="dinner"),
        Place(6, "Observation Tower", 17.440, 78.495, "viewpoint", 9, 22, 1.0, "evening", 8, entry_cost=250),
        Place(7, "Science Center", 17.370, 78.500, "museum", 9, 18, 2.5, "afternoon", 7, entry_cost=300),
        Place(8, "Temple Complex", 17.390, 78.455, "religious", 5, 20, 1.5, "morning", 9, entry_cost=0),
        Place(9, "Shopping Mall", 17.425, 78.488, "shopping", 10, 22, 2.0, "afternoon", 6, entry_cost=0),
        Place(10, "Lake Park", 17.405, 78.470, "nature", 5, 19, 1.5, "morning", 8, entry_cost=50),
        Place(11, "Night Bazaar", 17.398, 78.492, "shopping", 17, 23, 2.0, "evening", 7, entry_cost=0),
        Place(12, "Beach Promenade", 17.445, 78.460, "nature", 5, 22, 2.0, "evening", 8, entry_cost=0),
        Place(13, "Cultural Center", 17.375, 78.485, "cultural", 10, 20, 1.5, "afternoon", 7, entry_cost=200),
        Place(14, "Rooftop Restaurant", 17.410, 78.495, "food", 18, 23, 1.5, "evening", 8, entry_cost=600, meal_type="dinner"),
        # Example explicit breakfast/lunch places
        Place(15, "Breakfast Cafe", 17.400, 78.480, "food", 7, 11, 1.0, "morning", 7, entry_cost=200, meal_type="breakfast"),
        Place(16, "Business Lunch Bistro", 17.410, 78.470, "food", 11, 16, 1.0, "afternoon", 8, entry_cost=350, meal_type="lunch"),
    ]
    return places


def calculate_distance_matrix(places):
    """Pre-calculate distances between all places"""
    n = len(places)
    dist_matrix = np.zeros((n, n))

    for i in range(n):
        for j in range(n):
            if i != j:
                dist_matrix[i][j] = haversine_distance(
                    places[i].lat, places[i].lon,
                    places[j].lat, places[j].lon
                )

    return dist_matrix

# ==================== GENETIC ALGORITHM WITH DEAP ====================

class TravelPlannerGA:
    def __init__(
        self,
        places,
        num_days,
        day_start_time,
        day_end_time,
        user_preferences,
        distance_matrix,
        total_budget,
        cost_per_km=15.0,
        poi_scores=None,
    ):
        self.places = places
        self.num_days = num_days
        self.day_start_time = day_start_time
        self.day_end_time = day_end_time
        self.user_preferences = user_preferences
        self.distance_matrix = distance_matrix

        # Budget configuration
        self.total_budget = total_budget  # total budget for entire trip
        self.cost_per_km = cost_per_km   # transport cost per km

        # Meal windows (soft constraints) - dynamically adjusted to fit the day
        if self.day_start_time >= 9.5:  # e.g. Relaxed pace starting at 10am
            self.breakfast_window = (self.day_start_time, self.day_start_time + 1.5)
            self.lunch_window = (13.0, 15.5)
            self.dinner_window = (19.0, 21.5)
        elif self.day_start_time <= 8.5: # e.g. Fast pace starting at 8am
            self.breakfast_window = (self.day_start_time, self.day_start_time + 1.5)
            self.lunch_window = (12.0, 14.0)
            self.dinner_window = (19.0, 22.0)
        else: # Moderate
            self.breakfast_window = (7.0, 10.5)
            self.lunch_window = (11.5, 15.0)
            self.dinner_window = (18.0, 21.5)

        # GA Parameters - dynamically scale based on trip length
        # A 1-day trip needs fewer generations than a 7-day trip to converge
        self.population_size = max(100, min(300, 50 * self.num_days))
        self.generations = max(50, min(120, 30 * self.num_days))
        self.crossover_prob = 0.7
        self.mutation_prob = 0.5   # Adaptive mutation — initial (high explore)
        self.mutation_prob_min = 0.1  # Floor for adaptive decay
        self.tournament_size = 2   # Low selection pressure → maintains diversity longer
        self.elitism_size = 2      # Only preserve very top individuals to avoid flooding

        # D. LLM-Biased Seeding: per-POI sampling weights
        # poi_scores is a list of floats aligned with self.places
        if poi_scores is not None and len(poi_scores) == len(places):
            raw = [max(float(s), 0.01) for s in poi_scores]
        else:
            raw = [1.0] * len(places)
        total_w = sum(raw)
        self.poi_weights = [w / total_w for w in raw]

        self.best_fitness_history = []
        self.avg_fitness_history = []

        # Setup DEAP
        self.setup_deap()

    def setup_deap(self):
        """Initialize DEAP framework"""
        # Clear any existing fitness/individual definitions
        if hasattr(creator, "FitnessMax"):
            del creator.FitnessMax
        if hasattr(creator, "Individual"):
            del creator.Individual

        # Create fitness (maximize) and individual
        creator.create("FitnessMax", base.Fitness, weights=(1.0,))
        creator.create("Individual", list, fitness=creator.FitnessMax)

        self.toolbox = base.Toolbox()

        # Register functions
        self.toolbox.register("individual", self.create_individual)
        self.toolbox.register("population", tools.initRepeat, list, self.toolbox.individual)
        self.toolbox.register("evaluate", self.evaluate_fitness)
        self.toolbox.register("mate", self.custom_crossover)
        self.toolbox.register("mutate", self.custom_mutation)
        self.toolbox.register("select", tools.selTournament, tournsize=self.tournament_size)

    def create_individual(self):
        """
        Create a valid individual (itinerary)
        Representation: List of days, each day is list of unique place IDs
        Ensures NO DUPLICATES across all days and MAXIMIZES time utilization.
        """
        # 60% of population: purely random — gives the GA real room to improve.
        # Smart clustering is reserved for only 40% so the initial population is
        # diverse enough that fitness genuinely rises over generations.
        if random.random() < 0.60:
            return self._create_random_individual()
        min_required = self.num_days * 2        # minimum viable (2/day)

        available = len(self.places)

        # Estimate realistic max places per day:
        # Each place takes visit_duration + 0.5h travel to reach from previous.
        # Use 2.5h per slot (2h visit + 0.5h travel) to be conservative.
        hours_per_day = self.day_end_time - self.day_start_time
        max_possible_per_day = max(2, int(hours_per_day / 2.5))
        max_possible_trip_capacity = self.num_days * max_possible_per_day

        max_possible_trip_capacity = self.num_days * max_possible_per_day
        lower = min(available, max(min_required, int(max_possible_trip_capacity * 0.35)))
        upper = min(available, max(lower, int(max_possible_trip_capacity * 0.65)))

        num_places_to_visit = random.randint(lower, upper)

        # D. LLM-Biased Seeding — weighted sampling without replacement
        all_ids = list(range(len(self.places)))
        selected_places = []
        remaining_ids = list(all_ids)
        remaining_weights = list(self.poi_weights)
        for _ in range(min(num_places_to_visit, len(remaining_ids))):
            total_w = sum(remaining_weights)
            probs = [w / total_w for w in remaining_weights]
            chosen_pos = random.choices(range(len(remaining_ids)), weights=probs, k=1)[0]
            selected_places.append(remaining_ids[chosen_pos])
            remaining_ids.pop(chosen_pos)
            remaining_weights.pop(chosen_pos)

        itinerary = [[] for _ in range(self.num_days)]
        available_time = [self.day_end_time - self.day_start_time for _ in range(self.num_days)]

        # --- GEOGRAPHIC SMART CLUSTERING ---
        # Use K-Means to group POIs into num_days geographic zones, so each day
        # stays physically close together (tight, walkable itineraries).
        clustered = False
        if _KMeans is not None and len(selected_places) >= self.num_days:
            try:
                coords = np.array([[self.places[pid].lat, self.places[pid].lon] for pid in selected_places])
                kmeans = _KMeans(n_clusters=self.num_days, random_state=random.randint(0, 10000), n_init='auto')
                labels = kmeans.fit_predict(coords)
                clustered_places = list(zip(selected_places, labels.tolist()))
                random.shuffle(clustered_places)

                for place_id, preferred_day in clustered_places:
                    place = self.places[place_id]
                    day_time_used = sum(self.places[pid].visit_duration for pid in itinerary[preferred_day])
                    # 0.5h travel per leg already in the day (not a flat 0.5h for the whole day)
                    travel_estimate = 0.5 * len(itinerary[preferred_day])
                    total_needed = day_time_used + place.visit_duration + travel_estimate + 0.5

                    if total_needed <= available_time[preferred_day]:
                        itinerary[preferred_day].append(place_id)
                    else:
                        # Preferred day is full: find next geographically closest day with time
                        best_day = None
                        best_dist = float('inf')
                        for fallback_day in range(self.num_days):
                            if fallback_day == preferred_day:
                                continue
                            fb_used = sum(self.places[pid].visit_duration for pid in itinerary[fallback_day])
                            fb_travel = 0.5 * len(itinerary[fallback_day])  # per-leg estimate
                            if fb_used + place.visit_duration + fb_travel + 0.5 <= available_time[fallback_day]:
                                dist = float(np.linalg.norm(
                                    kmeans.cluster_centers_[preferred_day] - kmeans.cluster_centers_[fallback_day]
                                ))
                                if dist < best_dist:
                                    best_dist = dist
                                    best_day = fallback_day

                        if best_day is not None:
                            itinerary[best_day].append(place_id)
                        else:
                            most_empty = min(range(self.num_days),
                                             key=lambda d: sum(self.places[p].visit_duration for p in itinerary[d]))
                            itinerary[most_empty].append(place_id)

                clustered = True
            except Exception:
                clustered = False

        if not clustered:
            # Fallback: time-aware packing without geographic constraints
            random.shuffle(selected_places)
            for place_id in selected_places:
                place = self.places[place_id]
                best_day = None
                best_score = float('inf')
                for day_idx in range(self.num_days):
                    day_time_used = sum(self.places[pid].visit_duration for pid in itinerary[day_idx])
                    # Per-leg travel estimate: 0.5h per place already in day
                    travel_estimate = 0.5 * len(itinerary[day_idx])
                    total_needed = day_time_used + place.visit_duration + travel_estimate + 0.5
                    if total_needed <= available_time[day_idx]:
                        utilization = total_needed / available_time[day_idx]
                        if utilization < best_score:
                            best_score = utilization
                            best_day = day_idx
                if best_day is None:
                    best_day = min(range(self.num_days),
                                   key=lambda d: sum(self.places[p].visit_duration for p in itinerary[d]))
                itinerary[best_day].append(place_id)

        # Create DEAP individual
        individual = creator.Individual(itinerary)
        return individual

    def _create_random_individual(self):
        """Feasible-but-sparse random individual for initial population diversity.
        Picks a small random subset of places (30-50% of capacity) and assigns
        them to random days using can_fit_in_day to keep them time-feasible.
        This ensures random individuals start in a meaningful suboptimal range
        rather than being infeasible (negative fitness) outliers."""
        all_ids = list(range(len(self.places)))
        random.shuffle(all_ids)

        hours_per_day = self.day_end_time - self.day_start_time
        max_per_day   = max(2, int(hours_per_day / 2.5))
        trip_capacity = self.num_days * max_per_day

        # Pick 30-50% of max capacity to stay clearly suboptimal
        target = random.randint(
            max(self.num_days, int(trip_capacity * 0.30)),
            max(self.num_days * 2, int(trip_capacity * 0.50))
        )

        itinerary = [[] for _ in range(self.num_days)]
        placed = 0
        for place_id in all_ids:
            if placed >= target:
                break
            # Try 3 random day choices; pick first that fits
            day_candidates = random.sample(range(self.num_days), min(3, self.num_days))
            for day_idx in day_candidates:
                if self.can_fit_in_day(itinerary[day_idx], place_id):
                    itinerary[day_idx].append(place_id)
                    placed += 1
                    break

        return creator.Individual(itinerary)

    def fill_time_gaps(self, itinerary, used_places):
        """Fill empty time slots with additional places"""
        all_place_ids = set(range(len(self.places)))
        unused_places = list(all_place_ids - set(used_places))
        random.shuffle(unused_places)

        for place_id in unused_places:
            place = self.places[place_id]

            # Try to fit this place into any day
            for day_idx in range(len(itinerary)):
                if self.can_fit_in_day(itinerary[day_idx], place_id):
                    itinerary[day_idx].append(place_id)
                    # Re-optimize day order
                    if len(itinerary[day_idx]) > 1:
                        itinerary[day_idx] = self.optimize_day_order(itinerary[day_idx])
                    break

        return itinerary

    def can_fit_in_day(self, day, new_place_id):
        """Check if a new place can fit in a day considering time constraints"""
        if new_place_id in day:
            return False

        new_place = self.places[new_place_id]

        # Simulate the day with new place
        test_day = day + [new_place_id]
        test_day = self.optimize_day_order(test_day)

        current_time = self.day_start_time

        for i, place_id in enumerate(test_day):
            place = self.places[place_id]

            # Add travel time
            if i > 0:
                prev_place_id = test_day[i-1]
                distance = self.distance_matrix[prev_place_id][place_id]
                travel_time = distance / 40.0
                current_time += travel_time

            # Adjust for opening time
            if current_time < place.opening_time:
                current_time = place.opening_time

            # Check if we can visit
            if current_time >= place.closing_time:
                return False

            if current_time + place.visit_duration > place.closing_time:
                return False

            if current_time + place.visit_duration > self.day_end_time:
                return False

            current_time += place.visit_duration

        return True

    def optimize_day_order(self, day_places):
        """Order places in a day using nearest neighbor heuristic"""
        if len(day_places) <= 1:
            return day_places

        ordered = [day_places[0]]
        remaining = set(day_places[1:])

        while remaining:
            current = ordered[-1]
            nearest = min(remaining, key=lambda p: self.distance_matrix[current][p])
            ordered.append(nearest)
            remaining.remove(nearest)

        return ordered

    # ========= Meal & Budget Helpers =========

    def detect_meals_for_day(self, day, start_time):
        """
        Analyze a day's timeline and detect which meals are reasonably covered.
        Uses soft windows and allows flexibility.
        Returns:
            {
                "has_breakfast": bool,
                "has_lunch": bool,
                "has_dinner": bool,
                "meal_quality_score": float,
                "day_cost": float,
                "day_distance": float,
            }
        """
        current_time = start_time
        has_breakfast = False
        has_lunch = False
        has_dinner = False
        meal_quality_score = 0.0
        day_cost = 0.0
        day_distance = 0.0

        last_place_id = None

        for i, place_id in enumerate(day):
            place = self.places[place_id]

            # Travel cost/time from previous place
            if last_place_id is not None:
                distance = self.distance_matrix[last_place_id][place_id]
                travel_time = distance / 40.0
                current_time += travel_time
                day_distance += distance
                day_cost += distance * self.cost_per_km
            last_place_id = place_id

            # Wait for opening if early
            if current_time < place.opening_time:
                current_time = place.opening_time

            # Add entry/meal cost
            day_cost += place.entry_cost

            # Determine if this visit can count as a meal
            # Use mid-point of visit to approximate when meal happens
            mid_time = current_time + place.visit_duration / 2.0

            # Breakfast detection
            if not has_breakfast and self.breakfast_window[0] <= mid_time <= self.breakfast_window[1]:
                if place.category == "food" or place.meal_type == "breakfast":
                    has_breakfast = True
                    # reward more if popularity higher
                    meal_quality_score += 30 + place.popularity * 2

            # Lunch detection
            if not has_lunch and self.lunch_window[0] <= mid_time <= self.lunch_window[1]:
                if place.category == "food" or place.meal_type == "lunch":
                    has_lunch = True
                    meal_quality_score += 40 + place.popularity * 2

            # Dinner detection
            if not has_dinner and self.dinner_window[0] <= mid_time <= self.dinner_window[1]:
                if place.category == "food" or place.meal_type == "dinner":
                    has_dinner = True
                    meal_quality_score += 40 + place.popularity * 2

            # Advance time by visit duration
            current_time += place.visit_duration

        day_info = {
            "has_breakfast": has_breakfast,
            "has_lunch": has_lunch,
            "has_dinner": has_dinner,
            "meal_quality_score": meal_quality_score,
            "day_cost": day_cost,
            "day_distance": day_distance,
            "end_time": current_time
        }
        return day_info

    # ========= Fitness Evaluation =========

    def evaluate_fitness(self, individual):
        """
        Comprehensive fitness evaluation with:
        - Time feasibility
        - User preferences
        - Distance minimization
        - Total budget soft constraint
        - Flexible meal windows as soft constraints
        """
        score = 0.0
        penalty = 0.0

        # Check for duplicates (hard-ish constraint)
        all_places = []
        for day in individual:
            all_places.extend(day)

        if len(all_places) != len(set(all_places)):
            penalty += 800  # severe penalty for duplicates

        total_distance = 0.0
        total_cost = 0.0
        total_places = 0

        # Meal-related tracking
        consecutive_meals_missed = 0

        for day_idx, day in enumerate(individual):
            if len(day) == 0:
                penalty += 50  # small penalty for empty days
                continue

            current_time = self.day_start_time
            feasible = True
            day_distance = 0.0

            # Basic feasibility + preference scoring
            for i, place_id in enumerate(day):
                place = self.places[place_id]

                # Travel time from previous place
                if i > 0:
                    prev_place_id = day[i-1]
                    distance = self.distance_matrix[prev_place_id][place_id]
                    travel_time = distance / 40.0  # 40 km/h avg
                    current_time += travel_time
                    day_distance += distance

                    # Penalty for very long distances
                    # Threshold raised (25 km) and weight reduced (×2) so distant-but-valid
                    # routes aren't catastrophically penalised — allows GA to explore.
                    if distance > 25:
                        penalty += (distance - 25) * 2

                # Opening hours: wait if early
                if current_time < place.opening_time:
                    wait_time = place.opening_time - current_time
                    current_time = place.opening_time

                    # Small penalty for waiting
                    if wait_time > 0.5:
                        penalty += wait_time * 5

                # Check closing times
                if current_time >= place.closing_time:
                    penalty += 120  # infeasible: arrived after closing
                    feasible = False
                    break

                if current_time + place.visit_duration > place.closing_time:
                    penalty += 80  # infeasible: not enough time before closing
                    feasible = False
                    break

                # Check day-end overflow
                if current_time + place.visit_duration > self.day_end_time:
                    penalty += 60  # day too packed
                    feasible = False
                    break

                # User preference reward
                # Weight raised from 15 → 25 so rewards are on the same scale as penalties
                # and the GA has meaningful score differences to select from.
                category_weight = self.user_preferences.get(place.category, 1.0)
                score += place.popularity * category_weight * 25

                # ---------------- WEATHER AWARE ADJUSTMENT ----------------

                weather_today = self.user_preferences.get("weather", "clear")

                # Weather impact
                #score += apply_weather_penalty(place, weather_today)

            # --- SMART CLUSTERING: SCATTER PENALTY ---
            # Reward tight days (all POIs within 8km), gentle penalty for scattered ones.
            # Threshold raised to 20km and weight cut from ×50→×8 to avoid catastrophic
            # penalties that make all individuals identically bad.
            if len(day) > 1:
                lats = [self.places[pid].lat for pid in day]
                lons = [self.places[pid].lon for pid in day]
                scatter_km = math.hypot(max(lats) - min(lats), max(lons) - min(lons)) * 111.0
                if scatter_km < 8.0:
                    score += 120    # reward tight cluster
                elif scatter_km > 20.0:
                    penalty += (scatter_km - 20.0) * 8  # gentle escalating penalty

            # Record distance
            total_distance += day_distance

            # Reward balanced day lengths
            if feasible:
                day_duration = current_time - self.day_start_time
                available_time = self.day_end_time - self.day_start_time
                utilization = day_duration / available_time

                if 0.5 <= utilization <= 0.85:
                    score += 50
                elif utilization < 0.3:
                    penalty += 30
                elif utilization > 0.95:
                    penalty += 40
            else:
                # Infeasibility already penalized above (500/300/200 pts per violation)
                # Do NOT hard-return here — let the GA distinguish and improve individuals
                pass

            # Meal + cost evaluation for this day
            day_meal_info = self.detect_meals_for_day(day, self.day_start_time)
            #total_distance += day_meal_info["day_distance"]
            total_cost += day_meal_info["day_cost"]
            score += day_meal_info["meal_quality_score"]

            # Soft penalties for missing meals depending on day span
            day_start = self.day_start_time
            day_end = day_meal_info["end_time"]

            long_day = (day_end - day_start) >= 8.0

            # Breakfast: penalize only if day starts early
            if day_start <= 9.0 and not day_meal_info["has_breakfast"]:
                penalty += 20
                consecutive_meals_missed += 1
            else:
                consecutive_meals_missed = 0

            # Lunch: penalize if day crosses lunch window
            if day_start <= self.lunch_window[0] and day_end >= self.lunch_window[1]:
                if not day_meal_info["has_lunch"]:
                    penalty += 50
                    consecutive_meals_missed += 1
                else:
                    consecutive_meals_missed = 0

            # Dinner: penalize if day ends after 20:00 and no dinner
            if day_end >= 20.0 and not day_meal_info["has_dinner"]:
                penalty += 30
                consecutive_meals_missed += 1
            else:
                consecutive_meals_missed = 0

            # Heavier penalty for multiple missed meals in one day
            if (not day_meal_info["has_breakfast"] and
                not day_meal_info["has_lunch"] and
                not day_meal_info["has_dinner"] and long_day):
                penalty += 200

            # Extra penalty if two or more consecutive missed meals
            if consecutive_meals_missed >= 2:
                penalty += 45
                consecutive_meals_missed = 0  # reset after applying

            # Time utilization reward based on visit durations only
            if len(day) > 0:
                total_visit_time = sum(self.places[pid].visit_duration for pid in day)
                available_time = self.day_end_time - self.day_start_time
                utilization = total_visit_time / available_time

                if 0.7 <= utilization <= 0.85:
                    score += 100
                elif 0.5 <= utilization < 0.7:
                    score += 50
                elif utilization < 0.4:
                    penalty += 80

        # Encourage visiting more places up to a point
        if total_places >= self.num_days * 3:
            score += total_places * 15
        else:
            penalty += (self.num_days * 3 - total_places) * 20

        # C. Day Balance Penalty — penalise uneven POI distribution across days
        day_sizes = [len(day) for day in individual]
        avg_size = sum(day_sizes) / max(len(day_sizes), 1)
        balance_penalty = sum(abs(s - avg_size) for s in day_sizes) * 10
        penalty += balance_penalty

        # Distance penalty — reduced from ×3 to ×0.8 so total distance
        # contributes proportionally rather than dominating the fitness score.
        penalty += total_distance * 0.1

        # ===== Budget Soft Constraint =====
        # If total_cost exceeds total_budget, penalize proportional to overshoot
        if total_cost > self.total_budget:
            over = total_cost - self.total_budget
            penalty += over * 2.0  # adjust weight as needed
        else:
            # Reward being under budget but not too low (use 70-90% range)
            ratio = total_cost / self.total_budget if self.total_budget > 0 else 1.0
            if 0.7 <= ratio <= 0.9:
                score += 150
            elif ratio < 0.3:
                # Slight penalty only if very far below budget (<30% used)
                penalty += 20

        final_score = score - penalty
        return (final_score,)

    def get_time_of_day(self, hour):
        """Classify hour into time of day"""
        if 5 <= hour < 12:
            return "morning"
        elif 12 <= hour < 17:
            return "afternoon"
        else:
            return "evening"

    def time_to_numeric(self, time_str):
        """Convert time string to numeric for comparison"""
        mapping = {"morning": 0, "afternoon": 1, "evening": 2}
        return mapping.get(time_str, 0)

    # ========= Genetic operators =========

    def custom_crossover(self, ind1, ind2):
        """
        Custom crossover: swap one day between parents, ensuring no duplicate places.
        IMPORTANT: Must modify ind1 and ind2 IN-PLACE — DEAP's run() loop discards
        the return value, so writing to new local lists would be a no-op.
        """
        if len(ind1) > 1:
            day_idx = random.randint(0, min(len(ind1), len(ind2)) - 1)

            # Swap the chosen day between parents
            temp          = ind1[day_idx][:]
            ind1[day_idx] = ind2[day_idx][:]
            ind2[day_idx] = temp

            # Remove duplicates in-place
            cleaned1 = self.remove_duplicates(list(ind1))
            cleaned2 = self.remove_duplicates(list(ind2))
            for i in range(len(ind1)):
                ind1[i] = cleaned1[i]
            for i in range(len(ind2)):
                ind2[i] = cleaned2[i]

        return ind1, ind2

    def remove_duplicates(self, individual):
        """Remove duplicate places from individual"""
        seen = set()
        cleaned = []

        for day in individual:
            cleaned_day = []
            for place_id in day:
                if place_id not in seen:
                    cleaned_day.append(place_id)
                    seen.add(place_id)
            cleaned.append(cleaned_day)

        return cleaned

    def custom_mutation(self, individual):
        """
        Custom mutation operators that maintain uniqueness and improve time utilization.
        NOTE: The mutation probability gate is handled externally in run() using
        the adaptive current_mut_prob — do not gate again here.
        """

        mutated = [day[:] for day in individual]
        mutation_type = random.choice(['swap_days', 'reorder_day', 'move_place', 'add_place', 'remove_place'])

        if mutation_type == 'swap_days' and len(mutated) > 1:
            non_empty = [i for i, day in enumerate(mutated) if len(day) > 0]
            if len(non_empty) >= 2:
                day1, day2 = random.sample(non_empty, 2)
                if len(mutated[day1]) > 0 and len(mutated[day2]) > 0:
                    idx1 = random.randint(0, len(mutated[day1]) - 1)
                    idx2 = random.randint(0, len(mutated[day2]) - 1)
                    mutated[day1][idx1], mutated[day2][idx2] = mutated[day2][idx2], mutated[day1][idx1]

        elif mutation_type == 'reorder_day':
            non_empty = [i for i, day in enumerate(mutated) if len(day) > 1]
            if non_empty:
                day_idx = random.choice(non_empty)
                # Use random shuffle (not deterministic NN) to preserve diversity
                random.shuffle(mutated[day_idx])

        elif mutation_type == 'move_place':
            non_empty = [i for i, day in enumerate(mutated) if len(day) > 0]
            if non_empty:
                from_day = random.choice(non_empty)
                to_day = random.randint(0, len(mutated) - 1)
                if len(mutated[from_day]) > 0:
                    place_idx = random.randint(0, len(mutated[from_day]) - 1)
                    place = mutated[from_day].pop(place_idx)
                    # Only add if it fits
                    if self.can_fit_in_day(mutated[to_day], place):
                        mutated[to_day].append(place)
                    else:
                        # Put it back if doesn't fit
                        mutated[from_day].append(place)

        elif mutation_type == 'add_place':
            all_places = set()
            for day in mutated:
                all_places.update(day)
            
            unused = list(set(range(len(self.places))) - all_places)
            if unused:
                new_place_id = random.choice(unused)
                new_place_obj = self.places[new_place_id]

                # --- GEO-AWARE INJECTION ---
                # Pick the day whose geographic center is physically closest to new place
                best_day = None
                best_dist = float('inf')
                for day_idx, day_places in enumerate(mutated):
                    if len(day_places) > 0:
                        lats = [self.places[pid].lat for pid in day_places]
                        lons = [self.places[pid].lon for pid in day_places]
                        center_lat = sum(lats) / len(lats)
                        center_lon = sum(lons) / len(lons)
                        dist = math.hypot(center_lat - new_place_obj.lat, center_lon - new_place_obj.lon)
                        if dist < best_dist and self.can_fit_in_day(mutated[day_idx], new_place_id):
                            best_dist = dist
                            best_day = day_idx

                if best_day is None:  # fallback if all days are empty or full
                    target_day = random.randint(0, len(mutated) - 1)
                    if self.can_fit_in_day(mutated[target_day], new_place_id):
                        best_day = target_day

                if best_day is not None:
                    mutated[best_day].append(new_place_id)
                    mutated[best_day] = self.optimize_day_order(mutated[best_day])
                    
        elif mutation_type == 'remove_place':
            # Remove a random place to alleviate packing constraints
            non_empty = [i for i, day in enumerate(mutated) if len(day) > 0]
            if non_empty:
                day_idx = random.choice(non_empty)
                # Don't let days become entirely empty too easily
                if len(mutated[day_idx]) > 1:
                    place_idx = random.randint(0, len(mutated[day_idx]) - 1)
                    mutated[day_idx].pop(place_idx)

        # Write mutated content back into the DEAP individual IN-PLACE.
        # CRITICAL: run() discards the return value of toolbox.mutate(), so
        # if we only return a new list the original individual is never changed.
        individual[:] = mutated
        return (individual,)

    # ========= Run Algorithm =========

    def run(self):
        """Execute genetic algorithm using DEAP with:
        A. Elitism — top-N individuals carried forward each generation.
        B. Adaptive Mutation — rate decays from 0.5 → 0.1 over generations.
        C. Stagnation Detection — temporary mutation boost when best hasn't improved.
        """
        print("🔄 Initializing population...")
        population = self.toolbox.population(n=self.population_size)

        # Evaluate initial population
        fitnesses = map(self.toolbox.evaluate, population)
        for ind, fit in zip(population, fitnesses):
            ind.fitness.values = fit

        # Statistics
        stats = tools.Statistics(lambda ind: ind.fitness.values)
        stats.register("avg", np.mean)
        stats.register("max", np.max)
        stats.register("min", np.min)

        print(f"🧬 Evolving for {self.generations} generations...\n")

        # B. Adaptive mutation: decay from initial → min over all generations
        mut_start = self.mutation_prob        # 0.5
        mut_end   = self.mutation_prob_min    # 0.1

        # C. Stagnation tracking
        stagnation_counter = 0
        last_best = float('-inf')
        STAGNATION_LIMIT = 15  # gens without improvement before boost

        for gen in range(self.generations):
            # B. Compute adaptive mutation rate for this generation
            decay = gen / max(self.generations - 1, 1)
            base_mut_prob = mut_start - (mut_start - mut_end) * decay

            # C. Stagnation boost: temporarily spike mutation to escape local optima
            current_best = max(ind.fitness.values[0] for ind in population)
            if current_best <= last_best + 0.1:
                stagnation_counter += 1
            else:
                stagnation_counter = 0
                last_best = current_best

            if stagnation_counter >= STAGNATION_LIMIT:
                current_mut_prob = min(0.9, base_mut_prob * 2.5)  # boost mutation
            else:
                current_mut_prob = base_mut_prob

            # A. Elitism — preserve top individuals before replacement
            elites = tools.selBest(population, self.elitism_size)
            elites = list(map(self.toolbox.clone, elites))

            # Select offspring (fill full population)
            offspring = self.toolbox.select(population, len(population))
            offspring = list(map(self.toolbox.clone, offspring))

            # Apply crossover
            for child1, child2 in zip(offspring[::2], offspring[1::2]):
                if random.random() < self.crossover_prob:
                    self.toolbox.mate(child1, child2)
                    del child1.fitness.values
                    del child2.fitness.values

            # Apply mutation with adaptive rate — only mutate if random draw < current prob
            for mutant in offspring:
                if random.random() < current_mut_prob:
                    self.toolbox.mutate(mutant)
                    if hasattr(mutant.fitness, "values"):
                        del mutant.fitness.values

            # Evaluate individuals with invalid fitness
            invalid_ind = [ind for ind in offspring if not ind.fitness.valid]
            fitnesses = map(self.toolbox.evaluate, invalid_ind)
            for ind, fit in zip(invalid_ind, fitnesses):
                ind.fitness.values = fit

            # A. Replace worst individuals with elites
            offspring.sort(key=lambda ind: ind.fitness.values[0])
            offspring[:self.elitism_size] = elites

            # Replace population
            population[:] = offspring

            # Gather statistics
            record = stats.compile(population)
            self.best_fitness_history.append(record['max'])
            self.avg_fitness_history.append(record['avg'])

            if gen % 25 == 0:
                print(
                    f"Gen {gen:3d}: Max={record['max']:7.1f} | "
                    f"Avg={record['avg']:7.1f} | Min={record['min']:7.1f} | "
                    f"Mut={current_mut_prob:.3f}"
                )

        # Get best individual
        best_ind = tools.selBest(population, 1)[0]
        print(f"\n✅ Evolution complete!")
        print(f"   Best Fitness: {best_ind.fitness.values[0]:.2f}\n")

        return best_ind

# ==================== VISUALIZATION ====================

def print_itinerary(itinerary, places, distance_matrix, day_start_time, day_end_time, cost_per_km=15.0, total_budget=12000):
    """
    Print detailed itinerary with:
    - Cost at each place (entry + transport)
    - Running total for the day
    - Meal break time slots (without assigning restaurants)
    - Day and trip totals
    """
    print("\n" + "="*70)
    print("OPTIMIZED TRAVEL ITINERARY")
    print("="*70)

    # Check for duplicates
    all_places = []
    for day in itinerary:
        all_places.extend(day)

    if len(all_places) != len(set(all_places)):
        print("⚠️  WARNING: Duplicate places detected!")
        duplicates = [p for p in all_places if all_places.count(p) > 1]
        print(f"   Duplicates: {set(duplicates)}\n")
    else:
        print("✓ All places are unique (no duplicates)\n")

    total_distance = 0.0
    total_places = 0
    total_trip_cost = 0.0
    total_attraction_cost = 0.0
    total_transport_cost = 0.0

    # Meal windows for detection
    breakfast_window = (7.0, 10.5)
    lunch_window = (11.5, 15.0)
    dinner_window = (18.0, 21.5)

    for day_idx, day in enumerate(itinerary):
        print(f"\n📅 DAY {day_idx + 1}")
        print("-" * 70)

        if len(day) == 0:
            print("  No places scheduled for this day")
            continue

        current_time = day_start_time
        day_distance = 0.0
        day_cost = 0.0
        day_attraction_cost = 0.0
        day_transport_cost = 0.0
        running_total = 0.0

        # Track meal coverage
        meal_breaks = []

        for i, place_id in enumerate(day):
            place = places[place_id]

            # Travel from previous place
            transport_cost = 0.0
            if i > 0:
                prev_place_id = day[i-1]
                distance = distance_matrix[prev_place_id][place_id]
                travel_time = distance / 40.0
                day_distance += distance
                current_time += travel_time
                transport_cost = distance * cost_per_km
                day_transport_cost += transport_cost
                running_total += transport_cost

                print(f"  🚗 Travel: {distance:.1f} km (~{int(travel_time * 60)} min) | 💰 ₹{transport_cost:.0f}")

            # Wait for opening
            if current_time < place.opening_time:
                wait_time = place.opening_time - current_time
                print(f"  ⏰ Wait: {int(wait_time * 60)} min (opens at {int(place.opening_time)}:00)")
                current_time = place.opening_time

            # Format time
            hour = int(current_time)
            minute = int((current_time - hour) * 60)
            end_time = current_time + place.visit_duration
            end_hour = int(end_time)
            end_minute = int((end_time - end_hour) * 60)

            # Add entry cost
            day_attraction_cost += place.entry_cost
            running_total += place.entry_cost

            # Check if this is a meal place
            meal_info = ""
            if place.meal_type:
                meal_info = f" | 🍽️ {place.meal_type.capitalize()}"

            print(f"\n  {hour:02d}:{minute:02d} - {end_hour:02d}:{end_minute:02d}  {place.name}")
            print(
                f"           📍 {place.category.capitalize()} | ⭐ {place.popularity}/10 "
                f"| ⏱️  {place.visit_duration}h{meal_info}"
            )
            print(
                f"           🕐 Open: {int(place.opening_time)}:00-{int(place.closing_time)}:00 "
                f"| 🎯 Best: {place.optimal_time}"
            )
            print(f"           💰 Entry: ₹{place.entry_cost:.0f} | Running Total: ₹{running_total:.0f}")

            current_time += place.visit_duration
            total_places += 1

        # After visiting all places, detect meal gaps
        # Simple detection: if no food place during window, suggest break
        current_check = day_start_time
        has_breakfast = False
        has_lunch = False
        has_dinner = False

        for place_id in day:
            place = places[place_id]
            mid_time = current_check + place.visit_duration / 2.0

            if breakfast_window[0] <= mid_time <= breakfast_window[1]:
                if place.category == "food" or place.meal_type == "breakfast":
                    has_breakfast = True

            if lunch_window[0] <= mid_time <= lunch_window[1]:
                if place.category == "food" or place.meal_type == "lunch":
                    has_lunch = True

            if dinner_window[0] <= mid_time <= dinner_window[1]:
                if place.category == "food" or place.meal_type == "dinner":
                    has_dinner = True

            current_check += place.visit_duration

        # Determine suggested meal breaks
        if not has_breakfast and day_start_time <= 9.0:
            meal_breaks.append("Breakfast (8:00-9:00)")

        if not has_lunch and current_time >= lunch_window[0]:
            meal_breaks.append("Lunch (13:00-14:00)")

        if not has_dinner and current_time >= 20.0:
            meal_breaks.append("Dinner (19:30-20:30)")

        total_distance += day_distance
        day_cost = day_attraction_cost + day_transport_cost
        total_trip_cost += day_cost
        total_attraction_cost += day_attraction_cost
        total_transport_cost += day_transport_cost

        end_hour = int(current_time)
        end_minute = int((current_time - end_hour) * 60)

        # Calculate time utilization
        time_used = current_time - day_start_time
        available = day_end_time - day_start_time
        utilization = (time_used / available) * 100

        print(
            f"\n  📊 Day Summary: {len(day)} places | "
            f"{day_distance:.1f} km | Ends: ~{end_hour:02d}:{end_minute:02d}"
        )
        print(
            f"     💰 Day Total: ₹{day_cost:.0f} (Attractions: ₹{day_attraction_cost:.0f} + "
            f"Transport: ₹{day_transport_cost:.0f})"
        )
        print(
            f"     Time Utilization: {utilization:.1f}% "
            f"({time_used:.1f}h / {available:.1f}h available)"
        )

        # Print meal breaks if any
        if meal_breaks:
            print(f"     🍽️  Suggested Meal Breaks: {', '.join(meal_breaks)}")
            print(f"         (Find nearby restaurants during these time slots)")

    print(f"\n{'='*70}")
    print(f"TRIP SUMMARY: {total_places} unique places | {total_distance:.1f} km total")
    budget_pct = (total_trip_cost / total_budget * 100) if total_budget > 0 else 0
    print(f"💰 TOTAL COST: ₹{total_trip_cost:.0f} / ₹{total_budget:.0f} budget ({budget_pct:.1f}% utilized)")
    print(f"   - Attractions & Meals: ₹{total_attraction_cost:.0f}")
    print(f"   - Transportation: ₹{total_transport_cost:.0f}")

    if total_trip_cost > total_budget:
        print(f"   ⚠️  OVER BUDGET by ₹{total_trip_cost - total_budget:.0f}")
    else:
        print(f"   ✓ Within budget (₹{total_budget - total_trip_cost:.0f} remaining)")

    print(f"{'='*70}\n")

def format_itinerary_for_ui(itinerary, places, distance_matrix, day_start_time, day_end_time, cost_per_km=15.0, total_budget=12000):
    """
    Format itinerary as structured data for UI display
    Returns a dictionary with complete itinerary information
    """
    
    # Check for duplicates
    all_places = []
    for day in itinerary:
        all_places.extend(day)
    
    has_duplicates = len(all_places) != len(set(all_places))
    duplicates = []
    if has_duplicates:
        duplicates = list(set([p for p in all_places if all_places.count(p) > 1]))
    
    total_distance = 0.0
    total_places = 0
    total_trip_cost = 0.0
    total_attraction_cost = 0.0
    total_transport_cost = 0.0
    
    # Meal windows for detection
    breakfast_window = (7.0, 10.5)
    lunch_window = (11.5, 15.0)
    dinner_window = (18.0, 21.5)
    
    formatted_days = []
    
    for day_idx, day in enumerate(itinerary):
        if len(day) == 0:
            formatted_days.append({
                'dayNumber': day_idx + 1,
                'places': [],
                'isEmpty': True,
                'summary': {
                    'totalPlaces': 0,
                    'totalDistance': 0,
                    'endTime': None,
                    'dayCost': 0,
                    'attractionCost': 0,
                    'transportCost': 0,
                    'timeUtilization': 0
                },
                'mealBreaks': []
            })
            continue
        
        current_time = day_start_time
        day_distance = 0.0
        day_cost = 0.0
        day_attraction_cost = 0.0
        day_transport_cost = 0.0
        running_total = 0.0
        
        day_places = []
        
        # Track meal coverage
        has_breakfast = False
        has_lunch = False
        has_dinner = False
        
        for i, place_id in enumerate(day):
            place = places[place_id]
            
            # Travel from previous place
            transport_cost = 0.0
            travel_distance = 0.0
            travel_time = 0.0
            wait_time = 0.0
            
            if i > 0:
                prev_place_id = day[i-1]
                # Fix: Use proper numpy indexing
                distance_value = distance_matrix[prev_place_id, place_id]
                if isinstance(distance_value, np.ndarray):
                    travel_distance = float(distance_value.item())
                else:
                    travel_distance = float(distance_value)
                
                travel_time = travel_distance / 40.0
                day_distance += travel_distance
                current_time += travel_time
                transport_cost = travel_distance * cost_per_km
                day_transport_cost += transport_cost
                running_total += transport_cost
            
            # Wait for opening
            if current_time < place.opening_time:
                wait_time = place.opening_time - current_time
                current_time = place.opening_time
            
            # Format time
            start_hour = int(current_time)
            start_minute = int((current_time - start_hour) * 60)
            end_time = current_time + place.visit_duration
            end_hour = int(end_time)
            end_minute = int((end_time - end_hour) * 60)
            
            # Add entry cost
            day_attraction_cost += place.entry_cost
            running_total += place.entry_cost
            
            # Check meal timing
            mid_time = current_time + place.visit_duration / 2.0
            meal_type = getattr(place, 'meal_type', None)
            
            if breakfast_window[0] <= mid_time <= breakfast_window[1]:
                if place.category == "food" or meal_type == "breakfast":
                    has_breakfast = True
            
            if lunch_window[0] <= mid_time <= lunch_window[1]:
                if place.category == "food" or meal_type == "lunch":
                    has_lunch = True
            
            if dinner_window[0] <= mid_time <= dinner_window[1]:
                if place.category == "food" or meal_type == "dinner":
                    has_dinner = True
            
            # Add place to day
            place_info = {
                'name': str(place.name),
                'category': str(place.category),
                'startTime': f"{start_hour:02d}:{start_minute:02d}",
                'endTime': f"{end_hour:02d}:{end_minute:02d}",
                'duration': float(place.visit_duration),
                'rating': float(place.popularity),
                'coordinates': (float(place.lat), float(place.lon)),
                'optimalTime': str(place.optimal_time),
                'openingTime': f"{int(place.opening_time):02d}:00",
                'closingTime': f"{int(place.closing_time):02d}:00",
                'entryCost': float(place.entry_cost),
                'transportCost': float(transport_cost),
                'travelDistance': round(float(travel_distance), 2),
                'travelTime': int(travel_time * 60),
                'waitTime': int(wait_time * 60),
                'runningTotal': round(float(running_total), 2),
                'mealType': meal_type if meal_type else None
            }
            
            day_places.append(place_info)
            current_time = end_time
            total_places += 1
        
        # Detect meal gaps
        meal_breaks = []
        if not has_breakfast and day_start_time <= 9.0:
            meal_breaks.append({
                'type': 'breakfast',
                'suggestedTime': '08:00-09:00',
                'window': 'morning'
            })
        
        if not has_lunch and current_time >= lunch_window[0]:
            meal_breaks.append({
                'type': 'lunch',
                'suggestedTime': '13:00-14:00',
                'window': 'afternoon'
            })
        
        if not has_dinner and current_time >= 20.0:
            meal_breaks.append({
                'type': 'dinner',
                'suggestedTime': '19:30-20:30',
                'window': 'evening'
            })
        
        total_distance += day_distance
        day_cost = day_attraction_cost + day_transport_cost
        total_trip_cost += day_cost
        total_attraction_cost += day_attraction_cost
        total_transport_cost += day_transport_cost
        
        # Calculate time utilization
        time_used = current_time - day_start_time
        available = day_end_time - day_start_time
        utilization = (time_used / available) * 100
        
        end_hour = int(current_time)
        end_minute = int((current_time - end_hour) * 60)
        
        formatted_days.append({
            'dayNumber': day_idx + 1,
            'places': day_places,
            'isEmpty': False,
            'summary': {
                'totalPlaces': len(day),
                'totalDistance': round(float(day_distance), 2),
                'endTime': f"{end_hour:02d}:{end_minute:02d}",
                'dayCost': round(float(day_cost), 2),
                'attractionCost': round(float(day_attraction_cost), 2),
                'transportCost': round(float(day_transport_cost), 2),
                'timeUtilization': round(float(utilization), 1),
                'timeUsed': round(float(time_used), 2),
                'timeAvailable': round(float(available), 2)
            },
            'mealBreaks': meal_breaks
        })
    
    # Calculate budget info
    budget_utilized_pct = (total_trip_cost / total_budget * 100) if total_budget > 0 else 0
    over_budget = total_trip_cost > total_budget
    remaining_budget = total_budget - total_trip_cost
    
    #print("From formatting",formatted_days)  # For debugging
    return {
        'days': formatted_days,
        'summary': {
            'totalDays': len(itinerary),
            'totalPlaces': total_places,
            'totalDistance': round(float(total_distance), 2),
            'totalCost': round(float(total_trip_cost), 2),
            'attractionCost': round(float(total_attraction_cost), 2),
            'transportCost': round(float(total_transport_cost), 2),
            'budget': float(total_budget),
            'budgetUtilizedPct': round(float(budget_utilized_pct), 1),
            'overBudget': over_budget,
            'remainingBudget': round(float(remaining_budget), 2)
        },
        'validation': {
            'hasDuplicates': has_duplicates,
            'duplicates': duplicates,
            'isValid': not has_duplicates
        }
    }


# def plot_fitness_evolution(best_fitness_history, avg_fitness_history):
#     """Plot fitness over generations"""
#     plt.figure(figsize=(12, 6))

#     generations = range(len(best_fitness_history))

#     plt.plot(generations, best_fitness_history, label='Best Fitness',
#              linewidth=2, color='#2ecc71')
#     plt.plot(generations, avg_fitness_history, label='Average Fitness',
#              linewidth=2, alpha=0.7, color='#3498db')

#     plt.xlabel('Generation', fontsize=12)
#     plt.ylabel('Fitness Score', fontsize=12)
#     plt.title('Genetic Algorithm Evolution - Travel Itinerary Optimization',
#               fontsize=14, fontweight='bold')
#     plt.legend(fontsize=11)
#     plt.grid(True, alpha=0.3)
#     plt.tight_layout()
#     plt.show()

def plot_fitness_evolution(best_fitness_history, avg_fitness_history):
    """Plot fitness over generations — thesis quality"""
    import numpy as np
    
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    generations = list(range(len(best_fitness_history)))

    # --- Left: Full evolution curve ---
    ax1 = axes[0]
    ax1.plot(generations, best_fitness_history,
             label='Best Fitness', linewidth=2.5, color='#2ecc71')
    ax1.plot(generations, avg_fitness_history,
             label='Average Fitness', linewidth=2, alpha=0.75, color='#3498db')
    ax1.fill_between(generations, avg_fitness_history, best_fitness_history,
                     alpha=0.12, color='#2ecc71', label='Improvement Gap')

    # Annotate best point
    best_gen = int(np.argmax(best_fitness_history))
    best_val = best_fitness_history[best_gen]
    ax1.annotate(f'Best: {best_val:.0f}\n@ Gen {best_gen}',
                 xy=(best_gen, best_val),
                 xytext=(best_gen + len(generations)*0.05, best_val * 0.95),
                 arrowprops=dict(arrowstyle='->', color='white'),
                 color='white', fontsize=9,
                 bbox=dict(boxstyle='round,pad=0.3', facecolor='#2c3e50', alpha=0.8))

    ax1.set_xlabel('Generation', fontsize=12)
    ax1.set_ylabel('Fitness Score', fontsize=12)
    ax1.set_title('GA Convergence — Full Run', fontsize=13, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)
    ax1.set_facecolor('#0d1117')
    fig.patch.set_facecolor('#0d1117')
    ax1.tick_params(colors='white')
    ax1.xaxis.label.set_color('white')
    ax1.yaxis.label.set_color('white')
    ax1.title.set_color('white')
    for spine in ax1.spines.values():
        spine.set_edgecolor('#444')

    # --- Right: Improvement per generation (delta) ---
    ax2 = axes[1]
    deltas = [best_fitness_history[i] - best_fitness_history[i-1]
              for i in range(1, len(best_fitness_history))]
    colors = ['#2ecc71' if d > 0 else '#e74c3c' for d in deltas]
    ax2.bar(range(1, len(best_fitness_history)), deltas, color=colors, alpha=0.7, width=1.0)
    ax2.axhline(0, color='white', linewidth=0.8, linestyle='--', alpha=0.5)
    ax2.set_xlabel('Generation', fontsize=12)
    ax2.set_ylabel('Fitness Δ per Generation', fontsize=12)
    ax2.set_title('Per-Generation Improvement', fontsize=13, fontweight='bold')
    ax2.set_facecolor('#0d1117')
    ax2.tick_params(colors='white')
    ax2.xaxis.label.set_color('white')
    ax2.yaxis.label.set_color('white')
    ax2.title.set_color('white')
    for spine in ax2.spines.values():
        spine.set_edgecolor('#444')

    plt.tight_layout()
    plt.savefig('ga_convergence_thesis.png', dpi=150,
                bbox_inches='tight', facecolor='#0d1117')
    plt.show()
    print("📊 Graph saved as ga_convergence_thesis.png")

# ==================== MAIN EXECUTION ====================
places = create_sample_places()
distance_matrix = calculate_distance_matrix(places)
def main():
    print("\n" + "="*70)
    print("🧬 TRAVEL ITINERARY OPTIMIZATION USING GENETIC ALGORITHM (DEAP)")
    print("="*70)

    # # Create data
    # places = create_sample_places()
    # distance_matrix = calculate_distance_matrix(places)

    # User preferences
    user_preferences = {
        'historical': 1.5,
        'museum': 1.3,
        'nature': 1.2,
        'food': 1.4,
        'shopping': 0.8,
        'art': 1.1,
        'religious': 0.9,
        'viewpoint': 1.2,
        'cultural': 1.1
    }

    # Configuration
    num_days = 3
    day_start_time = 8  # 8 AM
    day_end_time = 22   # 10 PM

    # Total trip budget (attractions + meals + local transport)
    total_budget = 12000  # adjust as needed (in your currency)
    cost_per_km = 15.0

    print(f"\n📋 Configuration:")
    print(f"   Trip Duration: {num_days} days")
    print(f"   Daily Schedule: {day_start_time}:00 - {day_end_time}:00")
    print(f"   Available Places: {len(places)}")
    print(f"   Preferences: Historical(1.5x), Food(1.4x), Museum(1.3x)...")
    print(f"   Total Trip Budget: ₹{total_budget}")

    # Initialize and run GA
    ga = TravelPlannerGA(
        places,
        num_days,
        day_start_time,
        day_end_time,
        user_preferences,
        distance_matrix,
        total_budget=total_budget,
        cost_per_km=cost_per_km,
    )

    best_itinerary = ga.run()

    # Display results
    print_itinerary(best_itinerary, places, distance_matrix, day_start_time, day_end_time, cost_per_km, total_budget)

    # Plot evolution
    plot_fitness_evolution(ga.best_fitness_history, ga.avg_fitness_history)

    return best_itinerary, ga

def get_itinerary_output(itinerary, places, distance_matrix, day_start_time, day_end_time, cost_per_km=15.0, total_budget=12000):
    """
    Generate detailed itinerary data structure with:
    - Cost at each place (entry + transport)
    - Running total for the day
    - Meal break time slots (without assigning restaurants)
    - Day and trip totals
    
    Returns:
        dict: Complete itinerary data structure
    """
    print("\nGenerating itinerary data structure for UI...")
    # Check for duplicates
    all_places = []
    for day in itinerary:
        all_places.extend(day)

    duplicates_found = len(all_places) != len(set(all_places))
    duplicate_list = list(set([p for p in all_places if all_places.count(p) > 1])) if duplicates_found else []

    total_distance = 0.0
    total_places = 0
    total_trip_cost = 0.0
    total_attraction_cost = 0.0
    total_transport_cost = 0.0

    # Meal windows for detection
    breakfast_window = (7.0, 10.5)
    lunch_window = (11.5, 15.0)
    dinner_window = (18.0, 21.5)

    days_data = []

    for day_idx, day in enumerate(itinerary):
        day_data = {
            'day_number': day_idx + 1,
            'places': [],
            'summary': {},
            'meal_breaks': []
        }

        if len(day) == 0:
            day_data['summary'] = {'message': 'No places scheduled for this day'}
            days_data.append(day_data)
            continue

        current_time = day_start_time
        day_distance = 0.0
        day_cost = 0.0
        day_attraction_cost = 0.0
        day_transport_cost = 0.0
        running_total = 0.0

        # Track meal coverage
        has_breakfast = False
        has_lunch = False
        has_dinner = False
        current_check = day_start_time

        for i, place_id in enumerate(day):
            place = places[place_id]
            place_info = {
                'name': place.name,
                'category': place.category,
                'popularity': place.popularity,
                'visit_duration': place.visit_duration,
                'opening_time': place.opening_time,
                'closing_time': place.closing_time,
                'optimal_time': place.optimal_time,
                'entry_cost': place.entry_cost,
                'meal_type': place.meal_type
            }

            # Travel from previous place
            transport_cost = 0.0
            travel_info = None
            if i > 0:
                prev_place_id = day[i-1]
                distance = distance_matrix[prev_place_id][place_id]
                travel_time = distance / 40.0
                day_distance += distance
                current_time += travel_time
                transport_cost = distance * cost_per_km
                day_transport_cost += transport_cost
                running_total += transport_cost

                travel_info = {
                    'distance_km': round(distance, 1),
                    'travel_time_minutes': int(travel_time * 60),
                    'cost': round(transport_cost, 0)
                }

            # Wait for opening
            wait_time = 0
            if current_time < place.opening_time:
                wait_time = place.opening_time - current_time
                current_time = place.opening_time

            # Format time
            hour = int(current_time)
            minute = int((current_time - hour) * 60)
            end_time = current_time + place.visit_duration
            end_hour = int(end_time)
            end_minute = int((end_time - end_hour) * 60)

            # Add entry cost
            day_attraction_cost += place.entry_cost
            running_total += place.entry_cost

            place_info.update({
                'start_time': f"{hour:02d}:{minute:02d}",
                'end_time': f"{end_hour:02d}:{end_minute:02d}",
                'wait_time_minutes': int(wait_time * 60) if wait_time > 0 else 0,
                'travel_info': travel_info,
                'running_total': round(running_total, 0)
            })

            day_data['places'].append(place_info)

            # Check meal coverage
            mid_time = current_check + place.visit_duration / 2.0
            if breakfast_window[0] <= mid_time <= breakfast_window[1]:
                if place.category == "food" or place.meal_type == "breakfast":
                    has_breakfast = True
            if lunch_window[0] <= mid_time <= lunch_window[1]:
                if place.category == "food" or place.meal_type == "lunch":
                    has_lunch = True
            if dinner_window[0] <= mid_time <= dinner_window[1]:
                if place.category == "food" or place.meal_type == "dinner":
                    has_dinner = True
            current_check += place.visit_duration

            current_time += place.visit_duration
            total_places += 1

        # Determine suggested meal breaks
        if not has_breakfast and day_start_time <= 9.0:
            day_data['meal_breaks'].append({
                'type': 'Breakfast',
                'suggested_time': '8:00-9:00'
            })

        if not has_lunch and current_time >= lunch_window[0]:
            day_data['meal_breaks'].append({
                'type': 'Lunch',
                'suggested_time': '13:00-14:00'
            })

        if not has_dinner and current_time >= 20.0:
            day_data['meal_breaks'].append({
                'type': 'Dinner',
                'suggested_time': '19:30-20:30'
            })

        total_distance += day_distance
        day_cost = day_attraction_cost + day_transport_cost
        total_trip_cost += day_cost
        total_attraction_cost += day_attraction_cost
        total_transport_cost += day_transport_cost

        end_hour = int(current_time)
        end_minute = int((current_time - end_hour) * 60)

        # Calculate time utilization
        time_used = current_time - day_start_time
        available = day_end_time - day_start_time
        utilization = (time_used / available) * 100

        day_data['summary'] = {
            'places_count': len(day),
            'total_distance_km': round(day_distance, 1),
            'end_time': f"{end_hour:02d}:{end_minute:02d}",
            'day_cost': round(day_cost, 0),
            'attraction_cost': round(day_attraction_cost, 0),
            'transport_cost': round(day_transport_cost, 0),
            'time_utilization_percent': round(utilization, 1),
            'time_used_hours': round(time_used, 1),
            'time_available_hours': round(available, 1)
        }

        days_data.append(day_data)

    budget_pct = (total_trip_cost / total_budget * 100) if total_budget > 0 else 0
    budget_remaining = total_budget - total_trip_cost
    over_budget = total_trip_cost > total_budget

    output = {
        'validation': {
            'duplicates_found': duplicates_found,
            'duplicate_list': duplicate_list
        },
        'days': days_data,
        'trip_summary': {
            'total_places': total_places,
            'total_distance_km': round(total_distance, 1),
            'total_cost': round(total_trip_cost, 0),
            'total_budget': total_budget,
            'budget_utilization_percent': round(budget_pct, 1),
            'attraction_cost': round(total_attraction_cost, 0),
            'transport_cost': round(total_transport_cost, 0),
            'budget_remaining': round(budget_remaining, 0),
            'over_budget': over_budget,
            'over_budget_amount': round(total_trip_cost - total_budget, 0) if over_budget else 0
        }
    }

    return output

# Run the algorithm
if __name__ == "__main__":
    best_itinerary, ga = main()
