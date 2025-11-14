import cv2
import os
import shutil
import numpy as np
import csv
import sys
 
# Integration: write detections directly into components.json using matching.DataHandler
from matching import DataHandler
 
# -------------------------------
# KONFIGURATION
# -------------------------------
# Use script directory as base, or current working directory
script_dir = os.path.dirname(os.path.abspath(__file__))
save_folder = script_dir
output_folder = os.path.join(save_folder, "sam_objects_similarity")
cropped_folder = os.path.join(output_folder, "cropped_objects")
 
# Arbeitsordner löschen
if os.path.exists(output_folder):
    for filename in os.listdir(output_folder):
        file_path = os.path.join(output_folder, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path, ignore_errors=True)
        except Exception as e:
            print(f"Skipping {file_path}: {e}")
else:
    os.makedirs(output_folder)
 
os.makedirs(output_folder, exist_ok=True)
os.makedirs(cropped_folder, exist_ok=True)
 
# Filter-Parameter
use_blue_filter = 1
 
# -------------------------------
# 1) Webcam-Bild aufnehmen
# -------------------------------
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("Keine Webcam gefunden!")
 
ret, frame = cap.read()
cap.release()
if not ret:
    raise RuntimeError("Kein Bild von der Webcam erhalten!")
 
# -------------------------------
# 1b) Bild quadratisch zuschneiden
# -------------------------------
h, w, _ = frame.shape
if h > w:
    delta = (h - w) // 2
    frame = frame[delta:delta + w, :]
elif w > h:
    delta = (w - h) // 2
    frame = frame[:, delta:delta + h]
 
filename = "webcam_frame.png"
image_path = os.path.join(save_folder, filename)
cv2.imwrite(image_path, frame)
print(f"Originalbild von Webcam gespeichert unter: {image_path}")
 
# -------------------------------
# 2) Blau-Filter anwenden (Schwarz/Grau/Weiß schützen)
# -------------------------------
filtered_image = frame.copy()
if use_blue_filter:
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    lower_blue = np.array([90, 100, 150])
    upper_blue = np.array([130, 255, 255])
    mask_blue = cv2.inRange(hsv, lower_blue, upper_blue)
 
    # Schutzmasken
    mask_black = cv2.inRange(hsv, np.array([0,0,0]), np.array([179,255,50]))
    mask_white = cv2.inRange(hsv, np.array([0,0,200]), np.array([179,30,255]))
    mask_gray  = cv2.inRange(hsv, np.array([0,0,50]), np.array([179,50,200]))
    protected_mask = cv2.bitwise_or(mask_black, mask_white)
    protected_mask = cv2.bitwise_or(protected_mask, mask_gray)
 
    mask_final = cv2.bitwise_and(mask_blue, cv2.bitwise_not(protected_mask))
    filtered_image[mask_final>0] = [0,0,0]
 
blue_filtered_path = os.path.join(output_folder, "webcam_filtered.png")
cv2.imwrite(blue_filtered_path, filtered_image)
print(f"Gefiltertes Bild gespeichert unter: {blue_filtered_path}")
 
 
# -------------------------------
# 3) Maske erstellen und Konturen finden
# -------------------------------
gray = cv2.cvtColor(filtered_image, cv2.COLOR_BGR2GRAY)
_, mask_total = cv2.threshold(gray, 1, 255, cv2.THRESH_BINARY)
contours, _ = cv2.findContours(mask_total, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
 
masks_folder = os.path.join(output_folder, "masks")
os.makedirs(masks_folder, exist_ok=True)
 
final_masks_info = []
sam_mask_image = np.zeros_like(mask_total)
 
for idx, cnt in enumerate(contours, start=1):
    mask = np.zeros_like(mask_total)
    cv2.drawContours(mask, [cnt], -1, 255, -1)
    mask_area = np.sum(mask>0)
    if mask_area < 25:   # kleiner als 5x5 Pixel löschen
        continue
    white_ratio = mask_area / mask.size
    if white_ratio > 0.5: # mehr Weiß als Schwarz löschen
        continue
    sam_mask_image = cv2.bitwise_or(sam_mask_image, mask)
    mask_path = os.path.join(masks_folder, f"mask_{idx}.png")
    cv2.imwrite(mask_path, mask)
    final_masks_info.append({"mask": mask, "idx": idx})
 
sam_mask_path = os.path.join(output_folder, "filtered_raw_masks.png")
cv2.imwrite(sam_mask_path, sam_mask_image)
 
# -------------------------------
# 4) Rechtecke ausschneiden, Pixel-CSV speichern
# -------------------------------
cropped_images = []
pixel_csv = os.path.join(output_folder, "rectangles_pixel.csv")
with open(pixel_csv, "w", newline="") as f_csv:
    writer = csv.writer(f_csv)
    writer.writerow(["idx","x1","y1","x2","y2","x3","y3","x4","y4"])
    for idx, m in enumerate(final_masks_info, start=1):
        mask = m["mask"]
        y_idxs, x_idxs = np.where(mask > 0)
        if len(y_idxs) == 0:
            continue
        y1, y2 = y_idxs.min(), y_idxs.max()
        x1, x2 = x_idxs.min(), x_idxs.max()
        cropped = frame[y1:y2+1, x1:x2+1]
        crop_path = os.path.join(cropped_folder, f"object_{idx}.png")
        cv2.imwrite(crop_path, cropped)
 
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        rect = cv2.minAreaRect(contours[0])
        box = cv2.boxPoints(rect)
        box = np.intp(box)
        writer.writerow([idx, box[0][0], box[0][1], box[1][0], box[1][1],
                         box[2][0], box[2][1], box[3][0], box[3][1]])
 
        cropped_images.append({"img": cropped, "mask": mask, "bbox": (y1, y2, x1, x2),
                               "area": np.sum(mask>0), "box": box, "idx": idx})
 
print(f"Pixelkoordinaten gespeichert: {pixel_csv}")
 
 
# -------------------------------
# 6) HYBRID CALIBRATION - Auto-detect squares + Known mm coordinates
# -------------------------------
# Your known calibration square positions in mm:
# Bottom-left square: top-right corner at (82, -73) mm  
# Top-right square: bottom-left corner at (-102, 102) mm
 
# Guard: If we have fewer than 2 objects, skip calibration and write empty results
if len(cropped_images) < 2:
    print("Weniger als 2 Objekte gefunden – schreibe leere Ergebnis-CSV und beende.")
    rect_info_csv = os.path.join(output_folder, "rectangles_info_mm.csv")
    with open(rect_info_csv, "w", newline="", encoding="utf-8") as f_csv:
        writer = csv.writer(f_csv)
        writer.writerow(["idx", "center_x_mm", "center_y_mm", "width_mm", "height_mm", "angle_deg"])
    # Also ensure a placeholder annotated image exists
    annotated_path = os.path.join(output_folder, "annotated_image_with_mm.png")
    cv2.imwrite(annotated_path, frame)
    # Append nothing to components.json here; main can proceed gracefully
    sys.exit(0)
 
# Step 1: Auto-detect calibration squares using two 10mm x 10mm square markers
# Pick bottom-left (min x, max y) and top-right (max x, min y) by center position
centers = []
for obj in cropped_images:
    boxf = obj["box"].astype(np.float32)
    c = (float(np.mean(boxf[:,0])), float(np.mean(boxf[:,1])))
    centers.append((c, obj))
 
ref_bottom_left = min(centers, key=lambda b: (b[0][0], -b[0][1]))[1]
ref_top_right = max(centers, key=lambda b: (b[0][0], -b[0][1]))[1]
 
# Step 2: Get the specific corner points you provided
# Bottom-left square: top-right corner
bl_top_right_px = ref_bottom_left["box"][1]  # top-right corner in pixels
# Top-right square: bottom-left corner  
tr_bottom_left_px = ref_top_right["box"][3]  # bottom-left corner in pixels
 
# Step 3: Calculate distance between calibration points in pixels
pixel_distance_x = abs(tr_bottom_left_px[0] - bl_top_right_px[0])
pixel_distance_y = abs(tr_bottom_left_px[1] - bl_top_right_px[1])
pixel_distance = np.sqrt(pixel_distance_x**2 + pixel_distance_y**2)
 
# Step 4: Calculate distance between calibration points in mm using your coordinates
# Bottom-left square top-right corner: (82, -73) mm
# Top-right square bottom-left corner: (-102, 102) mm
mm_distance_x = abs(-102 - 82)  # 184 mm
mm_distance_y = abs(102 - (-73))  # 175 mm
mm_distance = np.sqrt(mm_distance_x**2 + mm_distance_y**2)  # ~253.6 mm
 
# Step 5: Calculate scale factors
mm_per_px_x = mm_distance_x / pixel_distance_x if pixel_distance_x > 0 else 0.0
mm_per_px_y = mm_distance_y / pixel_distance_y if pixel_distance_y > 0 else 0.0
mm_per_px_avg = mm_distance / pixel_distance if pixel_distance > 0 else 0.0
 
print(f'HYBRID CALIBRATION (Auto-detect + Known mm coordinates):')
print(f'  Bottom-left square top-right corner: {bl_top_right_px} px = (82, -73) mm')
print(f'  Top-right square bottom-left corner: {tr_bottom_left_px} px = (-102, 102) mm')
print(f'  Pixel distance: {pixel_distance:.1f} px')
print(f'  MM distance: {mm_distance:.1f} mm')
print(f'  Scale: {mm_per_px_x:.4f} mm/px (X), {mm_per_px_y:.4f} mm/px (Y), {mm_per_px_avg:.4f} mm/px (avg)')
 
# Use average scale for both X and Y for consistency
mm_per_px_x = mm_per_px_avg
mm_per_px_y = mm_per_px_avg
 
# Draw calibration squares on annotated image for verification
annotated_image = frame.copy()
cv2.drawContours(annotated_image, [ref_bottom_left["box"].astype(np.int32)], 0, (0, 255, 0), 3)  # Green rectangle
cv2.drawContours(annotated_image, [ref_top_right["box"].astype(np.int32)], 0, (0, 255, 0), 3)  # Green rectangle
 
# Add calibration labels
cv2.putText(annotated_image, 'BL Calib',
            (int(ref_bottom_left["box"][0][0]), int(ref_bottom_left["box"][0][1]) - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
cv2.putText(annotated_image, 'TR Calib',
            (int(ref_top_right["box"][0][0]), int(ref_top_right["box"][0][1]) - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
 
# Mark the specific corner points you provided
cv2.circle(annotated_image, (int(bl_top_right_px[0]), int(bl_top_right_px[1])), 5, (0, 0, 255), -1)  # Red dot
cv2.circle(annotated_image, (int(tr_bottom_left_px[0]), int(tr_bottom_left_px[1])), 5, (0, 0, 255), -1)  # Red dot
cv2.putText(annotated_image, 'BL TR',
            (int(bl_top_right_px[0]) + 10, int(bl_top_right_px[1])),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
cv2.putText(annotated_image, 'TR BL',
            (int(tr_bottom_left_px[0]) + 10, int(tr_bottom_left_px[1])),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
 
# -------------------------------
# 7) Rechtecke im Originalbild annotieren (Text versetzt)
# -------------------------------
# Use the annotated_image that already has calibration squares drawn
for obj in cropped_images:
    box = obj["box"].astype(np.int32)
    cv2.drawContours(annotated_image, [box], 0, (0,255,0), 2)
 
    w_px = np.linalg.norm(box[0]-box[1])
    h_px = np.linalg.norm(box[1]-box[2])
    width_mm = w_px * mm_per_px_x
    height_mm = h_px * mm_per_px_y
 
    mid_top = ((box[0][0]+box[1][0])//2, (box[0][1]+box[1][1])//2)
    mid_right = ((box[1][0]+box[2][0])//2, (box[1][1]+box[2][1])//2)
 
    offset_up = -10
    offset_right = 10
 
    cv2.putText(annotated_image, f"{width_mm:.1f} mm", (mid_top[0], mid_top[1]+offset_up),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255),1)
    cv2.putText(annotated_image, f"{height_mm:.1f} mm", (mid_right[0]+offset_right, mid_right[1]),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255),1)
 
annotated_path = os.path.join(output_folder, "annotated_image_with_mm.png")
cv2.imwrite(annotated_path, annotated_image)
print(f"Annotiertes Bild mit mm-Maßen gespeichert unter: {annotated_path}")
 
# -------------------------------
# 8) CSV mit Mittelpunkt in mm, Seitenlängen und Rotation speichern
# -------------------------------
rect_info_csv = os.path.join(output_folder, "rectangles_info_mm.csv")
img_center_x = frame.shape[1] / 2
img_center_y = frame.shape[0] / 2
 
with open(rect_info_csv, "w", newline="") as f_csv:
    writer = csv.writer(f_csv)
    writer.writerow(["idx", "center_x_mm", "center_y_mm", "width_mm", "height_mm", "angle_deg"])
   
    for obj in cropped_images:
        box = obj["box"].astype(np.float32)
       
        # Mittelpunkt in Pixel berechnen
        center = np.mean(box, axis=0)
        center_x_rel_px = center[0] - img_center_x
        center_y_rel_px = center[1] - img_center_y
       
        # Umrechnen in mm + global offset
        center_x_mm_raw = center_x_rel_px * mm_per_px_x
        center_y_mm_raw = center_y_rel_px * mm_per_px_y
       
        # Apply camera flip mapping: real (x,y) = (y_mm, x_mm) then subtract offset
        # This matches the same transformation used for PCB origin
        center_x_mm = center_y_mm_raw - 2.5 # -2mm offset for 3D printed nozzle
        center_y_mm = center_x_mm_raw + 9
       
        # Seitenlängen
        side1 = np.linalg.norm(box[0]-box[1])
        side2 = np.linalg.norm(box[1]-box[2])
        w_px = max(side1, side2)
        h_px = min(side1, side2)
        width_mm = w_px * mm_per_px_x
        height_mm = h_px * mm_per_px_y
       
        # Rotation um Z
        if side1 >= side2:
            dx = box[1][0]-box[0][0]
            dy = box[1][1]-box[0][1]
        else:
            dx = box[2][0]-box[1][0]
            dy = box[2][1]-box[1][1]
        angle_rad = np.arctan2(dx, dy)
        angle_deg = np.degrees(angle_rad)
       
        writer.writerow([obj["idx"], center_x_mm, center_y_mm, width_mm, height_mm, angle_deg])
 
print(f"Rechteck-Mittelpunkte, Seitenlängen und Rotationen in mm gespeichert unter: {rect_info_csv}")
print(f"Applied -2mm X offset for 3D printed nozzle compensation")
 
# -------------------------------
# 9) Determine PCB origin (bottom-left of largest object) and save to components.json
# -------------------------------
 
try:
    if len(cropped_images) > 0:
        # Largest area object assumed to be the PCB
        pcb_obj = max(cropped_images, key=lambda o: o.get("area", 0))
        box = pcb_obj["box"].astype(np.float32)
 
        # Top-left in image coords: lowest y (top), and among those lowest x (left)
        tl_px = sorted(box.tolist(), key=lambda p: (p[1], p[0]))[0]
 
        # Convert pixel coords to mm relative to image center
        tl_x_mm = (tl_px[0] - img_center_x) * mm_per_px_x
        tl_y_mm = (tl_px[1] - img_center_y) * mm_per_px_y
 
        # Apply camera flip mapping: real (x,y) = (y_mm, x_mm) then subtract offset
        origin_x_mm = tl_y_mm - 1
        origin_y_mm = tl_x_mm + 9.0
 
        components_json_path = os.path.join(os.path.dirname(__file__), "components.json")
        handler = DataHandler()
        handler.load_existing_json(components_json_path)
        handler.set_PCB_origin(origin_x_mm, origin_y_mm)
        handler.save_json(components_json_path)
 
        print(f"Saved PCB_origin (Top-Left) to components.json: x={origin_x_mm:.3f} mm, y={origin_y_mm:.3f} mm")
    else:
        print("No objects detected; PCB_origin not set.")
except Exception as e:
    print(f"Failed to compute/save PCB_origin: {e}")
 
# # Configurable mapping from image-centered mm to machine tray coordinates
# TRAY_ORIGIN_X = 0.0
# TRAY_ORIGIN_Y = 0.0
# X_SCALE = 1.0
# Y_SCALE = 1.0
 
# # Path to components.json in this repository
# components_json_path = os.path.join(os.path.dirname(__file__), "components.json")
 
# handler = DataHandler()
# handler.load_existing_json(components_json_path)
 
# with open(rect_info_csv, "r", newline="", encoding="utf-8") as f_csv:
#     reader = csv.DictReader(f_csv)
#     count = 0
#     for r in reader:
#         idx = int(r["idx"])
#         cx = float(r["center_x_mm"]) * X_SCALE + TRAY_ORIGIN_X
#         cy = float(r["center_y_mm"]) * Y_SCALE + TRAY_ORIGIN_Y
#         w_mm = float(r["width_mm"])
#         h_mm = float(r["height_mm"])
 
#         handler.add_component(
#             z1=f"CV-{idx}",
#             x_location=cx,
#             y_location=cy,
#             pin_number=0,
#             width=w_mm,
#             length=h_mm,
#         )
#         count += 1
 
# handler.save_json(components_json_path)
# print(f"{count} detections appended to tray_data in {components_json_path}")
 
 