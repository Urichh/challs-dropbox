#!/usr/bin/env python3

import geopandas as gpd
import struct
import os
import subprocess
import sys
import signal

local_path = os.path.dirname(os.path.abspath(__file__))
data = gpd.read_file(os.path.join(local_path, "ne_10m_admin_0_countries.shp"))
# list of SOVEREIGNTIES
sovereignties = data['SOVEREIGNT'].unique()
EU = ['Austria', 'Belgium', 'Bulgaria', 'Croatia', 'Cyprus', 'Czechia', 'Denmark', 'Estonia', 'Finland', 'France', 'Germany', 'Greece', 'Hungary', 'Ireland', 'Italy', 'Latvia', 'Lithuania', 'Luxembourg', 'Malta', 'Netherlands', 'Poland', 'Portugal', 'Romania', 'Slovakia', 'Slovenia', 'Spain', 'Sweden']

# from double to byte
def double_to_bytes(d):
    """
    Convert a double to bytes.
    """
    return struct.pack("<d", d)


def bytes_to_double(b):
    """
    Convert bytes to a double.
    """
    return struct.unpack("<d", b)[0]

# border countries eu countries
def get_border_countries(country):
    """
    Get the border countries of a given country.
    """
    # Get the geometry of the country
    country_geom = data[data['SOVEREIGNT'] == country].geometry.values[0]
    # Get the border line
    border_line = country_geom.boundary
    # Get the border countries
    return country_geom

# verify coordinates inside the country
def is_inside_country(country_geom, lat, lon):
    """
    Check if the given coordinates are inside the given country.
    """
    # Get the geometry of the country
    # Check if the coordinates are inside the country
    coords = gpd.points_from_xy([lon], [lat])
    return country_geom.contains(coords)

borders = {x: get_border_countries(x) for x in EU}

def alarm_handler(signum, frame):
    print("Execution timed out!")
    exit(1)

# Set up alarm
signal.signal(signal.SIGALRM, alarm_handler)
signal.alarm(10)

print("We allow only national code to be executed!")
country = input("Which country are you in?\n")
if country not in EU:
    print("You are not in an EU country!")
    exit(1)

border = borders[country]

code = input("Enter your code: ")
## decode from hex
try:
    code = bytes.fromhex(code)
except ValueError:
    print("Invalid hex code!")
    exit(1)

## split into 8 byte chunks
if len(code) % 8 != 0:
    print("Code must be a multiple of 16 bytes!")
    exit(1)

# max 160 bytes
if len(code) > 160:
    print("Code must be less than 160 bytes!")
    exit(1)

# check if the code is valid
for i in range(0, len(code), 16):
    chunk = code[i:i+16]
    if len(chunk) != 16:
        print("Code must be a multiple of 16 bytes!")
        exit(1)
    lat = bytes_to_double(chunk[:8])
    lon = bytes_to_double(chunk[8:])
    if not is_inside_country(border, lat, lon):
        print(f"Coordinates ({lat}, {lon}) are not inside {country}!")
        exit(1)
print("All coordinates are valid!")

# write the code to a tmp file using mktemp
tmp_file = f"/tmp/code_{os.urandom(8).hex()}.bin"
with open(tmp_file, "wb") as f:
    f.write(code)

# Execute the runner program with the temporary file as a parameter
try:
    os.execve("./runner", ["./runner", tmp_file], os.environ)
except FileNotFoundError:
    print("Error: runner executable not found!")
    exit(1)
except Exception as e:
    print(f"Error: {e}")
    exit(1)