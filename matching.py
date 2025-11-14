import csv
import json
import os

class DataHandler:
    def __init__(self):
        self.PCB_data = []
        self.tray_data = []       # <-- hier hinzufügen
        self.existing_data = {}

    def load_existing_json(self, filepath):
        """Lädt die bestehende JSON-Datei, alle Keys bleiben erhalten."""
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                self.existing_data = json.load(f)
        else:
            self.existing_data = {}

        # PCB_data aus der existierenden Datei übernehmen, falls vorhanden
        self.PCB_data = self.existing_data.get("PCB_data", [])
        # tray_data aus der existierenden Datei übernehmen, falls vorhanden
        self.tray_data = self.existing_data.get("tray_data", [])

    def load_csv(self, filepath, start_row=16, delimiter=";"):
        """CSV einlesen und PCB_data neu erstellen (vorher leeren).

        Robust gegen unterschiedliche Header (mm/mil) und zusätzliche Kopfzeilen.
        """
        self.PCB_data = []  # vorher leeren

        def _to_float(val, default=0.0):
            try:
                if val is None:
                    return default
                s = str(val).strip().replace(" ", "")
                if s == "":
                    return default
                # allow comma decimals just in case
                s = s.replace(",", ".")
                return float(s)
            except Exception:
                return default

        def _to_int(val, default=0):
            try:
                if val is None:
                    return default
                s = str(val).strip()
                if s == "":
                    return default
                return int(float(s))
            except Exception:
                return default

        with open(filepath, newline="", encoding="latin1") as csvfile:
            reader = csv.reader(csvfile, delimiter=delimiter)
            all_rows = list(reader)

            # Versuche Header-Zeile automatisch zu finden
            header_idx = None
            for i, row in enumerate(all_rows):
                if len(row) >= 7 and row[0].strip() == "Designator":
                    header_idx = i
                    break

            if header_idx is None:
                # Fallback auf start_row, falls Header nicht gefunden
                data_rows = all_rows[max(start_row - 1, 0):]
            else:
                data_rows = all_rows[header_idx + 1:]

            for row in data_rows:
                if not row or len(row) < 11:
                    # nicht genug Spalten → Ende oder überspringen
                    if not row or (len(row) == 0 or (len(row) > 0 and row[0].strip() == "")):
                        break
                    continue

                # Leere Zeile beendet die Liste
                if not row[0].strip():
                    break

                # Kopfzeilen/Divider überspringen
                if row[0].strip() == "Designator":
                    continue

                designator = row[0].strip()
                mpn = row[1].strip()
                footprint = row[3].strip()
                x_loc = _to_float(row[4])
                y_loc = _to_float(row[5])
                rotation = _to_int(row[6])
                length = _to_float(row[8])
                width = _to_float(row[9])
                pin_number = _to_int(row[10])

                existing = next((comp for comp in self.PCB_data if comp["MPN"] == mpn), None)

                if existing:
                    existing["quantity"] += 1
                    existing["location"].append({
                        "designator": designator,
                        "x-location": x_loc,
                        "y-location": y_loc,
                        "rotation": rotation,
                        "matched_x-location": 0,
                        "matched_y-location": 0
                    })
                else:
                    self.PCB_data.append({
                        "MPN": mpn,
                        "footprint": footprint,
                        "quantity": 1,
                        "placed": 0,
                        "matched": False,
                        "location": [{
                            "designator": designator,
                            "x-location": x_loc,
                            "y-location": y_loc,
                            "rotation": rotation,
                            "matched_x-location": 0,
                            "matched_y-location": 0

                        }],
                        "pin_number": pin_number,
                        "dimensions": {
                            "width": width,
                            "length": length
                        }
                    })


    #sets PCB_origin to align PnP files with tray coordinates
    def set_PCB_origin(self, x_origin: float, y_origin: float):
          self.existing_data["PCB_origin"] = {
        "x": x_origin,
        "y": y_origin
    }  
    

    def add_component(
        self,
        z1="",
        z2="",
        z3="",
        x_location=0,
        y_location=0,
        pin_number=0,
        width=10,
        length=10
    ):
        
        print("Komponente hinzugefügt")
        component = {
            "markings": [{
                    "m1": z1,
                    "m2": z2,
                    "m3": z3
            } ],
            "location": [
                {
                    "x-location": x_location,
                    "y-location": y_location,
                    "matched": False
                }
            ],
            "pin_number": pin_number,
            "dimensions": {
                "width": width,
                "length": length
            }
        }

        # Direkt in tray_data einfügen
        self.tray_data.append(component)

        # Auch in der bestehenden JSON aktualisieren
        self.existing_data["tray_data"] = self.tray_data



    def clear_data(self):
        """Leert PCB_data und tray_data, Rest bleibt unverändert."""
        self.PCB_data = []
        self.tray_data = []
        # In der existierenden JSON ebenfalls leeren, ohne andere Keys zu berühren
        self.existing_data["PCB_data"] = []
        self.existing_data["tray_data"] = []


    
    def save_json(self, filepath):
        """Speichert PCB_data und tray_data, alle anderen Keys bleiben unverändert."""
        # Existierende JSON laden, falls noch nicht geladen
        if not hasattr(self, "existing_data"):
            if os.path.exists(filepath):
                with open(filepath, "r", encoding="utf-8") as f:
                    self.existing_data = json.load(f)
            else:
                self.existing_data = {}

        # PCB_data und tray_data ersetzen
        self.existing_data["PCB_data"] = self.PCB_data
        self.existing_data["tray_data"] = self.tray_data

        # JSON zurückschreiben
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.existing_data, f, indent=2)


    

    #--------------------------- Matching algorithms start here ---------------------------


    def match_MPN(self):
   

        def normalize(s):
            """Uppercase alphanumeric normalization."""
            if not s:
                return ""
            return ''.join(c for c in s.upper() if c.isalnum())

        # Normalize PCB MPNs
        pcb_mpn_list = [(pcb_comp, normalize(pcb_comp["MPN"])) for pcb_comp in self.PCB_data]

        for tray_comp in self.tray_data:
            tray_loc = tray_comp["location"][0]
            if tray_loc.get("matched", False):
                continue

            # Normalize markings
            tray_markings = [normalize(tray_comp["markings"][0].get(f"m{i}")) for i in range(1, 4)]
            matched_flag = False

            for pcb_comp, norm_pcb_mpn in pcb_mpn_list:
                pcb_quantity = pcb_comp["quantity"]
                # Count already matched locations
                matched_count = sum(1 for loc in pcb_comp["location"] if loc.get("matched_x-location", 0) != 0)

                if matched_count >= pcb_quantity:
                    continue  # Skip if PCB quantity already fulfilled

                for tm in tray_markings:
                    if not tm or tm.isalpha():  # Only letters → manufacturer → skip
                        continue

                    # Smart match: MPN must match exactly (or with normalized tolerance)
                    if norm_pcb_mpn == tm:
                        # Fill PCB locations up to quantity
                        for loc in pcb_comp["location"]:
                            if matched_count >= pcb_quantity:
                                break
                            if loc.get("matched_x-location", 0) == 0 and loc.get("matched_y-location", 0) == 0:
                                loc["matched_x-location"] = tray_loc["x-location"]
                                loc["matched_y-location"] = tray_loc["y-location"]
                                matched_count += 1

                        pcb_comp["matched"] = True
                        tray_loc["matched"] = True
                        matched_flag = True
                        break  # stop checking other markings for this PCB

                if matched_flag:
                    break  # stop checking other PCB components

            # Unmatched tray component → mark as unmatched in tray_data
            if not matched_flag:
                tray_loc["matched"] = False
                tray_loc["unmatch_reason"] = "No MPN match found"

    def match_by_dimensions(self, tolerance_percent=10.0, min_confidence=0.7):
        """
        Match components based purely on physical dimensions with camera measurement tolerance.
        Compares shorter side with shorter side and longer with longer.
        No pin count validation - only dimension matching.
        
        Args:
            tolerance_percent: Allowed deviation percentage for dimensions (default 5%)
            min_confidence: Minimum confidence score for a match (0.0-1.0)
        """
        
        def normalize_dimensions(dims):
            """
            Normalize dimensions so that shorter side is always first.
            Returns: (shorter, longer) tuple
            """
            if not dims or dims.get("width", 0) == 0 or dims.get("length", 0) == 0:
                return (0, 0)
                
            w, l = dims["width"], dims["length"]
            return (min(w, l), max(w, l))
        
        def calculate_dimension_score(tray_dims, pcb_dims, tolerance):
            """
            Calculate matching confidence based on normalized dimension similarity.
            Compares shorter with shorter and longer with longer.
            """
            tray_short, tray_long = normalize_dimensions(tray_dims)
            pcb_short, pcb_long = normalize_dimensions(pcb_dims)
            
            if tray_short == 0 or tray_long == 0 or pcb_short == 0 or pcb_long == 0:
                return 0.0
            
            # Calculate relative errors for both dimensions
            short_error = abs(tray_short - pcb_short) / pcb_short
            long_error = abs(tray_long - pcb_long) / pcb_long
            
            # Check if within tolerance
            if short_error > tolerance or long_error > tolerance:
                return 0.0
            
            # Calculate confidence score (higher is better)
            # Weight both dimensions equally
            short_score = 1.0 - (short_error / tolerance)
            long_score = 1.0 - (long_error / tolerance)
            
            # Return average confidence
            return (short_score + long_score) / 2.0
        
        tolerance = tolerance_percent / 100.0
        matches_found = 0
        
        print(f"Starting dimension matching with {tolerance_percent}% tolerance...")
        
        # Process each tray component
        for tray_idx, tray_comp in enumerate(self.tray_data):
            tray_loc = tray_comp["location"][0]
            
            # Skip already matched components
            if tray_loc.get("matched", False):
                continue
                
            tray_dims = tray_comp["dimensions"]
            best_match = None
            best_score = 0.0
            best_pcb_idx = -1
            best_location_idx = -1
            
            print(f"\nProcessing tray component {tray_idx + 1}: {tray_dims}")
            
            # Find best matching PCB component
            for pcb_idx, pcb_comp in enumerate(self.PCB_data):
                pcb_quantity = pcb_comp["quantity"]
                
                # Count already matched locations
                matched_count = sum(1 for loc in pcb_comp["location"] 
                                  if loc.get("matched_x-location", 0) != 0)
                
                if matched_count >= pcb_quantity:
                    continue  # Skip if PCB quantity already fulfilled
                    
                pcb_dims = pcb_comp["dimensions"]
                
                # Calculate dimension matching score
                dimension_score = calculate_dimension_score(tray_dims, pcb_dims, tolerance)
                
                if dimension_score > 0:  # Only proceed if dimensions match
                    print(f"  Checking {pcb_comp['MPN']}: dimension_score={dimension_score:.3f}")
                    
                    if dimension_score >= min_confidence and dimension_score > best_score:
                        best_score = dimension_score
                        best_match = pcb_comp
                        best_pcb_idx = pcb_idx
                        
                        # Find first unmatched location
                        for loc_idx, loc in enumerate(pcb_comp["location"]):
                            if (loc.get("matched_x-location", 0) == 0 and 
                                loc.get("matched_y-location", 0) == 0):
                                best_location_idx = loc_idx
                                break
            
            # Apply best match if found
            if best_match and best_score >= min_confidence:
                # Update PCB location with tray coordinates
                best_match["location"][best_location_idx]["matched_x-location"] = tray_loc["x-location"]
                best_match["location"][best_location_idx]["matched_y-location"] = tray_loc["y-location"]
                
                # Mark as matched
                best_match["matched"] = True
                tray_loc["matched"] = True
                
                # Add detailed match info
                tray_short, tray_long = normalize_dimensions(tray_dims)
                pcb_short, pcb_long = normalize_dimensions(best_match["dimensions"])
                
                tray_loc["match_info"] = {
                    "matched_to": best_match["MPN"],
                    "confidence": best_score,
                    "method": "dimensions_only",
                    "tray_dimensions": f"{tray_short:.2f}x{tray_long:.2f}",
                    "pcb_dimensions": f"{pcb_short:.2f}x{pcb_long:.2f}",
                    "tolerance_used": f"{tolerance_percent}%"
                }
                
                matches_found += 1
                print(f"  [OK] MATCHED to {best_match['MPN']} with confidence {best_score:.3f}")
            
            else:
                # No match found - mark as unmatched in tray_data
                tray_short, tray_long = normalize_dimensions(tray_dims)
                tray_loc["matched"] = False
                tray_loc["unmatch_reason"] = (
                    f"No dimension match found (best score: {best_score:.3f}, "
                    f"dimensions: {tray_short:.2f}x{tray_long:.2f})"
                )
                print(f"  [FAIL] NO MATCH found (best score: {best_score:.3f})")
        
        print(f"\nDimension matching completed: {matches_found} matches found")
        return matches_found

    def print_dimension_analysis(self):
        """
        Print analysis of component dimensions for debugging.
        """
        print("\n=== DIMENSION ANALYSIS ===")
        
        print("\nTray Components:")
        for i, comp in enumerate(self.tray_data):
            dims = comp["dimensions"]
            w, l = dims.get("width", 0), dims.get("length", 0)
            short, long = min(w, l), max(w, l)
            ratio = short/long if long > 0 else 0
            matched_status = "[OK] MATCHED" if comp["location"][0].get("matched", False) else "[FAIL] UNMATCHED"
            print(f"  {i+1}: {short:.2f}x{long:.2f} (ratio: {ratio:.3f}) - {comp.get('pin_number', '?')} pins - {matched_status}")
        
        print("\nPCB Components:")
        for i, comp in enumerate(self.PCB_data):
            dims = comp["dimensions"]
            w, l = dims.get("width", 0), dims.get("length", 0)
            short, long = min(w, l), max(w, l)
            ratio = short/long if long > 0 else 0
            print(f"  {i+1}: {comp['MPN']} - {short:.2f}x{long:.2f} (ratio: {ratio:.3f}) - {comp.get('pin_number', '?')} pins")

    def add_test_tray_components(self):
        """
        Add test tray components with both matching and non-matching dimensions.
        """
        # MATCHING components (should be matched successfully)
        self.add_component(z1="MATCH001", x_location=10, y_location=20, pin_number=8, width=5, length=2)   # Matches U1
        self.add_component(z1="MATCH002", x_location=30, y_location=40, pin_number=2, width=50, length=80)  # Matches R2/R1/R3
        self.add_component(z1="MATCH003", x_location=50, y_location=60, pin_number=2, width=3, length=1)    # Matches L1
        self.add_component(z1="MATCH004", x_location=70, y_location=80, pin_number=16, width=15, length=15)  # Matches IC1/IC2
        self.add_component(z1="MATCH005", x_location=90, y_location=100, pin_number=2, width=40, length=30)  # Matches C1-C5
        
        # NON-MATCHING components (should NOT be matched)
        self.add_component(z1="NOMATCH001", x_location=110, y_location=120, pin_number=4, width=1, length=1)     # Too small
        self.add_component(z1="NOMATCH002", x_location=130, y_location=140, pin_number=6, width=100, length=200) # Too large
        self.add_component(z1="NOMATCH003", x_location=150, y_location=160, pin_number=8, width=7, length=3)     # Wrong dimensions
        self.add_component(z1="NOMATCH004", x_location=170, y_location=180, pin_number=12, width=25, length=35)  # No similar PCB component
        self.add_component(z1="NOMATCH005", x_location=190, y_location=200, pin_number=20, width=8, length=4)    # Close but not exact
        
        print("Added test tray components: 5 matching + 5 non-matching")

    def update_pcb_dimensions_for_testing(self):
        """
        Update PCB component dimensions from CSV data.
        """
        # The dimensions are already loaded from CSV in load_csv function
        # This function is kept for compatibility but dimensions are already set
        print("PCB component dimensions loaded from CSV file")

    def print_matching_summary(self):
        """
        Print a summary of matching results.
        """
        print("\n" + "="*60)
        print("MATCHING RESULTS SUMMARY")
        print("="*60)
        
        matched_count = 0
        unmatched_count = 0
        
        print("\nMATCHED COMPONENTS:")
        for i, comp in enumerate(self.tray_data):
            if comp.get("location", [{}])[0].get("matched", False):
                matched_count += 1
                match_info = comp.get("location", [{}])[0].get("match_info", {})
                print(f"  {matched_count}. {comp.get('markings', [{}])[0].get('m1', 'Unknown')} -> {match_info.get('matched_to', 'Unknown')}")
                print(f"     Confidence: {match_info.get('confidence', 0):.3f}, Dimensions: {match_info.get('tray_dimensions', 'N/A')}")
        
        print(f"\nUNMATCHED COMPONENTS:")
        for i, comp in enumerate(self.tray_data):
            if not comp.get("location", [{}])[0].get("matched", False):
                unmatched_count += 1
                dims = comp.get("dimensions", {})
                w, l = dims.get("width", 0), dims.get("length", 0)
                short, long = min(w, l), max(w, l)
                reason = comp.get("location", [{}])[0].get("unmatch_reason", "Unknown reason")
                print(f"  {unmatched_count}. {comp.get('markings', [{}])[0].get('m1', 'Unknown')} - {short:.1f}x{long:.1f}")
                print(f"     Reason: {reason}")
        
        print(f"\nSUMMARY: {matched_count} matched, {unmatched_count} unmatched out of {matched_count + unmatched_count} total")
        print("="*60)


# Nutzung
#if __name__ == "__main__":
    #handler = DataHandler()
    #handler.load_existing_json("components.json")  # alte JSON laden
    #handler.clear_data()
    #handler.load_csv("test1.csv")                  # PCB_data neu einlesen
    
    # Update PCB dimensions for testing
    #handler.update_pcb_dimensions_for_testing()
    
    # Add test tray components
    
    
    # Print dimension analysis
    #handler.print_dimension_analysis()
    
    # Test dimension matching
    #print("\n" + "="*50)
    #print("TESTING DIMENSION MATCHING")
    #print("="*50)
  
    #matches = handler.match_by_dimensions(tolerance_percent=10.0, min_confidence=0.5)
    
    #print(f"\nTotal matches found: {matches}")
    
    # Print detailed matching summary
    #handler.print_matching_summary()
    
    # Save results
    #handler.save_json("components.json")          # nur PCB_data ersetzen, Rest bleibt
    