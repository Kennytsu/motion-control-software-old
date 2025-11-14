"""
Test script to check printer connectivity and API access.
"""
import socket
import requests
import sys
import argparse

def test_socket_connection(ip: str, port: int = 7125, timeout: int = 3) -> bool:
    """Test if we can establish a TCP connection to the printer."""
    print(f"Testing TCP connection to {ip}:{port}...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        if result == 0:
            print(f"[OK] TCP connection successful to {ip}:{port}")
            return True
        else:
            print(f"[FAIL] TCP connection failed (error code: {result})")
            return False
    except Exception as e:
        print(f"[ERROR] TCP connection error: {e}")
        return False

def test_http_connection(base_url: str, timeout: int = 5) -> bool:
    """Test if we can access the Moonraker API."""
    print(f"\nTesting HTTP connection to {base_url}...")
    try:
        # Test basic connectivity
        response = requests.get(f"{base_url}/api/version", timeout=timeout)
        if response.status_code == 200:
            data = response.json()
            print(f"[OK] HTTP connection successful!")
            print(f"   Moonraker version: {data.get('result', {}).get('moonraker_version', 'unknown')}")
            return True
        else:
            print(f"[FAIL] HTTP connection failed (status code: {response.status_code})")
            return False
    except requests.exceptions.ConnectionError as e:
        print(f"[ERROR] Connection error: {e}")
        return False
    except requests.exceptions.Timeout:
        print(f"[ERROR] Connection timeout (server not responding)")
        return False
    except Exception as e:
        print(f"[ERROR] HTTP error: {e}")
        return False

def test_printer_status(base_url: str, timeout: int = 5) -> bool:
    """Test if we can query printer status."""
    print(f"\nTesting printer status query...")
    try:
        response = requests.get(f"{base_url}/api/printer/objects/query?toolhead&extruder", timeout=timeout)
        if response.status_code == 200:
            data = response.json()
            print(f"[OK] Printer status query successful!")
            if 'result' in data:
                print(f"   Printer is responding")
            return True
        else:
            print(f"[FAIL] Printer status query failed (status code: {response.status_code})")
            return False
    except Exception as e:
        print(f"[ERROR] Printer status error: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Test printer connectivity")
    parser.add_argument("--ip", default="10.157.29.232", help="Printer IP address")
    parser.add_argument("--port", type=int, default=7125, help="Printer port (default: 7125)")
    args = parser.parse_args()
    
    ip = args.ip
    port = args.port
    base_url = f"http://{ip}:{port}"
    
    print("=" * 60)
    print("Printer Connection Test")
    print("=" * 60)
    print(f"Target: {base_url}\n")
    
    # Test 1: TCP socket connection
    socket_ok = test_socket_connection(ip, port)
    
    if not socket_ok:
        print("\n[WARNING] Cannot establish TCP connection.")
        print("   Possible causes:")
        print("   - Printer is not powered on")
        print("   - Wrong IP address")
        print("   - Firewall blocking connection")
        print("   - Printer not on the same network/subnet")
        print("   - Network routing issue (General failure)")
        print("\n[TIP] Troubleshooting:")
        print("   1. Check your network configuration:")
        print("      - Run: ipconfig")
        print("      - Verify your IP is on the same subnet as printer")
        print("      - Example: If printer is 10.157.29.232, your IP should be 10.157.29.xxx")
        print("   2. Ping the printer: ping " + ip)
        print("      - If you get 'General failure', it's a network routing issue")
        print("      - If you get timeout, printer might be off or firewall blocking")
        print("   3. Check if printer web interface works: http://" + ip + ":" + str(port))
        print("   4. Verify IP address is correct")
        print("   5. Check if printer is on WiFi (different network) vs Ethernet")
        print("   6. Try connecting to printer via USB if available")
        
        # Check if we can get network info
        try:
            import socket
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            print(f"\n[INFO] Your computer's IP: {local_ip}")
            print(f"       Printer IP: {ip}")
            
            # Check if same subnet (basic check)
            local_parts = local_ip.split('.')
            printer_parts = ip.split('.')
            if len(local_parts) == 4 and len(printer_parts) == 4:
                if local_parts[0] == printer_parts[0] and local_parts[1] == printer_parts[1]:
                    print("       [OK] Same network class (first 2 octets match)")
                else:
                    print("       [WARNING] Different network class - may need router/gateway")
        except:
            pass
        
        sys.exit(1)
    
    # Test 2: HTTP/API connection
    http_ok = test_http_connection(base_url)
    
    if not http_ok:
        print("\n[WARNING] Cannot access Moonraker API.")
        print("   TCP connection works but API is not responding.")
        sys.exit(1)
    
    # Test 3: Printer status
    status_ok = test_printer_status(base_url)
    
    print("\n" + "=" * 60)
    if socket_ok and http_ok and status_ok:
        print("[SUCCESS] All connection tests passed!")
        print("   Printer is ready to use.")
    else:
        print("[WARNING] Some tests failed. Check the output above.")
    print("=" * 60)

if __name__ == "__main__":
    main()

