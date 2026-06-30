''''
Midterm1: Systems & Data Engineering Pipeline
Description: Automated pipeline to ingest, parse, analyze, and visualize through graphs (timeline, scatter & histogram)
             disparate legacy HTML weather logs and JSON grid metrics.
             Includes strict error handling to meet the "Never Crash" mandate.
'''
import argparse
import json
import csv
import re
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt


 # Using Regex to extract values from my data    
def extract(directory: Path, file_name: str):
    """
    Parses legacy HTML weather logs and merges them with JSON grid metrics.
    Outputs a consolidated CSV file.
    
    Args:
        directory (Path): Target folder containing the raw data.
        file_name (str): Output filename for the generated CSV.
    """
    target_dir = Path(directory)

    output_path = Path.cwd() / file_name

    files_read = 0
    warnings = 0

    if not target_dir.exists() or not target_dir.is_dir():
        print(f"Warning: The directory '{directory}' does not exist.")
        return
    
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
            writer = csv.writer(csvfile)
            headers = [
                "Date", "Temperature", "Humidity", "Wind Speed", "Precipitation",
                "Power Generation", "Battery Efficiency", "Grid Curtailment"
            ]

            writer.writerow(headers)

            # Loop through every html file, to extract data
            for html_file in target_dir.rglob('*.html'):
                files_read +=1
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
                                warnings += 1
                    else: 
                        results[key] = None
                        warnings +=1 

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
        print(f"Total HTML files read: {files_read}") 
        print(f"Output CSV generated:  {output_path.name}")
        print("="*30 + "\n")

def analyze(file_name: str, mode: str):
    """
    Performs vectorized statistical analysis on the merged dataset to quantify 
    the relationship between ambient temperature and solar grid performance.
    
    Args:
        file_name (str): The path to the parsed CSV dataset.
        mode (str): The analytical mode to execute ('corr', 'curtailment', or 'impact').
    """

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
                        continue # we are skip any rows with corrupted float data
    except FileNotFoundError:
        print(f"Critical Error: {file_name} not found. Make sure torun --parse first")
        return

    if not temps:
        print("Error: No valid numerical data found to analyze.")
        return

    # vectorization: convert lists to NumPy arrays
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

def plot(file_name: str, style: str):
    """
    Generates matplotlib visualizations to illustrate 
    system analytics and environmental distributions. Saves output to disk.
    
    Args:
        file_name (str): The path to the parsed CSV dataset.
        style (str): The specified visualization type ('scatter', 'histogram', or 'timeline').
    """

    print(f"Loading the data from {file_name} for '{style}'plot ...")

    #Initiate lists for the data 
    dates, temps, powers, batteries = [], [], [], []

    try: 
        with open(file_name, mode = 'r', encoding = 'utf-8') as csvFile:
            reader = csv.DictReader(csvFile)
            for row in reader:
                if row['Temperature'] and row['Power Generation'] and row["Battery Efficiency"]:
                    try:
                        dates.append(row['Date'])
                        temps.append(float(row['Temperature']))
                        powers.append(float(row['Power Generation']))
                        batteries.append(float(row['Battery Efficiency']))
                    except ValueError:
                        continue

    except FileNotFoundError:
        print(f"Critical Error: {file_name} is not found .")
        return
    #Change to NumPy arrays for plotting
    temp_arr = np.array(temps)
    power_arr = np.array(powers)
    batt_arr = np.array(batteries)
    try:
        if style == 'histogram':
            # Make the paper/canvas
            plt.figure(figsize=(10,6))
            # Make the histogram
            plt.hist(temp_arr, bins=10, color='darkblue', edgecolor='black')

            plt.title("Temperature Distribution", fontsize=14, fontweight='bold')
            plt.xlabel("Temperature (Celsius)", fontsize=12)
            plt.ylabel('Number of Days', fontsize=12)
            plt.grid(axis='y', linestyle='--', alpha=0.7)


            # save the histogram to disk
            file_output = 'histo_plot.png'
            plt.tight_layout()
            plt.savefig(file_output)
            print(f"Success, the histogram saved to the working directory as {file_output}")

        elif style == 'scatter':
            # Make the paper/canvas
            plt.figure(figsize=(10,6))

            plt.scatter(temp_arr, batt_arr, color = 'yellow', alpha=0.6, edgecolors='black', label='Daily Telemetry Logs', zorder=2)
            
            #Grid underneath
            plt.gca().set_axisbelow(True)
            plt.grid(True, linestyle='--', alpha=0.5, color='gray')

            # calculate the linear regression 
            m, b = np.polyfit(temp_arr, batt_arr, 1)
            regress_line = (m*temp_arr) + b

            # plot the regression line
            plt.plot(temp_arr, regress_line, color='blue', linewidth=2, label=f'Thermal Degradation Line (m = {m})')

            # Labels 
            plt.title("System Analytics: Ambient Temp vs. Battery Efficiency", fontsize=14, fontweight='bold')
            plt.xlabel("Temperature (Celsius)", fontsize=12)
            plt.ylabel("Battery Efficiency Rate (0.0 - 1.0)")
            plt.legend()

            #Save to disk
            file_output = 'scatter_plot.png'
            plt.tight_layout()
            plt.savefig(file_output)
            print(f"Success! The scatter plot has been save to the working directory as {file_output}")
        
        elif style == 'timeline':
            fig, ax1 = plt.subplots(figsize=(12,6))
            days = range(1, len(temp_arr) + 1)
            

            #Left Axis
            color1 = 'tab:red'
            ax1.set_xlabel("Day of Month", fontsize=12)
            ax1.set_ylabel("Ambient Temperature(C)", color=color1, fontsize=12)

            line1 = ax1.plot(days, temp_arr, color=color1, marker='o', label="Temperature")
            ax1.tick_params(axis='y', labelcolor=color1)

            ax2 = ax1.twinx()
            color2='tab:blue'
            ax2.set_ylabel('Power Generated(kWh)', color=color2, fontsize=12)

            line2=ax2.plot(days, power_arr, color=color2, marker='s', linestyle='--', label="Power Generated")
            ax2.tick_params(axis='y', labelcolor=color2)

            plt.title("30-Day Operational Timeline: Temp. vs. Power Generation")
            ax1.grid(True, linestyle='--', alpha=0.5, color='gray')

            lines = line1 + line2
            labels = [l.get_label() for l in lines]
            ax1.legend(lines, labels, loc='upper left')

            file_output = "timeline_plot.png"
            fig.tight_layout()
            plt.savefig(file_output)
            print(f"Success! The Dual-axis timeline is saved to the working directory")
        else:
            print("That is not a valid plot type please enter the following: scatter, histogram, or timeline")
    except Exception as e:
        print("There has been an error, please try again...")

# Use this function to make sure that we are doing plot and data analysis on the most recent data        
def latest_date_check(directory: str, file_name: str):

    #Checks file timestamps to see if csv is up to date
    target_dir = Path(directory)
    csv_path = Path.cwd() / file_name

    # If csv has not been created then lets parse the data
    if not csv_path.exists():
        print(f'{file_name} not found. Running initial extraction...')
        extract(directory, file_name)
        return
    csv_time = csv_path.stat().st_mtime

    # Has the json file been updated more recently then csv
    json_path = target_dir / 'grid_performance.json'
    if json_path.exists() and json_path.stat().st_mtime > csv_time:
        print("Notice: grid_performance.json has been updated. Re-parsing data...")
        extract(directory, file_name)
        return

    # Has any HTML weather log been updated more recently then the CSV
    for html_file in target_dir.rglob('*.html'):
        if html_file.stat().st_mtime > csv_time:
            print(f"Notice: {html_file.name} has been updated. Re-parsing data...")
            extract(directory, file_name)
            return
def main():

    parser = argparse.ArgumentParser(description="Process solar array metrics and weather logs.")

    
    parser.add_argument('--parse', action='store_true', help='Run the ingestion framework to retrieve data')
    parser.add_argument('--analyze', type=str, choices=['corr', 'curtailment', 'impact'], help='Run vectorization analysis')
    parser.add_argument('--plot', type=str, choices=['scatter', 'timeline', 'histogram'], help='Create data visualization plots')
    parser.add_argument('--path', type=str, default='.', help='Specify the target folder path')
    parser.add_argument('-f', type=str, default='energy_data.csv', dest='filename', help='Provide the output CSV filename')

    args = parser.parse_args()

    # Call functions based on terminal flags
    if args.parse:
        extract(args.path, args.filename)
        
    if args.analyze:
        latest_date_check(args.path, args.filename)
        analyze(args.filename, args.analyze)

    if args.plot:
        latest_date_check(args.path, args.filename)
        plot(args.filename, args.plot)

if __name__ == "__main__":
    main()