# Argparse 

import argparse
import json
import csv
import re
import numpy as np
from pathlib import Path


 # Using Regex to extract values from my data    
def extract(directory: Path, file_name: str):
    target_dir = Path(directory)

    output_path = target_dir / file_name

    json_path = target_dir / 'grid_performance.json'
    
    # Ingest JSON Data 
    grid_data = {}
    try:
        with open(json_path, 'r', encoding='utf-8') as jf:
            grid_data = json.load(jf)
    except Exception as e:
        print(f"Warning: Could not read JSON file: {e}")

    print(f"Creating CSV at {output_path.resolve()}")

    # My patterns for Regex parsing
    patterns = {
                'Date':                 r'Report Date:\s*([\d-]+)',
                'Ambient Temperature':  r'Ambient Temperature:.*?([\d.]+)',
                'Relative Humidity':    r'Relative Humidity:.*?([\d.]+|NaN)',
                'Surface Wind Speed':   r'Surface Wind Speed:.*?([\d.]+)',
                'Precipitation (24h)':  r'Precipitation.*?([\d.]+)'
                }

    try:
        #Open CSV file and write to it using loop to write parsed rows
       
        with open(output_path, mode='w', newline= '', encoding='utf-8') as csvfile:
            files_read = 0
            writer = csv.writer(csvfile)
            headers = [
                "Date", "Temperature", "Humidity", "Wind Speed", "Precipitation",
                "Power Generation", "Battery Efficiency", "Grid Curtailment"
            ]

            writer.writerow(headers)

            # Loop through every html file, to extract data
            for html_file in target_dir.rglob('*.html'):
                print(f"Processing {html_file.name}...")
                #Open and read the actual HTML file contents
                with open(html_file, 'r', encoding='utf-8') as f:
                    file_content = f.read()

                results = {}

                for key, pattern in patterns.items():
                    match = re.search(pattern, file_content)
                    if match:
                        extracted_val = match.group(1)
                        if key == 'Date' or extracted_val == 'NaN':
                            results[key] = extracted_val
                        else:
                            try:
                                results[key] = float(extracted_val)
                            except ValueError:
                                results[key] = None
                    else: 
                        results[key] = None

                # Write the data into the csv file that was created 
                date_val = results.get('Date')


                json_date = None
                if date_val:
                    try:
                        year, month, day = date_val.split('-')
                        json_date = f"{month}-{day}-{year}"
                    except ValueError:
                        json_date = date_val # Fallback if the date format is completely broken

                # Reconcile with JSON Grid Metrics using the correctly formatted json_date
                power_gen, batt_eff, curtailment = None, None, None
                
                if json_date and json_date in grid_data:
                    daily_grid = grid_data[json_date]
                    power_gen = daily_grid.get("power_generated_kwh")
                    batt_eff = daily_grid.get("battery_efficiency")
                    curtailment = daily_grid.get("curtailment_event")
                elif date_val:
                    warnings += 1

                # Write to CSV
                if date_val is not None:
                    row_data = [
                        date_val,
                        results.get('Ambient Temperature'),
                        results.get('Relative Humidity'),
                        results.get('Surface Wind Speed'),
                        results.get('Precipitation (24h)'),
                        power_gen,
                        batt_eff,
                        curtailment
                    ]
                    writer.writerow(row_data)

    except Exception as e:   
        print(f"An error occurred: {e}")
   
    #at this point we are finished with extraction
    # Summary Report Output
        print("\n" + "="*30)
        print(" PHASE 1 SUMMARY REPORT")
        print("="*30)
        print(f"Total HTML files read: {files_read}") # Make sure you set files_read = 0 earlier!
        print(f"Output CSV generated:  {output_path.name}")
        print("="*30 + "\n")

def analyze(file_name: str, mode: str):
    print(f"Loading data from {file_name} for '{mode}' analysis...")
    
    # My lists to hold my data
    temps, powers, batteries, curtailments = [], [], [], []
    
    # Go through CSV, read and filter data
    try:
        with open(file_name, mode='r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                # get the rows that have all the data we need for math
                if row['Temperature'] and row['Power Generation'] and row['Battery Efficiency']:
                    try:
                        temps.append(float(row['Temperature']))
                        powers.append(float(row['Power Generation']))
                        batteries.append(float(row['Battery Efficiency']))
                        # Convert string "True"/"False" back into a boolean
                        curtailments.append(row['Grid Curtailment'] == 'True') 
                    except ValueError:
                        continue # Gracefully skip any rows with corrupted float data
    except FileNotFoundError:
        print(f"Critical Error: {file_name} not found. Make sure torun --parse first")
        return

    if not temps:
        print("Error: No valid numerical data found to analyze.")
        return

    # 3. Vectorization: Convert lists to NumPy arrays
    temp_arr = np.array(temps)
    power_arr = np.array(powers)
    batt_arr = np.array(batteries)
    curt_arr = np.array(curtailments)

    print("\n" + "="*40)
    print(f" PHASE 2 ANALYSIS: {mode.upper()}")
    print("="*40)

    # Doing all the Matrix Math and Statistical Analysis
    try:
        if mode == 'corr':
           # stack the arrays
            data_matrix = np.vstack([temp_arr, power_arr, batt_arr])
            corr_matrix = np.corrcoef(data_matrix)
            
            # slice the 3x3 matrix to get a 1x2 (Temp vs Power, Temp vs Batt)
            temp_correlations = corr_matrix[0, 1:] 
            print("Pearson Correlation Matrix (1x2):")
            print(f"Temp vs Power Generation:   {temp_correlations[0]:.4f}")
            print(f"Temp vs Battery Efficiency: {temp_correlations[1]:.4f}")

        elif mode == 'curtailment':
            # Use boolean indexing (masking) to isolate temperatures on curtailment days
            curt_temps = temp_arr[curt_arr]
            if len(curt_temps) > 0:
                print(f"Total Curtailment Days Analyzed: {len(curt_temps)}")
                print(f"Mean Temperature:           {np.mean(curt_temps):.2f}°C")
                print(f"Standard Deviation:         {np.std(curt_temps):.2f}°C")
            else:
                print("No curtailment events found in the data.")

        elif mode == 'impact':
            # Calculate covariance matrix between Temp and Power
            cov_matrix = np.cov(temp_arr, power_arr)
            # Isolate the specific covariance value from the matrix
            cov_val = cov_matrix[0, 1]
            print("Statistical Covariance:")
            print(f"Temp vs Power Generation:   {cov_val:.2f}")
            
    except Exception as e:
        print(f"A mathematical error occurred: {e}")
        
    print("="*40 + "\n")



def main():
    parser = argparse.ArgumentParser(description="Process solar array metrics and weather logs.")

    
    parser.add_argument('--parse', action='store_true', help='Run the ingestion framework')
    parser.add_argument('--analyze', type=str, choices=['corr', 'curtailment', 'impact'], help='Run vectorization analysis')
    parser.add_argument('--path', type=str, default='.', help='Define the target folder path')
    parser.add_argument('-f', type=str, default='energy_data.csv', dest='filename', help='Provide the output CSV filename')

    args = parser.parse_args()

    # Call functions based on terminal flags
    if args.parse:
        extract(args.path, args.filename)
        
    if args.analyze:
        analyze(args.filename, args.analyze)

if __name__ == "__main__":
    main()