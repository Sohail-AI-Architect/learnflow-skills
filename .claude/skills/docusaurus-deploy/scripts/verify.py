#!/usr/bin/env python3
import subprocess
import sys

def main():
    try:
        # Run kubectl to get pods in docs namespace
        result = subprocess.run(
            ['kubectl', 'get', 'pods', '-n', 'docs'],
            capture_output=True,
            text=True,
            check=True
        )

        # Parse the output to count running vs total pods
        lines = result.stdout.strip().split('\n')
        if len(lines) <= 1:  # Only header or no pods
            print("✗ Docs deployment failed: 0/0 pods running")
            return

        # Skip header line
        pod_lines = lines[1:]
        total_pods = len(pod_lines)
        running_pods = sum(1 for line in pod_lines if 'Running' in line)

        if running_pods == total_pods and total_pods > 0:
            print("✓ Docusaurus docs deployed")
        else:
            print(f"✗ Docs deployment failed: {running_pods}/{total_pods} pods running")

    except subprocess.CalledProcessError as e:
        print(f"✗ Docs deployment failed: kubectl command failed with exit code {e.returncode}")
    except Exception as e:
        print(f"✗ Docs deployment failed: {str(e)}")

if __name__ == "__main__":
    main()
