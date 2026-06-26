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

    print(f"Creating CSV at {output_path.resolve()}")

    # My patterns for Regex parsing
    patterns = {
                'Date':                 r'Report Date:\s*([\d-]+)',
                'Ambient Temperature':  r'Ambient Temperature:.*?([\d.]+)',
                'Relative Humidity':    r'Relative Humidity:.*?([\d.]+|NaN)',
                'Surface Wind Speed':   r'Surface Wind Speed:.*?([\d.]+)',
                'Precipitation (24h)':  r'Precipitation \(24h\):.*?([\d.]+)'
                }

    try:
        #Open CSV file and write to it using loop to write parsed rows
       
        with open(output_path, mode='w', newline= '', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            headers = ["Date", "Temperature", "Humidity", "Wind Speed", "Precipitation"]
            writer.writerow(headers)

            # Loop through every html file, to extract data
            for html_file in target_dir.glob('*.html'):
                print(f"Processing {html_file.name}...")
                results = {}

                for key,pattern in patterns.items():
                    match = re.search(pattern, file_name)
                if match:
                    extracted_val = float(match.group(1))
                    if key == 'Date' or extracted_val == 'NaN':
                        results[key] = extracted_val
                    else:
                        results[key] = float(extracted_val)
                else: 
                    results[key] = None  #flags missing data for warning

    except Exception as e:   
        print(f"An error occurred: {e}")s
   
    #at this point we are finished with extraction
    print("Extraction complete!")

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument('--parse', action='store_true', required=True)
    parser.add_argument('--path', type=str, default='.', help='Define the folder path')
    parser.add_argument('-f', type=str, default='energy_data.csv', help='Provide the filename')

    args = parser.parse_args()
    
    if args.parse:
        try:
            data = []


            for file in sorted(folder.glob("*.html")):







        except FileNotFoundError:
            print("none")


if __name__ == "__main__":
    main()

