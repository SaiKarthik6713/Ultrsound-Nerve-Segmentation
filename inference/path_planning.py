import heapq
import numpy as np
from typing import List, Tuple, Dict, Any, Optional

class PathPlanner:
    """
    Implements A* path planning on a 2D cost grid to find the safest catheter trajectory
    from the skin surface (top of the image, y=0) to the target nerve center.
    
    Clinical Constraints:
      - Safety Clearance: Avoid blood vessels (min 15 pixels).
      - Curvature Penalty: Penalize sharp turns to simulate catheter stiffness.
      - Insertion Angle: Catheter must enter between 15 and 75 degrees.
      - Path Rejection: Rejects paths violating constraints, returning "No Safe Catheter Path Found".
    """
    def __init__(self, diagonal_movement: bool = True, beta: float = 2.0, curvature_weight: float = 12.0):
        self.diagonal_movement = diagonal_movement
        self.beta = beta
        self.curvature_weight = curvature_weight

    def get_neighbors(self, pos: Tuple[int, int], shape: Tuple[int, int]) -> List[Tuple[Tuple[int, int], float]]:
        y, x = pos
        neighbors = []
        
        # 4-way movement
        directions = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0)]
        # 8-way movement (diagonal)
        if self.diagonal_movement:
            directions.extend([(-1, -1, np.sqrt(2)), (-1, 1, np.sqrt(2)), (1, -1, np.sqrt(2)), (1, 1, np.sqrt(2))])

        for dy, dx, dist in directions:
            ny, nx = y + dy, x + dx
            if 0 <= ny < shape[0] and 0 <= nx < shape[1]:
                neighbors.append(((ny, nx), dist))
                
        return neighbors

    def plan_path(
        self,
        cost_grid: np.ndarray,
        target: Tuple[int, int],
        dist_to_vessels: Optional[np.ndarray] = None
    ) -> Dict[str, Any]:
        """
        Executes A* search from the target (nerve center) back to the skin surface (y=0).
        This backward search lets us evaluate all possible entry points at the skin surface.
        """
        shape = cost_grid.shape
        target_y, target_x = target
        
        # Priority queue stores: (f_score, g_score, current_pos)
        queue = []
        heapq.heappush(queue, (0.0, 0.0, (target_y, target_x)))
        
        came_from = {}
        g_score = { (target_y, target_x): 0.0 }
        
        reached_skin = None
        best_path = None
        best_angle = 90.0
        best_risk = 0.0
        best_dist = 0.0
        
        while queue:
            _, current_g, current = heapq.heappop(queue)
            
            # Check if we reached the skin surface (top row y = 0)
            if current[0] == 0:
                # Reconstruct path candidate
                path_candidate = []
                curr = current
                while curr in came_from:
                    path_candidate.append(curr)
                    curr = came_from[curr]
                path_candidate.append((target_y, target_x))
                path_candidate.reverse() # Now from skin (y=0) to target nerve
                
                # Check 1: Vessel Safety Clearance
                is_clear = True
                for py, px in path_candidate:
                    # If cost_grid indicates obstacle (vessel zone >= 1e5)
                    if cost_grid[py, px] >= 1e5:
                        is_clear = False
                        break
                    # If explicit distance map is provided
                    if dist_to_vessels is not None and dist_to_vessels[py, px] < 15:
                        is_clear = False
                        break
                        
                if not is_clear:
                    continue # Skip this path, try to find another entry point
                    
                # Check 2: Insertion Angle Constraint (15 to 75 degrees)
                # Compute angle at the skin surface (top row)
                steps_for_angle = min(10, len(path_candidate) - 1)
                if steps_for_angle > 0:
                    skin_pt = path_candidate[0] # [0, x_entry]
                    deep_pt = path_candidate[steps_for_angle]
                    
                    dy = deep_pt[0] - skin_pt[0] # always positive (going down)
                    dx = deep_pt[1] - skin_pt[1]
                    
                    # Angle relative to horizontal skin surface [0, 180]
                    angle_rad = np.arctan2(dy, dx)
                    angle_deg = float(np.degrees(angle_rad))
                    if angle_deg < 0:
                        angle_deg += 360
                    # Absolute angle relative to closest horizontal side
                    insertion_angle = min(angle_deg, 180.0 - angle_deg)
                else:
                    insertion_angle = 90.0
                    
                if not (15.0 <= insertion_angle <= 75.0):
                    continue # Violation, try another path
                    
                # Reaching here means both vessel clearance and insertion angle are valid!
                reached_skin = current
                best_path = path_candidate
                best_angle = insertion_angle
                break # Found the optimal safe path!
                
            for neighbor, step_dist in self.get_neighbors(current, shape):
                neighbor_risk = cost_grid[neighbor[0], neighbor[1]]
                
                # Treat any high cost >= 1e5 as hard obstacle (vessels)
                if neighbor_risk >= 1e5:
                    continue
                    
                # Curvature Penalty: calculate turn relative to parent node direction
                parent = came_from.get(current)
                if parent is not None:
                    # direction of parent -> current (backward search, so target -> skin)
                    dy1, dx1 = current[0] - parent[0], current[1] - parent[1]
                    len1 = np.sqrt(dy1**2 + dx1**2)
                    
                    # direction of current -> neighbor
                    dy2, dx2 = neighbor[0] - current[0], neighbor[1] - current[1]
                    len2 = np.sqrt(dy2**2 + dx2**2)
                    
                    dot = (dy1 * dy2 + dx1 * dx2) / (len1 * len2 + 1e-8)
                    dot = max(-1.0, min(1.0, dot))
                    
                    # Penalize deviations from straight lines
                    turn_angle = np.arccos(dot)
                    curvature_penalty = self.curvature_weight * turn_angle
                else:
                    curvature_penalty = 0.0
                    
                # Cost function: Distance + beta * Risk + Curvature Penalty
                step_cost = step_dist + self.beta * neighbor_risk + curvature_penalty
                tentative_g = current_g + step_cost
                
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    g_score[neighbor] = tentative_g
                    # Heuristic: Euclidean distance to skin surface (y=0)
                    f_val = tentative_g + neighbor[0]
                    came_from[neighbor] = current
                    heapq.heappush(queue, (f_val, tentative_g, neighbor))
                    
        # Check if we failed to plan a safe path
        if best_path is None or reached_skin is None:
            return {
                "status": "No Safe Catheter Path Found",
                "path": [],
                "entry_point": [],
                "target": [int(target_x), int(target_y)],
                "distance": 0.0,
                "risk_score": 0.0,
                "insertion_angle": 0.0
            }
            
        # Compute final path statistics
        total_dist = 0.0
        for i in range(len(best_path) - 1):
            p1, p2 = best_path[i], best_path[i+1]
            total_dist += np.sqrt((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)
            
        risk_vals = [cost_grid[y, x] for y, x in best_path]
        avg_risk = float(np.mean(risk_vals))
        
        path_xy = [[int(x), int(y)] for y, x in best_path]
        
        return {
            "status": "Safe Path Found",
            "path": path_xy,
            "entry_point": [int(reached_skin[1]), int(reached_skin[0])],
            "target": [int(target_x), int(target_y)],
            "distance": float(total_dist),
            "risk_score": avg_risk,
            "insertion_angle": best_angle
        }
