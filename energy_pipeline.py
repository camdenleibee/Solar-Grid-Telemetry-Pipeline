# Argparse 

import argparse
import re
from pathlib import Path


parser = argparse.ArgumentParser()

parser.add_argument('--parse', action='store_true', required=True)
parser.add_argument('--path', type=str, default='.', help='Define the folder path')
parser.add_argument('-f', type=str, default='energy_data.csv', help='Provide the filename')


args = parser.parse_args()


if args.parse:
    try:
        print("Test")

    except FileNotFoundError:
        print("none")
