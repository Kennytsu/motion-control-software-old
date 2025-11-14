# Motion Control Software - Pick and Place System

Complete workflow for automated component pick-and-place using computer vision and Klipper/Moonraker.

## Features

- **Computer Vision Detection**: Automatic component detection from webcam
- **Component Matching**: Matches detected components with PCB layout
- **Automated Placement**: Sends G-code commands to Klipper/Moonraker printer

## Quick Start

### Prerequisites

- Python 3.7+
- Webcam connected
- Klipper/Moonraker printer accessible via network
- Moonraker configured to accept external connections (`host: 0.0.0.0` in moonraker.conf)

### Installation

```bash
# Install dependencies
pip install opencv-python numpy requests

# Ensure printer IP is correct in code (default: 10.157.29.232)
```

### Usage

**Complete workflow (CV → Matching → Placement):**
```bash
python main.py --run-placement --clear
```

**Just CV and matching (no placement):**
```bash
python main.py --clear
```

**Placement only (if components.json already exists):**
```bash
python run_placement.py
```

### Command Line Options

```bash
python main.py --help

# Key options:
--run-placement          # Run placement sequence after matching
--clear                  # Clear existing data before processing
--printer-ip IP          # Specify printer IP address
--dim-tolerance-percent  # Matching tolerance (default: 50%)
```

## Configuration

### Printer Settings

Edit `main.py`, `microcontroller.py`, or `run_placement.py` to set:
- Printer IP address (default: `10.157.29.232`)
- Port (default: `7125`)

Or use environment variables:
```bash
set MOONRAKER_URL=http://10.157.29.232:7125
set PZ_SERIAL_PORT=COM9
```

### Moonraker Configuration

Ensure Moonraker accepts external connections. In `moonraker.conf`:
```ini
[server]
host: 0.0.0.0
port: 7125
```

## Workflow

1. **Computer Vision**: Detects components from webcam image
2. **Calibration**: Uses 10mm x 10mm calibration markers
3. **Matching**: Matches detected components with PCB layout by dimensions
4. **Placement**: Sends G-code commands to printer for pick-and-place

## Files

- `main.py` - Main workflow orchestrator
- `ComputerVision.py` - Component detection from webcam
- `matching.py` - Component matching logic
- `microcontroller.py` - Klipper API interface
- `run_placement.py` - Standalone placement script
- `test_printer_connection.py` - Test printer connectivity

## Troubleshooting

### Printer Connection Issues

Test connection:
```bash
python test_printer_connection.py
```

Common issues:
- Moonraker not accessible: Check `moonraker.conf` has `host: 0.0.0.0`
- Network connectivity: Ensure computer and printer are on same network
- Firewall: Check Windows firewall isn't blocking Python

### Component Matching Issues

Debug matching:
```bash
python debug_matching.py  # If file exists
```

Adjust tolerance:
```bash
python main.py --dim-tolerance-percent 75 --run-placement
```

## License

[Your License Here]
