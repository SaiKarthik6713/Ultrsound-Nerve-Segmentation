import cv2
import numpy as np
import matplotlib
matplotlib.use('Agg') # Non-interactive backend for headless web servers
import matplotlib.pyplot as plt
import io
import base64
from typing import List, Tuple, Dict, Any, Optional

class MedicalVisualizer:
    """
    Generates clinical overlays and heatmaps for the React dashboard.
    Converts matplotlib plots into base64-encoded strings.
    """
    def __init__(self, color_map: str = 'jet'):
        self.color_map = color_map

    def grad_cam(self, model, input_tensor, target_layer, device='cpu'):
        """
        Computes Grad-CAM for a given model and input.
        Args:
            model: The segmentation model (must support hooks).
            input_tensor: Input image tensor (1, C, H, W).
            target_layer: Layer to compute Grad-CAM for (e.g., last conv layer).
            device: Device to run on.
        Returns:
            gradcam_map: 2D numpy array (H, W) normalized to [0, 1].
        """
        model.eval()
        input_tensor = input_tensor.to(device)
        gradients = []
        activations = []

        def backward_hook(module, grad_input, grad_output):
            gradients.append(grad_output[0].detach())

        def forward_hook(module, input, output):
            activations.append(output.detach())

        handle_fwd = target_layer.register_forward_hook(forward_hook)
        handle_bwd = target_layer.register_backward_hook(backward_hook)

        output = model(input_tensor)
        if isinstance(output, tuple):
            output = output[0]
        pred = output.squeeze().mean()  # Use mean activation for Grad-CAM
        model.zero_grad()
        pred.backward(retain_graph=True)

        grads_val = gradients[0].cpu().numpy()[0]
        acts_val = activations[0].cpu().numpy()[0]
        weights = grads_val.mean(axis=(1, 2), keepdims=True)
        gradcam = np.maximum(np.sum(weights * acts_val, axis=0), 0)
        gradcam = (gradcam - gradcam.min()) / (gradcam.max() - gradcam.min() + 1e-6)

        handle_fwd.remove()
        handle_bwd.remove()
        return gradcam

    def visualize_transformer_attention(self, attention_weights, grid_size=16, head=0):
        """
        Visualizes transformer self-attention map for a given head and layer.
        Args:
            attention_weights: List of attention tensors from each layer (B, num_heads, N, N)
            grid_size: Spatial size (default 16 for 16x16 grid on 256x256 input)
            head: Which attention head to visualize
        Returns:
            base64-encoded heatmap image string
        """
        if not attention_weights or attention_weights[0] is None:
            return None
        # Use the last layer's attention
        attn = attention_weights[-1]  # (B, num_heads, N, N)
        attn = attn[0, head].detach().cpu().numpy()  # (N, N)
        # Average attention over all tokens to get spatial map
        attn_map = attn.mean(axis=0).reshape(grid_size, grid_size)
        # Normalize
        attn_map = (attn_map - attn_map.min()) / (attn_map.max() - attn_map.min() + 1e-6)
        # Visualize as heatmap
        fig, ax = plt.subplots(figsize=(4, 4))
        im = ax.imshow(attn_map, cmap='hot')
        ax.axis('off')
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        fig.patch.set_facecolor('#0c1224')
        img_str = self.fig_to_base64(fig)
        return img_str

    def fig_to_base64(self, fig: plt.Figure) -> str:
        """
        Converts a Matplotlib figure to a base64 encoded PNG string.
        """
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight', pad_inches=0.1, dpi=120)
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)
        return f"data:image/png;base64,{img_str}"

    def array_to_base64_gray(self, arr: np.ndarray) -> str:
        """
        Converts a 2D grayscale array directly to a base64 string.
        """
        # Scale to [0, 255]
        norm = (arr - arr.min()) / (arr.max() - arr.min() + 1e-6)
        uint_arr = (norm * 255).astype(np.uint8)
        _, buffer = cv2.imencode('.png', uint_arr)
        img_str = base64.b64encode(buffer).decode('utf-8')
        return f"data:image/png;base64,{img_str}"

    def generate_clinical_overlay(
        self,
        image: np.ndarray,
        mask: np.ndarray,
        alpha: float = 0.35
    ) -> str:
        """
        Generates a semi-transparent green mask overlay on the original ultrasound.
        """
        img_2d = image[0] if len(image.shape) == 3 else image
        mask_2d = mask[0] if len(mask.shape) == 3 else mask
        
        # Normalize image to [0, 255]
        img_norm = ((img_2d - img_2d.min()) / (img_2d.max() - img_2d.min() + 1e-6) * 255).astype(np.uint8)
        
        # Convert image to RGB
        img_rgb = cv2.cvtColor(img_norm, cv2.COLOR_GRAY2RGB)
        
        # Create green overlay mask
        green_overlay = img_rgb.copy()
        green_overlay[mask_2d > 0.5] = [0, 255, 0] # Green for nerve
        
        # Blend
        blended = cv2.addWeighted(img_rgb, 1 - alpha, green_overlay, alpha, 0)
        
        _, buffer = cv2.imencode('.png', blended)
        img_str = base64.b64encode(buffer).decode('utf-8')
        return f"data:image/png;base64,{img_str}"

    def generate_path_visualization(
        self,
        image: np.ndarray,
        path: List[List[int]],
        entry_point: List[int],
        target: List[int]
    ) -> str:
        """
        Draws the A* trajectory path on the original image with entry and target nodes.
        """
        img_2d = image[0] if len(image.shape) == 3 else image
        img_norm = ((img_2d - img_2d.min()) / (img_2d.max() - img_2d.min() + 1e-6) * 255).astype(np.uint8)
        img_rgb = cv2.cvtColor(img_norm, cv2.COLOR_GRAY2RGB)
        
        # Draw path line
        if len(path) > 1:
            for i in range(len(path) - 1):
                p1 = tuple(path[i])   # [x, y]
                p2 = tuple(path[i+1])
                cv2.line(img_rgb, p1, p2, (0, 242, 254), 2) # Cyan path
                
        # Draw entry point (yellow)
        cv2.circle(img_rgb, tuple(entry_point), 5, (245, 158, 11), -1)
        # Draw target nerve center (green)
        cv2.circle(img_rgb, tuple(target), 5, (16, 185, 129), -1)
        
        _, buffer = cv2.imencode('.png', img_rgb)
        img_str = base64.b64encode(buffer).decode('utf-8')
        return f"data:image/png;base64,{img_str}"

    def generate_heatmap(
        self,
        image: np.ndarray,
        heatmap_data: np.ndarray,
        title: str,
        colormap: int = cv2.COLORMAP_JET,
        overlay: bool = True
    ) -> str:
        """
        Generates a colored heatmap. Optionally overlays it on the ultrasound image.
        """
        img_2d = image[0] if len(image.shape) == 3 else image
        img_norm = ((img_2d - img_2d.min()) / (img_2d.max() - img_2d.min() + 1e-6) * 255).astype(np.uint8)
        img_rgb = cv2.cvtColor(img_norm, cv2.COLOR_GRAY2RGB)
        
        # Normalize heatmap data
        h_norm = ((heatmap_data - heatmap_data.min()) / (heatmap_data.max() - heatmap_data.min() + 1e-6) * 255).astype(np.uint8)
        # Apply colormap
        h_colored = cv2.applyColorMap(h_norm, colormap)
        
        if overlay:
            # Blend 50/50
            result = cv2.addWeighted(img_rgb, 0.5, h_colored, 0.5, 0)
        else:
            result = h_colored
            
        fig, ax = plt.subplots(figsize=(4, 4))
        ax.imshow(result)
        ax.axis('off')
        ax.set_title(title, color='white', fontsize=12, pad=5)
        fig.patch.set_facecolor('#0c1224') # Set match dashboard background var
        
        return self.fig_to_base64(fig)

    def generate_explainability_map(
        self,
        image: np.ndarray,
        mean_pred_map: np.ndarray
    ) -> str:
        """
        Generates an attention-like activation heatmap for explainability.
        Highlights areas of high segmentation activation.
        """
        # Activation comes from prediction map itself (representing attention on the target)
        # Apply a soft Gaussian filter to create a warm spotlight effect on active zones
        attention = cv2.GaussianBlur(mean_pred_map, (15, 15), 0)
        return self.generate_heatmap(
            image=image,
            heatmap_data=attention,
            title="AI Model Attention Map",
            colormap=cv2.COLORMAP_HOT,
            overlay=True
        )

    def generate_risk_heatmap(
        self,
        image: np.ndarray,
        risk_map: np.ndarray,
        path: List[List[int]] = None
    ) -> str:
        """
        Generates the visual risk heatmap. If a path is provided, draws it over the heatmap.
        """
        img_2d = image[0] if len(image.shape) == 3 else image
        img_norm = ((img_2d - img_2d.min()) / (img_2d.max() - img_2d.min() + 1e-6) * 255).astype(np.uint8)
        img_rgb = cv2.cvtColor(img_norm, cv2.COLOR_GRAY2RGB)
        
        # Colorize risk map (using JET or custom mapping)
        risk_norm = ((risk_map - risk_map.min()) / (risk_map.max() - risk_map.min() + 1e-6) * 255).astype(np.uint8)
        risk_colored = cv2.applyColorMap(risk_norm, colormap=cv2.COLORMAP_JET)
        
        # Blend risk map with original grayscale scan
        blended = cv2.addWeighted(img_rgb, 0.4, risk_colored, 0.6, 0)
        
        # Draw path if provided
        if path and len(path) > 1:
            for i in range(len(path) - 1):
                p1 = tuple(path[i])
                p2 = tuple(path[i+1])
                cv2.line(blended, p1, p2, (255, 255, 255), 2) # Draw path in white
                
        fig, ax = plt.subplots(figsize=(4, 4))
        ax.imshow(blended)
        ax.axis('off')
        ax.set_title("Vessel-Avoiding Risk Map", color='white', fontsize=12, pad=5)
        fig.patch.set_facecolor('#0c1224')
        
        return self.fig_to_base64(fig)
