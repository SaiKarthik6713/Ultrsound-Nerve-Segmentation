import os
import json
import numpy as np
from PIL import Image
from collections import Counter
from typing import Dict, Any, List, Tuple

def verify_dataset(train_dir: str = "./train", test_dir: str = "./test") -> Dict[str, Any]:
    print("=" * 60)
    print("Dataset Diagnostics & Health Verification")
    print("=" * 60)
    
    os.makedirs("./logs", exist_ok=True)
    
    report = {
        "status": "Healthy",
        "timestamp": "",
        "errors": [],
        "train": {
            "total_files": 0,
            "images_count": 0,
            "masks_count": 0,
            "missing_masks": [],
            "orphan_masks": [],
            "resolutions": {}
        },
        "test": {
            "total_files": 0,
            "images_count": 0
        },
        "splits": {
            "total_patients": 0,
            "train_patients": 0,
            "val_patients": 0,
            "test_patients": 0,
            "train_images": 0,
            "val_images": 0,
            "test_images": 0
        }
    }
    
    # 1. Verify Train Directory
    if not os.path.exists(train_dir):
        msg = f"Train directory '{train_dir}' does not exist!"
        report["status"] = "Corrupted"
        report["errors"].append(msg)
        print(f"ERROR: {msg}")
        return report
        
    all_train_files = os.listdir(train_dir)
    report["train"]["total_files"] = len(all_train_files)
    
    train_images = []
    train_masks = []
    
    for f in all_train_files:
        if f.endswith(".tif"):
            if f.endswith("_mask.tif"):
                train_masks.append(f)
            else:
                train_images.append(f)
                
    report["train"]["images_count"] = len(train_images)
    report["train"]["masks_count"] = len(train_masks)
    
    # Check pairings
    image_names = {os.path.splitext(img)[0] for img in train_images}
    mask_bases = {mask.replace("_mask.tif", "") for mask in train_masks}
    
    missing_masks = list(image_names - mask_bases)
    orphan_masks = list(mask_bases - image_names)
    
    report["train"]["missing_masks"] = [f"{m}_mask.tif" for m in missing_masks]
    report["train"]["orphan_masks"] = [f"{o}.tif" for o in orphan_masks]
    
    if missing_masks or orphan_masks:
        report["status"] = "Warnings Active"
        if missing_masks:
            report["errors"].append(f"Found {len(missing_masks)} images missing corresponding masks.")
        if orphan_masks:
            report["errors"].append(f"Found {len(orphan_masks)} masks missing corresponding raw scans.")
            
    # Check resolutions
    resolutions = []
    # Sample up to 100 images to prevent slow I/O
    sample_images = train_images[:100]
    for img_name in sample_images:
        try:
            with Image.open(os.path.join(train_dir, img_name)) as img:
                resolutions.append(img.size) # (width, height)
        except Exception as e:
            report["status"] = "Corrupted"
            report["errors"].append(f"Image {img_name} failed to open: {str(e)}")
            
    res_counts = Counter(resolutions)
    report["train"]["resolutions"] = {f"{w}x{h}": c for (w, h), c in res_counts.items()}
    
    # 2. Verify Test Directory
    if os.path.exists(test_dir):
        all_test_files = os.listdir(test_dir)
        report["test"]["total_files"] = len(all_test_files)
        test_images = [f for f in all_test_files if f.endswith(".tif") and not f.endswith("_mask.tif")]
        report["test"]["images_count"] = len(test_images)
    else:
        report["test"]["images_count"] = 0
        
    # 3. Patient-aware splits calculation
    # Group by patient ID (the prefix before the underscore)
    patient_to_files = {}
    for f in train_images:
        patient_id = f.split("_")[0]
        if patient_id not in patient_to_files:
            patient_to_files[patient_id] = []
        patient_to_files[patient_id].append(f)
        
    patients = sorted(list(patient_to_files.keys()))
    num_patients = len(patients)
    
    # Run deterministic split ratios: Train=70%, Val=15%, Test=15%
    np.random.seed(42)
    shuffled_patients = patients.copy()
    np.random.shuffle(shuffled_patients)
    
    num_test = int(num_patients * 0.15)
    num_val = int(num_patients * 0.15)
    
    test_patients = shuffled_patients[:num_test]
    val_patients = shuffled_patients[num_test:num_test + num_val]
    train_patients = shuffled_patients[num_test + num_val:]
    
    report["splits"]["total_patients"] = num_patients
    report["splits"]["train_patients"] = len(train_patients)
    report["splits"]["val_patients"] = len(val_patients)
    report["splits"]["test_patients"] = len(test_patients)
    
    report["splits"]["train_images"] = sum(len(patient_to_files[p]) for p in train_patients)
    report["splits"]["val_images"] = sum(len(patient_to_files[p]) for p in val_patients)
    report["splits"]["test_images"] = sum(len(patient_to_files[p]) for p in test_patients)
    
    # Generate timestamp
    import datetime
    report["timestamp"] = datetime.datetime.now().isoformat()
    
    # Write outputs
    json_path = "./logs/dataset_report.json"
    txt_path = "./logs/dataset_report.txt"
    
    # Write JSON
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        
    # Write Text
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("============================================================\n")
        f.write("SMARTNERVE AI - DATASET DIAGNOSTICS REPORT\n")
        f.write("============================================================\n")
        f.write(f"Timestamp:       {report['timestamp']}\n")
        f.write(f"Health Status:   {report['status']}\n")
        if report['errors']:
            f.write("Errors/Warnings:\n")
            for err in report['errors']:
                f.write(f"  - {err}\n")
        f.write("------------------------------------------------------------\n")
        f.write("FILE COUNTERS:\n")
        f.write(f"  Total Training Images: {report['train']['images_count']}\n")
        f.write(f"  Total Training Masks:  {report['train']['masks_count']}\n")
        f.write(f"  Total Testing Images:  {report['test']['images_count']}\n")
        f.write("------------------------------------------------------------\n")
        f.write("IMAGE RESOLUTIONS (SAMPLE):\n")
        for res, count in report['train']['resolutions'].items():
            f.write(f"  - {res}: {count} files\n")
        f.write("------------------------------------------------------------\n")
        f.write("PATIENT SPLIT SCHEME (LEAK-PROOF):\n")
        f.write(f"  Total Subjects:      {report['splits']['total_patients']}\n")
        f.write(f"  Train Set:           {report['splits']['train_patients']} subjects | {report['splits']['train_images']} scans\n")
        f.write(f"  Validation Set:      {report['splits']['val_patients']} subjects | {report['splits']['val_images']} scans\n")
        f.write(f"  Test Set:            {report['splits']['test_patients']} subjects | {report['splits']['test_images']} scans\n")
        f.write("============================================================\n")
        
    print(f"Dataset verification complete. Health: {report['status']}")
    print(f"Saved reports: {json_path} and {txt_path}")
    return report

if __name__ == "__main__":
    verify_dataset()
