import os
import sys
import subprocess

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust path to find workspace directory
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
frontend_dir = os.path.join(root_dir, "app", "frontend")

def verify_nextjs_build():
    print("=== Next.js Frontend Bundle Verification ===")
    print(f"Target Directory: {frontend_dir}")
    
    # Check package.json presence
    if not os.path.exists(os.path.join(frontend_dir, "package.json")):
        print("Error: package.json not found in frontend folder. Scaffolding failed.")
        sys.exit(1)
        
    # Execute Next.js build command
    build_cmd = "npm run build"
    print(f"Executing: {build_cmd}...")
    
    # Run process
    # Using shell=True for windows shell package command executing compatibility
    proc = subprocess.Popen(
        build_cmd, 
        cwd=frontend_dir, 
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8"
    )
    
    # Stream build output in real time
    for line in proc.stdout:
        print(line, end="")
        
    proc.wait()
    
    print("\n--- Build complete status ---")
    print(f"Exit code: {proc.returncode}")
    
    if proc.returncode == 0:
        print("\n=== SUCCESS: Next.js frontend production build compiles successfully! ===")
        sys.exit(0)
    else:
        print("\n=== FAILURE: Next.js build compilation failed with errors! ===")
        sys.exit(1)

if __name__ == "__main__":
    verify_nextjs_build()
