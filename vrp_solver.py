import numpy as np
from ortools.constraint_solver import routing_enums_pb2
from ortools.constraint_solver import pywrapcp

class DistrictVrpSolver:
    def __init__(self, data, max_work_minutes=480):
        """
        Initialize the VRP Solver.
        :param data: Dict containing 'depot', 'shops' list, and 'travel_time_matrix'
        :param max_work_minutes: Max work duration per day (default 8 hours = 480 mins)
        """
        self.depot = data["depot"]
        self.all_shops = data["shops"]
        self.global_matrix = data["travel_time_matrix"]
        self.max_work_minutes = max_work_minutes

    def solve_day(self, remaining_shops, mode="optimized", unfinished_district=None):
        """
        Solve routing for a single day.
        :param remaining_shops: List of shop dicts currently unvisited.
        :param mode: "optimized" (Open VRP + District constraints) or "baseline" (Closed VRP, no district constraints)
        :param unfinished_district: District name to carry over and start with (only for optimized mode)
        :return: Dict containing: 'visited_shops', 'route', 'total_time', 'district_sequence', 'is_district_finished'
        """
        if not remaining_shops:
            return None

        num_shops = len(remaining_shops)
        # Solver indices:
        # 0: Start Depot (Home)
        # 1 to num_shops: remaining_shops
        # num_shops + 1: End Depot (Dummy/Real Depot depending on mode)
        num_nodes = num_shops + 2
        
        # Mapping from solver index to global data index
        # Depot is at global index 0
        global_index = {0: 0}
        for idx, shop in enumerate(remaining_shops):
            # Global index of the shop is based on its ID (1-indexed in our mock data generator)
            # Shop ID 1 corresponds to global matrix index 1, etc.
            global_index[idx + 1] = shop["id"]
        global_index[num_shops + 1] = 0  # End depot maps back to global depot 0

        # Initialize Routing Manager
        manager = pywrapcp.RoutingIndexManager(
            num_nodes,
            1,  # 1 driver
            [0],  # starts at index 0
            [num_shops + 1]  # ends at index num_shops + 1
        )
        
        # Initialize Routing Model
        routing = pywrapcp.RoutingModel(manager)
        
        open_route = (mode == "optimized")

        # 1. Define Transit Callback (Travel Time + Service Time)
        def transit_callback(from_index, to_index):
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            
            # Service time of the departure node
            if from_node == 0 or from_node == num_shops + 1:
                service_time = 0
            else:
                service_time = remaining_shops[from_node - 1]["service_time"]
                
            # Travel time to the arrival node
            if to_node == num_shops + 1:
                # Arriving at End Depot
                if open_route:
                    # Optimized mode: Open route, return trip has 0 cost
                    travel_time = 0
                else:
                    # Baseline mode: Closed route, return trip is counted
                    global_from = global_index[from_node]
                    travel_time = self.global_matrix[global_from][0]
            else:
                global_from = global_index[from_node]
                global_to = global_index[to_node]
                travel_time = self.global_matrix[global_from][global_to]
                
            return travel_time + service_time

        transit_callback_index = routing.RegisterTransitCallback(transit_callback)
        
        # Set routing cost to travel time (we want to minimize travel cost)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)
        
        # 2. Add Time Dimension (tracks cumulative work time)
        routing.AddDimension(
            transit_callback_index,
            0,  # null slack
            self.max_work_minutes,  # Max work minutes per day
            True,  # Start cumul at zero
            "Time"
        )
        time_dimension = routing.GetDimensionOrDie("Time")
        
        # 3. Add Disjunctions (allow skipping shops, with penalties)
        # We want to encourage visiting as many shops as possible, prioritizing mandatory ones.
        for idx in range(1, num_shops + 1):
            shop = remaining_shops[idx - 1]
            if shop["is_mandatory"]:
                penalty = 1_000_000  # Extreme penalty for mandatory shops
            else:
                penalty = 10_000     # High penalty for optional shops
            
            routing.AddDisjunction([manager.NodeToIndex(idx)], penalty)

        # 4. Add District Contiguity Constraints (Optimized mode only)
        solver = routing.solver()
        if mode == "optimized":
            # Map districts to solver shop indices
            district_to_indices = {}
            for idx in range(1, num_shops + 1):
                dist_name = remaining_shops[idx - 1]["district"]
                district_to_indices.setdefault(dist_name, []).append(idx)
                
            for dist_name, shop_indices in district_to_indices.items():
                entries = []
                # Check transitions from outside this district into this district
                # Node indices not in this district include: Start Depot (0), and shops in other districts.
                # End Depot (num_shops + 1) is not included because it has no successor.
                for i in range(num_shops + 1):
                    if i not in shop_indices:
                        # is_entry is a boolean variable: 1 if NextVar(i) is in shop_indices, 0 otherwise
                        is_entry = solver.IsMemberVar(routing.NextVar(i), shop_indices)
                        entries.append(is_entry)
                
                # Limit the number of entries to this district to at most 1
                # This guarantees that the driver visits all shops in this district consecutively!
                solver.Add(solver.Sum(entries) <= 1)

            # 5. Add Carryover Start District Constraint (Optimized mode only)
            if unfinished_district:
                # Find if there are remaining shops belonging to the unfinished district
                carryover_indices = [
                    idx for idx in range(1, num_shops + 1)
                    if remaining_shops[idx - 1]["district"] == unfinished_district
                ]
                if carryover_indices:
                    # Force the first step after Depot (0) to go to one of the carryover shops,
                    # or directly to End Depot (num_shops + 1) if no deliveries are possible.
                    allowed_first_nodes = carryover_indices + [num_shops + 1]
                    solver.Add(routing.NextVar(0).Member(allowed_first_nodes))

        # 6. Set Search Parameters
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        # Guided Local Search is excellent for finding high-quality VRP solutions
        search_parameters.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        )
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        )
        search_parameters.time_limit.seconds = 1  # Fast solve time (< 1 sec)
        
        # Solve the problem
        solution = routing.SolveWithParameters(search_parameters)
        
        if not solution:
            return None
            
        # 7. Extract Solution Route
        visited_shops = []
        route_indices = []
        total_time = 0
        
        index = routing.Start(0)
        route_indices.append(manager.IndexToNode(index))
        
        while not routing.IsEnd(index):
            previous_index = index
            index = solution.Value(routing.NextVar(index))
            node = manager.IndexToNode(index)
            route_indices.append(node)
            
            # If it's a shop node (not Start or End Depot)
            if node != 0 and node != num_shops + 1:
                visited_shops.append(remaining_shops[node - 1])
                
            # Accumulate travel + service time of this step
            total_time += transit_callback(previous_index, index)
            
        # Get district sequence visited
        district_seq = []
        for shop in visited_shops:
            dist = shop["district"]
            if not district_seq or district_seq[-1] != dist:
                district_seq.append(dist)
                
        # Determine if the last visited district was finished
        is_district_finished = True
        if visited_shops and mode == "optimized":
            last_shop = visited_shops[-1]
            last_district = last_shop["district"]
            
            # Find if there are still unvisited shops in this last district
            unvisited_in_last_district = [
                s for s in remaining_shops
                if s["district"] == last_district and s not in visited_shops
            ]
            if unvisited_in_last_district:
                is_district_finished = False

        return {
            "visited_shops": visited_shops,
            "route_nodes": route_indices,
            "total_time": total_time,
            "district_sequence": district_seq,
            "is_district_finished": is_district_finished,
            "last_district": visited_shops[-1]["district"] if visited_shops else None
        }

    def solve_multi_day(self, mode="optimized", max_days=5):
        """
        Solve routing over multiple days until all shops are visited.
        :param mode: "optimized" or "baseline"
        :param max_days: Maximum days allowed to prevent infinite loops
        :return: List of daily routes, and list of unvisited shops (if any)
        """
        remaining_shops = list(self.all_shops)
        daily_schedules = []
        unfinished_district = None
        
        for day in range(1, max_days + 1):
            if not remaining_shops:
                break
                
            res = self.solve_day(remaining_shops, mode=mode, unfinished_district=unfinished_district)
            if not res or not res["visited_shops"]:
                # No more shops can be visited due to time limit or other constraints
                break
                
            # Save schedule for this day
            res["day"] = day
            daily_schedules.append(res)
            
            # Update remaining pool
            visited_set = set(shop["id"] for shop in res["visited_shops"])
            remaining_shops = [shop for shop in remaining_shops if shop["id"] not in visited_set]
            
            # Update carryover district for optimized mode
            if mode == "optimized" and not res["is_district_finished"]:
                unfinished_district = res["last_district"]
            else:
                unfinished_district = None
                
        return daily_schedules, remaining_shops
