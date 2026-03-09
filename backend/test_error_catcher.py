import subprocess
import time
import urllib.request
import urllib.error
import sys

# Start the app on a different port and redirect output to a file
with open("test_server.log", "w", encoding="utf-8") as log_file:
    print("Starting server (unbuffered)...")
    proc = subprocess.Popen(
        [sys.executable, "-u", "-m", "uvicorn", "app:app", "--port", "8008"],
        stdout=log_file,
        stderr=subprocess.STDOUT
    )
    
    # Wait for Uvicorn to start completely
    for _ in range(15):
        time.sleep(1)
        # Check if process crashed early
        if proc.poll() is not None:
            print("Server process crashed early!")
            break

    print("Sending request...")
    req = urllib.request.Request(
        "http://localhost:8008/api/test/submit",
        data=b'{"url":"https://example.com","mode":"fast_visual"}',
        headers={"Content-Type": "application/json"}
    )
    
    try:
        urllib.request.urlopen(req)
        print("Success")
    except urllib.error.HTTPError as e:
        print(f"HTTPError: {e.code} {e.reason}")
        print(e.read().decode("utf-8", errors="replace"))
    except Exception as e:
        print(f"Error: {e}")
        
    print("Terminating server...")
    proc.terminate()
    proc.wait(timeout=5)
