import sys
import os

def check_gpu():
    print("=" * 50)
    print("GPU / CUDA Diagnostic Utility")
    print("=" * 50)
    print(f"Python Version: {sys.version}")
    
    try:
        import torch
        print(f"PyTorch Version: {torch.__version__}")
        
        cuda_available = torch.cuda.is_available()
        print(f"CUDA Available: {cuda_available}")
        
        if cuda_available:
            device_count = torch.cuda.device_count()
            print(f"Number of CUDA Devices: {device_count}")
            for i in range(device_count):
                device_name = torch.cuda.get_device_name(i)
                device_cap = torch.cuda.get_device_capability(i)
                total_mem = torch.cuda.get_device_properties(i).total_memory / (1024 ** 3)
                print(f"  Device {i}: {device_name}")
                print(f"    Compute Capability: {device_cap}")
                print(f"    Total Video Memory: {total_mem:.2f} GB")
            print("Status: SUCCESS - GPU acceleration is enabled and ready.")
        else:
            print("WARNING: CUDA is NOT available. PyTorch will run on CPU.")
            print("Status: WARNING - CPU fallback mode will be active.")
            
    except ImportError:
        print("ERROR: PyTorch is not installed in the active environment.")
        print("Status: FAILURE")
        sys.exit(1)
        
    print("=" * 50)

if __name__ == "__main__":
    check_gpu()
