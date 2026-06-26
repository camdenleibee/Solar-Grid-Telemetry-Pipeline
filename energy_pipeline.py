# Argparse 

import argparse
import json
import csv
import re
from pathlib import Path


# # Check my the files to find matching one
# def find_file(directory: Path, file_name: str):
#     if not directory.is_dir():
#         print(f"ERROR: {directory} is not a valid directory")
#         return
#     print(f"Scanning directory: {directory}")

#     for file_path in directory.iterdir():
#         if file_path.is_file() and file_name == file_path.name:
#            return file_name
#         else:
#             print("There are no matching files please enter another name")




 # Using Regex to extract values from my data    
def extract(directory: Path, file_name: str):
    target_dir = Path(directory)

    output_path = target_dir / file_name

    print(f"Creating CSV at {output_path.resolve()}")

    try:
        #Open CSV file and write to it using loop to write parsed rows
        headers = ["Date", "Temperature", "Humidity", "Wind Speed", "Precipitation"]
        with open(file_name, mode='w', newline= '', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(headers)

            # Loop through every html file, to extract data
            for html_file in target_dir.glob('*.html'):
                print(f"Processing {html_file.name}...")
                results = {}

                patterns = {
                'Ambient Temperature':  r'Temperature:\s*([\d.]+)',
                'Relative Humidity':    r'Humidity:\s*([\d.]+)',
                'Surface Wind Speed':   r'Wind Speed:\s*([\d.]+)',
                'Precipitation (24h)':  r'Precipitation:\s*([\d.]+)'
                }

                for key,pattern in patterns.items():
                    match = re.search(pattern, file_name)
                if match:
                    results[key] = float(match.group(1))
                else: 
                    results[key] = None  #flags missing data for warning
            return results

    except FileNotFoundError:   
        print(f"Error: The directory '{target_dir}' does not exist.")
        exit(1)
   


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

