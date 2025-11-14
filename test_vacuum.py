#!/usr/bin/env python3
"""
Simple vacuum test script - tests only vacuum ON/OFF functionality
"""
 
import os
import sys
import time
from microcontroller import KlipperAPI
 
def main():
    # Default settings (override with environment variables if desired)
    serial_port = os.environ.get("PZ_SERIAL_PORT", "COM3")
    serial_connect = os.environ.get("PZ_SERIAL_CONNECT", "1") not in ("0", "false", "False")
   
    print("Vacuum Test Script")
    print("=" * 50)
    print(f"Serial port: {serial_port}")
    print(f"Connect serial: {serial_connect}")
    print()
   
    # Create KlipperAPI instance (no Klipper needed for vacuum test)
    printer = KlipperAPI(
        base_url="http://localhost:7125",  # Dummy URL, won't be used
        api_key=None,
        serial_port=serial_port,
        connect_serial=serial_connect,
    )
   
    if not printer.ser:
        print("❌ Failed to connect to Arduino serial port")
        print("Check your COM port and try again")
        return
   
    print("✅ Connected to Arduino")
    print()
   
    try:
        # Test sequence
        print("1. Turning vacuum ON...")
        printer.vacuum_on()
       
        print("2. Waiting 3 seconds...")
        time.sleep(3)
       
        print("3. Turning vacuum OFF...")
        printer.vacuum_off()
        time.sleep(2)
       
        print("4. Waiting 2 seconds...")
        time.sleep(2)
       
        print("5. Turning vacuum ON again...")
        printer.vacuum_on()
        time.sleep(2)
       
        print("6. Turning vacuum OFF...")
        printer.vacuum_off()
       
        print()
        print("✅ Vacuum test completed successfully!")
       
    except KeyboardInterrupt:
        print("\n⚠️ Test interrupted by user")
        print("Turning vacuum OFF before exit...")
        printer.vacuum_off()
       
    except Exception as e:
        print(f"❌ Error during test: {e}")
        print("Turning vacuum OFF before exit...")
        try:
            printer.vacuum_off()
        except:
            pass
   
    finally:
        if printer.ser:
            printer.disconnect()
            print("Disconnected from Arduino")
 
if __name__ == "__main__":
    main()
 
 