#!/usr/bin/env python3
import subprocess
import sys

def main():
    try:
        # Run kubectl to get pods in frontend namespace
        result = subprocess.run(
            ['kubectl', 'get', 'pods', '-n', 'frontend'],
            capture_output=True,
            text=True,
            check=True
        )

        # Parse the output to count running vs total pods
        lines = result.stdout.strip().split('\n')
        if len(lines) <= 1:  # Only header or no pods
            print("✗ Frontend deployment failed: 0/0 pods running")
            return

        # Skip header line
        pod_lines = lines[1:]
        total_pods = len(pod_lines)
        running_pods = sum(1 for line in pod_lines if 'Running' in line)

        if running_pods == total_pods and total_pods > 0:
            print("✓ Next.js frontend deployed")
        else:
            print(f"✗ Frontend deployment failed: {running_pods}/{total_pods} pods running")

    except subprocess.CalledProcessError as e:
        print(f"✗ Frontend deployment failed: kubectl command failed with exit code {e.returncode}")
    except Exception as e:
        print(f"✗ Frontend deployment failed: {str(e)}")

if __name__ == "__main__":
    main()
