import os
import cv2
import numpy as np
import torch
import torch.nn as nn
from typing import Dict, Any, Tuple

class GradCAM:
    """
    Computes Gradient-weighted Class Activation Mapping (Grad-CAM) for segmentations.
    Supports U-Net, Attention U-Net, and TransUNet bottlenecks.
    """
    def __init__(self, model: nn.Module, target_layer: nn.Module, is_transformer: bool = False):
        self.model = model
        self.target_layer = target_layer
        self.is_transformer = is_transformer
        
        self.gradients = None
        self.activations = None
        self.handlers = []
        
        # Register hooks
        self._register_hooks()

    def _register_hooks(self):
        def forward_hook(module, input, output):
            self.activations = output

        def backward_hook(module, grad_in, grad_out):
            self.gradients = grad_out[0]

        # Register forward and backward hooks
        self.handlers.append(self.target_layer.register_forward_hook(forward_hook))
        self.handlers.append(self.target_layer.register_full_backward_hook(backward_hook))

    def remove_hooks(self):
        for h in self.handlers:
            h.remove()
        self.handlers = []

    def generate_cam(self, input_tensor: torch.Tensor) -> np.ndarray:
        """
        Executes forward & backward passes to compute the Grad-CAM activation grid.
        Returns:
          2D numpy array [H, W] normalized to [0, 1]
        """
        self.model.zero_grad()
        
        # Forward pass
        output = self.model(input_tensor)
        
        # Target score: sum of all predicted nerve probability values
        # This tells us where the model focuses to make its positive predictions
        score = output.sum()
        score.backward()
        
        # Retrieve activations and gradients
        # Shape: [B, C, H, W] for CNNs or [B, L, D] for Transformers
        act = self.activations.detach()
        grad = self.gradients.detach()
        
        if self.is_transformer:
            # act shape: [B, 256, 512] (where 256 = 16x16 grid patches)
            # grad shape: [B, 256, 512]
            # Average gradients along sequence dim (1) to get weights of size [B, 1, 512]
            weights = grad.mean(dim=1, keepdim=True)
            # Weighted sum along channels: [B, 256]
            cam = (weights * act).sum(dim=-1)
            # Reshape back to 2D grid: [B, 16, 16]
            cam = cam.view(input_tensor.size(0), 16, 16)
            cam = cam.cpu().numpy()[0]
        else:
            # act shape: [B, C, H, W]
            # Average gradients along H and W to get weights of size [B, C, 1, 1]
            weights = grad.mean(dim=(2, 3), keepdim=True)
            # Weighted sum of activations across channels: [B, H, W]
            cam = (weights * act).sum(dim=1)
            cam = cam.cpu().numpy()[0]
            
        # Apply ReLU (keep only positive contributions to decision)
        cam = np.maximum(cam, 0)
        
        # Resize to input dimensions (256x256)
        cam = cv2.resize(cam, (256, 256))
        
        # Normalize to [0, 1]
        cam_min, cam_max = cam.min(), cam.max()
        if cam_max > cam_min:
            cam = (cam - cam_min) / (cam_max - cam_min + 1e-8)
        else:
            cam = np.zeros_like(cam)
            
        return cam


def get_explainability_maps(
    model: nn.Module,
    model_type: str,
    image_tensor: torch.Tensor,
    raw_image: np.ndarray,
    save_dir: str = "./outputs/explainability"
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, str, str, str]:
    """
    Orchestrates hook registration, runs Grad-CAM, colorizes heatmaps,
    blends overlays, and saves outputs.
    Returns:
      (raw_activation, heatmap_color, overlay_image, raw_b64, heatmap_b64, overlay_b64)
    """
    os.makedirs(save_dir, exist_ok=True)
    is_transformer = False
    
    # 1. Select hook target layer based on model type
    if model_type == "unet":
        # Target down4 bottleneck double conv block
        target_layer = model.down4.maxpool_conv[1].double_conv[3] # Final Conv2d in down4 block
    elif model_type == "attention_unet":
        # Target down4 bottleneck block
        target_layer = model.down4.maxpool_conv[1].double_conv[3]
    elif model_type == "transunet":
        # Target last transformer encoder layer's transformer_encoder block
        target_layer = model.transformer_encoder
        is_transformer = True
    else:
        raise ValueError(f"Unknown model architecture: {model_type}")

    # 2. Instantiate GradCAM
    cam_generator = GradCAM(model, target_layer, is_transformer=is_transformer)
    
    try:
        # Generate 2D raw cam map
        raw_cam = cam_generator.generate_cam(image_tensor)
    finally:
        # Crucial: Always remove PyTorch hooks to avoid memory leaks
        cam_generator.remove_hooks()
        
    # 3. Create Heatmap and Overlay
    # Raw scan needs to be [0, 255] uint8
    if raw_image.max() <= 1.0:
        raw_img_8 = (raw_image * 255).astype(np.uint8)
    else:
        raw_img_8 = raw_image.astype(np.uint8)
        
    if len(raw_img_8.shape) == 3:
        raw_img_8 = raw_img_8[0]
        
    raw_img_rgb = cv2.cvtColor(raw_img_8, cv2.COLOR_GRAY2RGB)
    
    # Generate JET colorized heatmap
    cam_8 = (raw_cam * 255).astype(np.uint8)
    heatmap = cv2.applyColorMap(cam_8, cv2.COLORMAP_JET)
    
    # Blend overlay 70% scan + 30% heatmap
    overlay = cv2.addWeighted(raw_img_rgb, 0.7, heatmap, 0.3, 0)
    
    # Save outputs to disk
    import uuid
    fn_id = str(uuid.uuid4())[:8]
    
    raw_path = os.path.join(save_dir, f"{model_type}_raw_{fn_id}.png")
    heat_path = os.path.join(save_dir, f"{model_type}_heat_{fn_id}.png")
    over_path = os.path.join(save_dir, f"{model_type}_overlay_{fn_id}.png")
    
    cv2.imwrite(raw_path, cam_8)
    cv2.imwrite(heat_path, heatmap)
    cv2.imwrite(over_path, overlay)
    
    # Convert to Base64
    import base64
    _, buf_raw = cv2.imencode('.png', cam_8)
    _, buf_heat = cv2.imencode('.png', heatmap)
    _, buf_over = cv2.imencode('.png', overlay)
    
    b64_raw = f"data:image/png;base64,{base64.b64encode(buf_raw).decode('utf-8')}"
    b64_heat = f"data:image/png;base64,{base64.b64encode(buf_heat).decode('utf-8')}"
    b64_over = f"data:image/png;base64,{base64.b64encode(buf_over).decode('utf-8')}"
    
    return raw_cam, heatmap, overlay, b64_raw, b64_heat, b64_over
