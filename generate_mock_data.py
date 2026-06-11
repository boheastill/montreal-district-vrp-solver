import numpy as np
import json
import os

def generate_data(seed=42):
    np.random.seed(seed)
    
    # Define parameters
    num_districts = 3
    district_names = ["A", "B", "C"]
    shops_per_district = [10, 12, 8]  # Total 30 shops
    
    # 1. Define Depot (Driver's Home)
    depot_coords = [20.0, 32.0]  # Suburban home, closer to shopping clusters for a balanced zoom
    
    # 2. Define District Clusters (slightly overlapping)
    # Centers are at (30, 50), (48, 50), (66, 50). Std deviation is 4.5.
    # This creates realistic overlapping at the boundaries.
    district_centers = [
        [30.0, 50.0],  # District A (West)
        [48.0, 50.0],  # District B (Center)
        [66.0, 50.0]   # District C (East)
    ]
    district_std = 4.5
    
    shop_id = 1
    shops = []
    
    for dist_idx, dist_name in enumerate(district_names):
        num_shops = shops_per_district[dist_idx]
        center = district_centers[dist_idx]
        
        # Generate coordinates using normal distribution
        x_coords = np.random.normal(center[0], district_std, num_shops)
        y_coords = np.random.normal(center[1], district_std, num_shops)
        
        for i in range(num_shops):
            # 15% to 20% of shops are mandatory
            is_mandatory = bool(np.random.rand() < 0.20)
            
            # Service time randomly selected from [10, 15, 20] minutes
            service_time = int(np.random.choice([10, 15, 20]))
            
            shops.append({
                "id": shop_id,
                "name": f"Shop_{dist_name}_{shop_id}",
                "district": dist_name,
                "coords": [float(x_coords[i]), float(y_coords[i])],
                "is_mandatory": is_mandatory,
                "service_time": service_time
            })
            shop_id += 1
            
    # Combine all locations: Index 0 is Depot (Home)
    # The dummy end node is not added to the physical shops list,
    # but it will be handled in the solver's routing matrix.
    locations = [depot_coords] + [shop["coords"] for shop in shops]
    num_locations = len(locations)
    
    # 3. Calculate Travel Time Matrix (minutes)
    # Let's assume 1 unit of distance = 0.8 minutes of driving time
    speed_factor = 0.8
    travel_time_matrix = np.zeros((num_locations, num_locations), dtype=int)
    
    for i in range(num_locations):
        for j in range(num_locations):
            if i == j:
                travel_time_matrix[i][j] = 0
            else:
                dist = np.sqrt((locations[i][0] - locations[j][0])**2 + 
                               (locations[i][1] - locations[j][1])**2)
                # Round to nearest integer minutes (minimum 1 minute if distinct)
                travel_time_matrix[i][j] = max(1, int(round(dist * speed_factor)))
                
    # Packages all data
    data = {
        "depot": {
            "coords": depot_coords,
            "name": "Driver_Home"
        },
        "shops": shops,
        "travel_time_matrix": travel_time_matrix.tolist()
    }
    
    return data

def save_data(data, filename="mock_vrp_data.json"):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=4)
    print(f"Data saved to {filename}")

if __name__ == "__main__":
    data = generate_data()
    save_data(data)
