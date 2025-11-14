PS C:\Users\leonf\Documents\hefexlabs\motion_control_software> python main.py --run-placement --clear
>> 
[START] Starting complete pick-and-place workflow...
[CV] Running ComputerVision.py...
[OK] ComputerVision.py completed successfully
CV Output: Originalbild von Webcam gespeichert unter: C:\Users\leonf\Documents\hefexlabs\motion_control_software\webcam_frame.png
Gefiltertes Bild gespeichert unter: C:\Users\leonf\Documents\hefexlabs\motion_control_software\sam_objects_similarity\webcam_filtered.png
Pixelkoordinaten gespeichert: C:\Users\leonf\Documents\hefexlabs\motion_control_software\sam_objects_similarity\rectangles_pixel.csv
HYBRID CALIBRATION (Auto-detect + Known mm coordinates):
  Bottom-left square top-right corner: [ 42 663] px = (82, -73) mm
  Top-right square bottom-left corner: [699 719] px = (-102, 102) mm
  Pixel distance: 659.4 px
  MM distance: 253.9 mm
  Scale: 0.2801 mm/px (X), 3.1250 mm/px (Y), 0.3851 mm/px (avg)
Annotiertes Bild mit mm-Maßen gespeichert unter: C:\Users\leonf\Documents\hefexlabs\motion_control_software\sam_objects_similarity\annotated_image_with_mm.png
Rechteck-Mittelpunkte, Seitenlängen und Rotationen in mm gespeichert unter: C:\Users\leonf\Documents\hefexlabs\motion_control_software\sam_objects_similarity\rectangles_info_mm.csv
Applied -2mm X offset for 3D printed nozzle compensation
Saved PCB_origin (Top-Left) to components.json: x=31.734 mm, y=-95.363 mm

[OK] Found CV output: C:\Users\leonf\Documents\hefexlabs\motion_control_software\sam_objects_similarity\rectangles_info_mm.csv
[JSON] Loaded existing JSON from: C:\Users\leonf\Documents\hefexlabs\motion_control_software\components.json
   Initial PCB_data length: 9
   Initial tray_data length: 3
[CLEAR] Clearing existing data...
[LOAD] Loading PCB data from CSV...
   Loaded 9 PCB components
[IMPORT] Importing CV detections into tray_data...
   Found 5 detections
   Adding component CV-1 at (120.16, -119.62) size 11.94x12.32
Komponente hinzugefügt
   SKIPPING CV-2: too large (67.01mm)
   Adding component CV-3 at (5.78, -12.76) size 5.78x6.55
Komponente hinzugefügt
   Adding component CV-4 at (-116.11, 110.86) size 11.94x12.32
Komponente hinzugefügt
   SKIPPING CV-5: too large (276.89mm)
   Tray data length: 3
[MATCH] Running component matching...
   PCB components available: 9
   Tray components detected: 3
   Using 50.0% tolerance
   Sample PCB component dimensions:
Starting dimension matching with 50.0% tolerance...

Processing tray component 1: {'width': 11.938239838073391, 'length': 12.323344348978985}
  [FAIL] NO MATCH found (best score: 0.000)

Processing tray component 2: {'width': 5.776567663583899, 'length': 6.546776685395086}
  Checking 744764039: dimension_score=0.613
  Checking LFXTAL085870: dimension_score=0.780
  [OK] MATCHED to LFXTAL085870 with confidence 0.780

Processing tray component 3: {'width': 11.938239838073391, 'length': 12.323344348978985}
  [FAIL] NO MATCH found (best score: 0.000)

Dimension matching completed: 1 matches found

============================================================
MATCHING RESULTS SUMMARY
============================================================

MATCHED COMPONENTS:
  1. CV-3 -> LFXTAL085870
     Confidence: 0.780, Dimensions: 5.78x6.55

UNMATCHED COMPONENTS:
  1. CV-1 - 11.9x12.3
     Reason: No dimension match found (best score: 0.000, dimensions: 11.94x12.32)
  2. CV-4 - 11.9x12.3
     Reason: No dimension match found (best score: 0.000, dimensions: 11.94x12.32)

SUMMARY: 1 matched, 2 unmatched out of 3 total
============================================================
[SAVE] Saving components.json...
[OK] Matching completed and saved!

==================================================
[PLACEMENT] Starting placement sequence...
[SEARCH] Searching for printer...
   Trying 10.157.29.232...
[OK] Found printer at 10.157.29.232
Using settings:
- components.json: components.json
- base_url: http://10.157.29.232:7125
- z_safe=55.0, z_pick=42.0, fxy=3000.0, fz=1500.0
- dwell_ms=200
- serial_port=COM9, connect_serial=True
Warnung: Konnte Arduino nicht verbinden (could not open port 'COM9': FileNotFoundError(2, 'Das System kann die angegebene Datei nicht finden.', None, 2))
[OK] Loaded PCB_origin from components.json
[PLACEMENT] PLACEMENT FUNCTION CALLED - NEW VERSION!
Fehler bei API-Verbindung: HTTPConnectionPool(host='10.157.29.232', port=7125): Read timed out. (read timeout=5)
G-Code gesendet: G1 Z55.000 F1500.0
DEBUG: Attempting to turn vacuum ON
VACUUM ON failed: Serielle Verbindung nicht geöffnet. Bitte zuerst connect() aufrufen.
Pick LFXTAL085870 (Y1) from (5.780,-12.758) -> place at (47.234,-51.863) [origin (31.734,-95.363)]
G-Code gesendet: G1 Z55.000 F1500.0
DEBUG: Sending pickup G1: G1 X5.780 Y-12.758 F3000.0
G-Code gesendet: G1 X5.780 Y-12.758 F3000.0
G-Code gesendet: G1 Z42.000 F1500.0
G-Code gesendet: G1 Z55.000 F1500.0
DEBUG: Sending placement G1: G1 X47.234 Y-51.863 F3000.0
G-Code gesendet: G1 X47.234 Y-51.863 F3000.0
DEBUG: Waiting for XY movement to complete...
G-Code gesendet: M400
DEBUG: Going down to Z=42.0 for placement
G-Code gesendet: G1 Z42.000 F1500.0
DEBUG: Waiting for Z movement to complete...
G-Code gesendet: M400
DEBUG: At placement height Z=42.0, turning vacuum OFF
DEBUG: Attempting to turn vacuum OFF
VACUUM OFF failed: Serielle Verbindung nicht geöffnet. Bitte zuerst connect() aufrufen.
DEBUG: Dwell 200ms for component to settle
G-Code gesendet: G4 P200
DEBUG: Going up to safe height Z=55.0
G-Code gesendet: G1 Z55.000 F1500.0
G-Code gesendet: M400
DEBUG: Z up movement complete, turning vacuum ON for next component
DEBUG: Attempting to turn vacuum ON
VACUUM ON failed: Serielle Verbindung nicht geöffnet. Bitte zuerst connect() aufrufen.
DEBUG: Attempting to turn vacuum OFF
VACUUM OFF failed: Serielle Verbindung nicht geöffnet. Bitte zuerst connect() aufrufen.
Placement sequence completed - vacuum OFF
G-Code gesendet: G90
Fehler bei API-Verbindung: HTTPConnectionPool(host='10.157.29.232', port=7125): Read timed out. (read timeout=5)
Y-Achse gehomed.
Fehler bei API-Verbindung: HTTPConnectionPool(host='10.157.29.232', port=7125): Read timed out. (read timeout=5)
X-Achse gehomed.
G-Code gesendet: G28 Z
Z-Achse gehomed.
Homing abgeschlossen.
[OK] Placement sequence completed successfully!

[SUCCESS] Workflow completed!