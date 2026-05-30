import torch
import numpy as np
from typing import Tuple, Dict, Any

class ConfidenceEstimator:
    """
    Computes a clinically meaningful combined confidence score using:
    Confidence = w1 * Softmax + w2 * Test-Time Augmentation + w3 * Monte Carlo Dropout Stability
    
    Default weights:
        w1 (Softmax Probability Margin) = 0.4
        w2 (Test-Time Augmentation) = 0.3
        w3 (Monte Carlo Dropout Stability) = 0.3
    
    Reliability Categories:
        High: >= 85%
        Medium: 70-85%
        Low: < 70% (Triggers: "Manual Clinical Review Recommended")
    """
    def __init__(
        self,
        mc_passes: int = 10,
        w1: float = 0.4,
        w2: float = 0.3,
        w3: float = 0.3
    ):
        self.mc_passes = mc_passes
        self.w1 = w1
        self.w2 = w2
        self.w3 = w3

    def update_weights(self, w1: float, w2: float, w3: float):
        """
        Dynamically updates the fusion weights.
        """
        self.w1 = w1
        self.w2 = w2
        self.w3 = w3

    def enable_dropout(self, model: torch.nn.Module):
        """
        Keeps dropout layers active at test time to allow Monte Carlo sampling.
        """
        for m in model.modules():
            if m.__class__.__name__.startswith('Dropout'):
                m.train()

    def run_mc_dropout(
        self,
        model: torch.nn.Module,
        image_tensor: torch.Tensor,
        device: torch.device
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Runs multiple forward passes with dropout enabled to estimate prediction variance.
        Returns:
          - mean_pred: Average probability map
          - var_map: Variance (uncertainty) map
        """
        model.eval()
        self.enable_dropout(model)
        
        preds = []
        with torch.no_grad():
            for _ in range(self.mc_passes):
                with torch.cuda.amp.autocast(enabled=(device.type == 'cuda')):
                    out = model(image_tensor)
                
                out_sig = out.detach()
                # Conditionally apply sigmoid if outputs are logits (outside [0, 1])
                if out_sig.min() < 0.0 or out_sig.max() > 1.0:
                    out_sig = torch.sigmoid(out_sig)
                    
                preds.append(out_sig.cpu().numpy()[0, 0])
                
        preds = np.stack(preds, axis=0) # Shape: [N_passes, H, W]
        mean_pred = np.mean(preds, axis=0)
        var_map = np.var(preds, axis=0)
        
        return mean_pred, var_map

    def run_tta_consistency(
        self,
        model: torch.nn.Module,
        image_tensor: torch.Tensor,
        device: torch.device
    ) -> Tuple[np.ndarray, float]:
        """
        Computes consistency by comparing original prediction and flipped prediction.
        """
        model.eval()
        with torch.no_grad():
            with torch.cuda.amp.autocast(enabled=(device.type == 'cuda')):
                orig_out = model(image_tensor)
                orig_sig = orig_out.detach()
                if orig_sig.min() < 0.0 or orig_sig.max() > 1.0:
                    orig_sig = torch.sigmoid(orig_sig)
                orig_pred = orig_sig.cpu().numpy()[0, 0]
                
            # Flip image horizontally
            flipped_tensor = torch.flip(image_tensor, dims=[3]) # Shape: [B, C, H, W]
            with torch.cuda.amp.autocast(enabled=(device.type == 'cuda')):
                flipped_out = model(flipped_tensor)
                flipped_sig = flipped_out.detach()
                if flipped_sig.min() < 0.0 or flipped_sig.max() > 1.0:
                    flipped_sig = torch.sigmoid(flipped_sig)
                flipped_pred = flipped_sig.cpu().numpy()[0, 0]
                
        flipped_back_pred = np.fliplr(flipped_pred)
        
        # Calculate dice consistency between predictions
        intersection = np.sum(orig_pred * flipped_back_pred)
        union = np.sum(orig_pred) + np.sum(flipped_back_pred)
        
        if union == 0:
            tta_score = 1.0
        else:
            tta_score = (2.0 * intersection) / (union + 1e-6)
            
        return orig_pred, float(tta_score)

    def estimate_confidence(
        self,
        model: torch.nn.Module,
        image_tensor: torch.Tensor,
        device: torch.device
    ) -> Dict[str, Any]:
        """
        Computes the unified clinical confidence score.
        """
        # 1. Run MC Dropout to get mean prediction and uncertainty variance map
        mean_pred, var_map = self.run_mc_dropout(model, image_tensor, device)
        
        # 2. Run TTA consistency check
        _, tta_score = self.run_tta_consistency(model, image_tensor, device)
        
        # 3. Softmax/Sigmoid Probability Confidence
        # Measure distance from decision boundary (0.5). Map [0, 1] to [1, 0, 1]
        prob_conf_map = np.abs(mean_pred - 0.5) * 2.0
        
        # Focus on the predicted nerve region if present
        interest_mask = mean_pred > 0.15
        if np.sum(interest_mask) > 0:
            avg_softmax_conf = float(np.mean(prob_conf_map[interest_mask]))
            # Maximum variance of a Bernoulli variable is 0.25 (when p=0.5)
            # Stability = 1.0 - 4.0 * variance
            avg_stability = float(1.0 - 4.0 * np.mean(var_map[interest_mask]))
        else:
            avg_softmax_conf = float(np.mean(prob_conf_map))
            avg_stability = float(1.0 - 4.0 * np.mean(var_map))
            
        avg_stability = max(0.0, min(1.0, avg_stability))
        
        # 4. Fused Weighted Score: w1 * Softmax + w2 * TTA + w3 * Stability
        combined_score = (
            self.w1 * avg_softmax_conf +
            self.w2 * tta_score +
            self.w3 * avg_stability
        )
        combined_score = float(max(0.0, min(1.0, combined_score)))
        
        # Reliability Categories
        if combined_score >= 0.85:
            category = "High"
            warning_msg = ""
        elif combined_score >= 0.70:
            category = "Medium"
            warning_msg = ""
        else:
            category = "Low"
            warning_msg = "Manual Clinical Review Recommended"
            
        return {
            "confidence_score": combined_score,
            "probability_confidence": avg_softmax_conf,
            "mc_uncertainty_score": float(np.mean(var_map)),
            "mc_confidence": avg_stability, # stability
            "tta_consistency_score": tta_score,
            "uncertainty_heatmap": var_map,
            "mean_probability_map": mean_pred,
            "category": category,
            "is_untrustworthy": category == "Low",
            "warning_message": warning_msg
        }
