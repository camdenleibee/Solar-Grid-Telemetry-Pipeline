# Argparse 

import argparse
import json
import csv
import re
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

                # Reconcile with JSON Grid Metrics
                power_gen, batt_eff, curtailment = None, None, None
                
                if date_val and date_val in grid_data:
                    daily_grid = grid_data[date_val]
                    power_gen = daily_grid.get("Power Generation")
                    batt_eff = daily_grid.get("Battery Storage Efficiency")
                    curtailment = daily_grid.get("Grid Curtailment Events")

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

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument('--parse', action='store_true', required=True)
    parser.add_argument('--path', type=str, default='.', help='Define the folder path')
    parser.add_argument('-f', type=str, default='energy_data.csv', help='Provide the filename')

    args = parser.parse_args()

    if args.parse:
        try:
            extract(args.path,args.f)

        except FileNotFoundError:
            print("none")


if __name__ == "__main__":
    main()

