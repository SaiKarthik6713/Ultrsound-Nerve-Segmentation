import cv2
import numpy as np
from typing import Tuple, Dict, Any

class RiskMapGenerator:
    """
    Generates a pixel-wise risk cost grid from ultrasound images, predictions, and uncertainty.
    Enforces clinical safety constraints, avoiding blood vessels and high-density tissues.
    """
    def __init__(self, safe_vessel_dist: int = 15, edge_weight: float = 15.0, uncertainty_weight: float = 30.0):
        self.safe_vessel_dist = safe_vessel_dist
        self.edge_weight = edge_weight
        self.uncertainty_weight = uncertainty_weight

    def detect_vessels_heuristic(self, preprocessed_image: np.ndarray) -> np.ndarray:
        """
        Detects blood vessels heuristically:
        Vessels appear in ultrasound as dark, anechoic, circular/oval regions.
        """
        # Convert image to uint8 [0, 255] if it's float [0, 1]
        img = preprocessed_image.copy()
        if img.max() <= 1.0:
            img = (img * 255).astype(np.uint8)
        else:
            img = img.astype(np.uint8)
            
        if len(img.shape) == 3:
            img = img[0] # remove channel dim if present [1, H, W] -> [H, W]

        # Threshold to isolate dark regions (vessels are anechoic)
        # Typically background is also dark, but we filter by shape circularity
        _, dark_mask = cv2.threshold(img, 45, 255, cv2.THRESH_BINARY_INV)

        # Connected component analysis to find circular/tubular shapes
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(dark_mask)
        vessel_mask = np.zeros_like(img, dtype=np.uint8)

        for i in range(1, num_labels):
            area = stats[i, cv2.CC_STAT_AREA]
            # Ignore tiny noise or huge background components
            if 40 < area < 1500:
                component_mask = (labels == i).astype(np.uint8)
                contours, _ = cv2.findContours(component_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                if contours:
                    perimeter = cv2.arcLength(contours[0], True)
                    if perimeter > 0:
                        # Circularity = 4 * pi * Area / Perimeter^2
                        circularity = 4 * np.pi * area / (perimeter ** 2)
                        
                        # Vessels in cross-section are highly circular/oval (circularity > 0.45)
                        if circularity > 0.45:
                            vessel_mask = cv2.bitwise_or(vessel_mask, component_mask)

        return vessel_mask

    def get_edge_density(self, preprocessed_image: np.ndarray) -> np.ndarray:
        """
        Computes Canny edge density to identify boundaries of dense tissues, bones, or tendons.
        """
        img = preprocessed_image.copy()
        if img.max() <= 1.0:
            img = (img * 255).astype(np.uint8)
        else:
            img = img.astype(np.uint8)
            
        if len(img.shape) == 3:
            img = img[0]

        # Canny edge detection
        edges = cv2.Canny(img, 30, 100)
        
        # Blur edges to create a smooth cost transition zone
        blurred_edges = cv2.GaussianBlur(edges.astype(float), (15, 15), 0)
        # Normalize to [0, 1]
        if blurred_edges.max() > 0:
            blurred_edges /= blurred_edges.max()
            
        return blurred_edges

    def generate_risk_map(
        self,
        image: np.ndarray,
        nerve_mask: np.ndarray,
        uncertainty_map: np.ndarray = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Combines all risk components into a single risk cost map R(x, y) in range [1, 100].
        Returns:
          - risk_map: The visual risk heatmap in [0, 1]
          - cost_grid: The traversal cost grid for A* planning (incorporating obstacles)
        """
        # Ensure 2D shapes [H, W]
        img_2d = image[0] if len(image.shape) == 3 else image
        nerve_2d = nerve_mask[0] if len(nerve_mask.shape) == 3 else nerve_mask
        
        if uncertainty_map is not None:
            unc_2d = uncertainty_map[0] if len(uncertainty_map.shape) == 3 else uncertainty_map
        else:
            unc_2d = np.zeros_like(img_2d)

        # 1. Base Cost: Small flat traversal cost
        cost_grid = np.ones_like(img_2d, dtype=np.float32)

        # 2. Add Edge/Tissue Density Cost
        edges = self.get_edge_density(img_2d)
        cost_grid += edges * self.edge_weight

        # 3. Add Prediction Uncertainty Cost
        cost_grid += unc_2d * self.uncertainty_weight

        # 4. Add Vessel Avoidance & Buffer Zone Obstacles
        detected_vessels = self.detect_vessels_heuristic(img_2d)
        
        # Compute Distance Transform from vessels to enforce safety margin
        if np.sum(detected_vessels) > 0:
            # distance transform returns distance to nearest zero pixel
            # so we invert the vessel mask
            non_vessels = cv2.bitwise_not(detected_vessels * 255)
            dist_to_vessels = cv2.distanceTransform(non_vessels, cv2.DIST_L2, 5)
            
            # Apply safety buffer zone constraint (minimum safe vessel distance)
            # If distance is less than safety distance, assign infinite cost (avoidance)
            cost_grid[dist_to_vessels < self.safe_vessel_dist] = 1e6 # Obstacle marker
        
        # 5. Nerve Boundary Cost (except for Nerve Center)
        # Find nerve center of mass
        nerve_indices = np.argwhere(nerve_2d > 0.5)
        if len(nerve_indices) > 0:
            center = nerve_indices.mean(axis=0).astype(int) # [y, x]
            
            # Increase cost of nerve boundary to guide path directly to center
            # without sliding along the nerve boundary
            nerve_dist = cv2.distanceTransform(nerve_2d.astype(np.uint8), cv2.DIST_L2, 5)
            # Boundary has high cost, center has low cost
            boundary_cost = (nerve_2d > 0.5).astype(np.float32) * (1.0 - (nerve_dist / (nerve_dist.max() + 1e-6)))
            cost_grid += boundary_cost * 25.0
            
            # Target center of mass itself has low traversal cost
            # Make a small 5x5 target area with 0 extra cost
            y, x = center
            cost_grid[max(0, y-2):min(cost_grid.shape[0], y+3), max(0, x-2):min(cost_grid.shape[1], x+3)] = 1.0

        # Normal visual risk map (normalized representation of risk factors in [0, 1])
        # Clipping out the infinite obstacle costs first to make it plottable
        visual_cost = cost_grid.copy()
        visual_cost[visual_cost > 1000.0] = 100.0
        
        risk_map = (visual_cost - visual_cost.min()) / (visual_cost.max() - visual_cost.min() + 1e-6)

        return risk_map, cost_grid
