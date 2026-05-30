import sys
import os

# Add parent directory to path so we can import models
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import torch
from models.unet import UNet
from models.attention_unet import AttentionUNet
from models.transunet import TransUNet
from inference.explainability import get_explainability_maps
from inference.confidence import ConfidenceEstimator

def test_models():
    print("=" * 60)
    print("Verifying Model Architectures & Gradient Flow at 256x256")
    print("=" * 60)
    
    # Input tensor representing: [Batch=2, Channel=1 (Grayscale), Height=256, Width=256]
    dummy_input = torch.randn(2, 1, 256, 256)
    print(f"Dummy input shape: {dummy_input.shape}")
    
    models_to_test = {
        "U-Net": UNet(n_channels=1, n_classes=1),
        "Attention U-Net": AttentionUNet(n_channels=1, n_classes=1),
        "TransUNet (Hybrid ViT)": TransUNet(n_channels=1, n_classes=1)
    }
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Running verification on target device: {device}")
    
    for name, model in models_to_test.items():
        print(f"\nTesting {name}...")
        try:
            model.to(device)
            model.eval()
            
            # Forward pass
            test_tensor = dummy_input.to(device)
            output = model(test_tensor)
            print(f"  Forward output shape: {output.shape}")
            assert output.shape == (2, 1, 256, 256), f"Shape mismatch: {output.shape}"
            
            # Verify custom Grad-CAM explainability generation on single input
            print("  Verifying Grad-CAM module...")
            raw_img = dummy_input[0, 0].numpy()
            single_input = dummy_input[0:1].to(device)
            
            # Mock gradients flow for Grad-CAM
            single_input.requires_grad = True
            
            # Import specific model name for selector inside explainability
            model_type = "unet"
            if "Attention" in name:
                model_type = "attention_unet"
            elif "TransUNet" in name:
                model_type = "transunet"
                
            _, heatmap, overlay, _, _, _ = get_explainability_maps(
                model=model,
                model_type=model_type,
                image_tensor=single_input,
                raw_image=raw_img,
                save_dir="./outputs/explainability"
            )
            print(f"  Grad-CAM check passed. Heatmap shape: {heatmap.shape}")
            
            # Verify confidence generation
            print("  Verifying Confidence estimator...")
            estimator = ConfidenceEstimator(mc_passes=3) # small passes for test speed
            conf = estimator.estimate_confidence(model, single_input, device)
            print(f"  Confidence check passed. Score: {conf['confidence_score']:.4f}, Category: {conf['category']}")
            
        except Exception as e:
            print(f"  ERROR testing {name}: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
            
    print("\n" + "=" * 60)
    print("ALL MODELS, GRAD-CAM, AND CONFIDENCE EVALUATIONS PASSED!")
    print("=" * 60)

if __name__ == "__main__":
    test_models()
