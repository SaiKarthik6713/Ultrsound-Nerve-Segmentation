import cv2
import numpy as np
from scipy.ndimage import label

class MaskRefiner:
    """
    Applies post-processing operations on predicted probability maps:
    - Thresholding
    - Morphological opening and closing
    - Connected component filtering (retains largest component)
    - Boundary smoothing
    """
    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold

    def binarize(self, prob_map: np.ndarray) -> np.ndarray:
        """
        Thresholds prediction probability map into a binary 0-1 mask.
        """
        return (prob_map >= self.threshold).astype(np.uint8)

    def apply_morphology(self, mask: np.ndarray) -> np.ndarray:
        """
        Applies morphological operations (closing to fill holes, opening to remove noise).
        """
        # Kernel sizes optimized for 224x224 ultrasound resolutions
        kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        
        # Close to fill holes inside the nerve
        closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel_close)
        # Open to eliminate tiny isolated noise clusters
        opened = cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel_open)
        return opened

    def filter_connected_components(self, mask: np.ndarray) -> np.ndarray:
        """
        Retains only the largest connected component (representing the nerve bundle)
        and discards scattered false positive clusters.
        """
        labeled_mask, num_features = label(mask)
        if num_features == 0:
            return mask
            
        # Count sizes of each component (excluding background component 0)
        component_sizes = np.bincount(labeled_mask.ravel())
        component_sizes[0] = 0  # ignore background
        
        if len(component_sizes) <= 1:
            return mask
            
        # Get index of the largest component
        largest_component_idx = np.argmax(component_sizes)
        
        # Keep only the largest component
        refined_mask = (labeled_mask == largest_component_idx).astype(np.uint8)
        return refined_mask

    def smooth_boundaries(self, mask: np.ndarray) -> np.ndarray:
        """
        Applies minor Gaussian blur to smooth jaggy segmentation borders.
        """
        if np.sum(mask) == 0:
            return mask
            
        # Apply slight blur and re-threshold
        blurred = cv2.GaussianBlur(mask.astype(float), (5, 5), 0)
        smoothed = (blurred >= 0.5).astype(np.uint8)
        return smoothed

    def refine(self, prob_map: np.ndarray) -> np.ndarray:
        """
        Executes the complete refinement chain.
        """
        # 1. Binarize
        binary = self.binarize(prob_map)
        # 2. Morphology
        morph = self.apply_morphology(binary)
        # 3. Filter components
        cc_filtered = self.filter_connected_components(morph)
        # 4. Smooth
        final_mask = self.smooth_boundaries(cc_filtered)
        return final_mask
