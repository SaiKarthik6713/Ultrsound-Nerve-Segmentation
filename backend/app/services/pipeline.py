import os
import sys
import torch
import cv2
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional

# Add parent directory to path so we can import packages
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))

from datasets.preprocess import Preprocessor
from models.transunet import TransUNet
from models.unet import UNet
from models.attention_unet import AttentionUNet
from inference.refine import MaskRefiner
from inference.risk_map import RiskMapGenerator
from inference.path_planning import PathPlanner
from inference.confidence import ConfidenceEstimator
from inference.visualization import MedicalVisualizer
from inference.explainability import get_explainability_maps
from backend.app.config import settings
from backend.app.database import db

class AIPipelineManager:
    """
    Coordinates the full clinical AI pipeline from image upload to path visualization.
    Loads and caches model checkpoints to ensure fast, responsive inference.
    """
    def __init__(self):
        self.device = torch.device(settings.DEVICE if torch.cuda.is_available() and settings.DEVICE == "cuda" else "cpu")
        self.model = None
        self.model_type = None
        
        # Instantiate pipeline components
        self.preprocessor = Preprocessor()
        self.refiner = MaskRefiner()
        self.risk_generator = RiskMapGenerator(safe_vessel_dist=15)
        self.planner = PathPlanner()
        self.confidence_estimator = ConfidenceEstimator(mc_passes=10)
        self.visualizer = MedicalVisualizer()

    def get_best_model_name(self) -> str:
        """
        Reads the comparison summary CSV to automatically select the model with the highest Dice Score.
        Defaults to 'transunet' if the file doesn't exist or is empty.
        """
        summary_path = "./logs/results/comparison_summary.csv"
        if os.path.exists(summary_path):
            try:
                df = pd.read_csv(summary_path)
                if not df.empty and "Dice" in df.columns and "Model" in df.columns:
                    best_row = df.loc[df["Dice"].idxmax()]
                    return str(best_row["Model"]).lower()
            except Exception as e:
                print(f"Error reading comparison summary for best model selection: {e}")
        return "transunet"

    def load_model(self, model_type: str = "transunet", checkpoint_path: Optional[str] = None):
        """
        Loads the selected model architecture and caches it.
        """
        if model_type == "best":
            model_type = self.get_best_model_name()
            print(f"Automatically selected best model: {model_type}")

        # If model is already cached, reuse it unless model_type changed
        if self.model is not None and self.model_type == model_type:
            return
            
        print(f"Loading {model_type} into memory on {self.device}...")
        
        if model_type == "unet":
            model = UNet(n_channels=1, n_classes=1)
        elif model_type == "attention_unet":
            model = AttentionUNet(n_channels=1, n_classes=1)
        elif model_type == "transunet":
            model = TransUNet(n_channels=1, n_classes=1)
        else:
            raise ValueError(f"Unsupported model type: {model_type}")
            
        # Try loading checkpoints
        chk_path = checkpoint_path or f"./models/checkpoints/{model_type}_best.pth"
        if os.path.exists(chk_path):
            print(f"Loading checkpoint weights from {chk_path}")
            checkpoint = torch.load(chk_path, map_location=self.device)
            if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
                model.load_state_dict(checkpoint['model_state_dict'])
            elif isinstance(checkpoint, dict):
                model.load_state_dict(checkpoint)
            else:
                model.load_state_dict(checkpoint)
        else:
            print(f"WARNING: Weights checkpoint {chk_path} not found. Running inference with random model initialization.")
            
        model.to(self.device)
        model.eval()
        
        self.model = model
        self.model_type = model_type

    def process_ultrasound(
        self,
        image_path: str,
        user_id: str,
        model_type: str = "transunet",
        explainability: bool = True
    ) -> Dict[str, Any]:
        """
        Executes the end-to-end clinical AI workflow.
        Returns:
          Dict containing base64 images, path statistics, confidence scores, and safety alerts.
        """
        # 1. Load the model (resolving 'best' if needed)
        if model_type == "best":
            model_type = self.get_best_model_name()
        self.load_model(model_type=model_type)
        
        # 2. Preprocess raw ultrasound scan to 256x256
        img_arr = self.preprocessor.preprocess_image(image_path) # Shape: [1, 256, 256]
        img_tensor = torch.tensor(img_arr, dtype=torch.float32).unsqueeze(0).to(self.device) # Shape: [1, 1, 256, 256]
        
        # 3. Load latest confidence weights from MongoDB
        w1, w2, w3 = 0.4, 0.3, 0.3
        if db.db is not None:
            try:
                cfg = db.db["model_configs"].find_one({"type": "confidence_weights"})
                if cfg:
                    w1 = cfg.get("w1", 0.4)
                    w2 = cfg.get("w2", 0.3)
                    w3 = cfg.get("w3", 0.3)
            except Exception as e:
                print(f"Error loading confidence weights: {e}")
                
        self.confidence_estimator.update_weights(w1, w2, w3)

        # 4. Estimate unified confidence (runs MC Dropout + TTA)
        conf_results = self.confidence_estimator.estimate_confidence(
            model=self.model,
            image_tensor=img_tensor,
            device=self.device
        )

        prob_map = conf_results["mean_probability_map"]
        var_map = conf_results["uncertainty_heatmap"]

        # 5. Refined segmentation mask
        refined_mask = self.refiner.refine(prob_map)

        # 6. Generate Explainability Maps (Grad-CAM)
        gradcam_heat_b64 = None
        gradcam_over_b64 = None
        if explainability:
            try:
                # Save maps directly to disk and return Base64 strings
                _, _, _, _, gradcam_heat_b64, gradcam_over_b64 = get_explainability_maps(
                    model=self.model,
                    model_type=self.model_type,
                    image_tensor=img_tensor,
                    raw_image=img_arr[0],
                    save_dir="./outputs/explainability"
                )
            except Exception as e:
                print(f"Explainability map generation failed: {e}")
                
        # Additional visualization: Transformer Attention (if TransUNet)
        transformer_attention_base64 = None
        if explainability and self.model_type == "transunet":
            try:
                with torch.no_grad():
                    _, attn_weights, _ = self.model(img_tensor, return_explainability=True)
                transformer_attention_base64 = self.visualizer.visualize_transformer_attention(attn_weights, grid_size=16, head=0)
            except Exception as e:
                print(f"Transformer attention visualization failed: {e}")
        
        # 7. Risk Map Generation
        risk_map, cost_grid = self.risk_generator.generate_risk_map(
            image=img_arr[0],
            nerve_mask=refined_mask,
            uncertainty_map=var_map
        )
        
        # Save Risk Map to disk
        os.makedirs("./outputs/risk_maps", exist_ok=True)
        import uuid
        fn_id = str(uuid.uuid4())[:8]
        risk_map_img = (risk_map * 255).astype(np.uint8)
        cv2.imwrite(f"./outputs/risk_maps/risk_map_{fn_id}.png", risk_map_img)

        # 8. Safe Catheter Path Planning (A*)
        nerve_indices = np.argwhere(refined_mask > 0.5)
        path_results = None
        
        if len(nerve_indices) > 0:
            target = tuple(nerve_indices.mean(axis=0).astype(int))
            # Calculate distance to vessels for clearance checks
            detected_vessels = self.risk_generator.detect_vessels_heuristic(img_arr[0])
            if np.sum(detected_vessels) > 0:
                non_vessels = cv2.bitwise_not(detected_vessels * 255)
                dist_to_vessels = cv2.distanceTransform(non_vessels, cv2.DIST_L2, 5)
            else:
                dist_to_vessels = np.ones_like(img_arr[0]) * 1000.0
                
            path_results = self.planner.plan_path(cost_grid, target, dist_to_vessels)
            
        # 9. Generate Base64 Visualizations
        img_base64 = self.visualizer.array_to_base64_gray(img_arr[0])
        overlay_base64 = self.visualizer.generate_clinical_overlay(img_arr[0], refined_mask)
        explainability_base64 = self.visualizer.generate_explainability_map(img_arr[0], prob_map)
        uncertainty_base64 = self.visualizer.generate_heatmap(img_arr[0], var_map, "MC Dropout Spatial Variance", colormap=cv2.COLORMAP_HOT)
        
        path_coords = []
        entry_pt = []
        target_pt = []
        distance = 0.0
        risk_score = 0.0
        insertion_angle = 0.0
        path_base64 = ""
        risk_heatmap_base64 = ""
        path_status = "No Safe Catheter Path Found"
        
        if path_results is not None and path_results["status"] == "Safe Path Found":
            path_status = "Safe Path Found"
            path_coords = path_results["path"]
            entry_pt = path_results["entry_point"]
            target_pt = path_results["target"]
            distance = path_results["distance"]
            risk_score = path_results["risk_score"]
            insertion_angle = path_results["insertion_angle"]
            
            # Generate path overlays
            path_base64 = self.visualizer.generate_path_visualization(
                image=img_arr[0],
                path=path_coords,
                entry_point=entry_pt,
                target=target_pt
            )
            risk_heatmap_base64 = self.visualizer.generate_risk_heatmap(
                image=img_arr[0],
                risk_map=risk_map,
                path=path_coords
            )
        else:
            # If path not found or rejected
            path_base64 = img_base64
            risk_heatmap_base64 = self.visualizer.generate_risk_heatmap(img_arr[0], risk_map)
            if len(nerve_indices) > 0:
                target_pt = [int(nerve_indices.mean(axis=1)[0]), int(nerve_indices.mean(axis=0)[0])] # fallback target
            
        # 10. Prepare Safety Warnings
        warning_msg = conf_results["warning_message"]
        if path_status == "No Safe Catheter Path Found":
            if warning_msg:
                warning_msg += " | No Safe Catheter Path Found"
            else:
                warning_msg = "No Safe Catheter Path Found"
                
        has_nerve = bool(len(nerve_indices) > 0)
        
        output_results = {
            "model_type": self.model_type,
            "has_nerve": has_nerve,
            "confidence": conf_results["confidence_score"],
            "prob_confidence": conf_results["probability_confidence"],
            "mc_confidence": conf_results["mc_confidence"],
            "tta_confidence": conf_results["tta_consistency_score"],
            "category": conf_results["category"],
            "is_untrustworthy": conf_results["is_untrustworthy"] or path_status == "No Safe Catheter Path Found",
            "warning_message": warning_msg,
            "path_status": path_status,
            "path_coordinates": path_coords,
            "entry_point": entry_pt,
            "target_point": target_pt,
            "path_distance": distance,
            "path_risk": risk_score,
            "insertion_angle": insertion_angle,
            "visualizations": {
                "original": img_base64,
                "overlay": overlay_base64,
                "explainability": explainability_base64,
                "uncertainty": uncertainty_base64,
                "path": path_base64,
                "risk_heatmap": risk_heatmap_base64,
                "gradcam": gradcam_heat_b64 if gradcam_heat_b64 else explainability_base64,
                "gradcam_overlay": gradcam_over_b64,
                "transformer_attention": transformer_attention_base64
            }
        }
        
        # 11. Store Scan Log in MongoDB (inference_history collection)
        if db.db is not None:
            try:
                db.db["inference_history"].insert_one({
                    "user_id": user_id,
                    "timestamp": datetime.utcnow(),
                    "model_type": self.model_type,
                    "has_nerve": has_nerve,
                    "confidence_score": conf_results["confidence_score"],
                    "category": conf_results["category"],
                    "path_distance": distance,
                    "path_risk": risk_score,
                    "insertion_angle": insertion_angle,
                    "path_status": path_status,
                    "is_untrustworthy": conf_results["is_untrustworthy"] or path_status == "No Safe Catheter Path Found"
                })
            except Exception as e:
                print(f"Error logging scan metadata to database: {e}")
                
        return output_results

# Global singleton instance
pipeline_manager = AIPipelineManager()
