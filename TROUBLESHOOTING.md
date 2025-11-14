# Troubleshooting Guide

## Common Errors

### ComputerVision.py Fails (Exit Code 1)

**Error:** `CalledProcessError: Command returned non-zero exit status 1`

**Common Causes:**

1. **Webcam not found or not accessible**
   - Error: "Keine Webcam gefunden!"
   - Solution: Connect a webcam or check camera permissions

2. **Can't read from webcam**
   - Error: "Kein Bild von der Webcam erhalten!"
   - Solution: Check if webcam is being used by another application

3. **Missing dependencies**
   - Install: `pip install opencv-python numpy`

4. **File permission issues**
   - Solution: Run as administrator or check folder permissions

**To see the actual error:**
The updated `main.py` will now show full error details including stdout and stderr.

---

### Network Connection Issues

**Error:** `WinError 10051` or connection refused

**Solutions:**
1. Check printer IP is correct
2. Verify Moonraker is configured with `host: 0.0.0.0`
3. Test connection: `python test_printer_connection.py`
4. Ensure computer and printer are on same network

---

### Missing Dependencies

**Install all required packages:**
```bash
pip install opencv-python numpy requests
```

---

### File Not Found Errors

**If `rectangles_info_mm.csv` not found:**
- Check `sam_objects_similarity/` folder exists
- Run ComputerVision.py manually: `python ComputerVision.py`
- Check output directory permissions

