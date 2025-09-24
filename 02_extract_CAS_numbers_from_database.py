"""
This script extracts CAS numbers from the ecoinvent database using Brightway2 and saves them in a CSV file.
"""

import os

# set the Brightway2 data directory (if custom location is desired)
os.environ["BRIGHTWAY2_DIR"] = "/home/stew/code/bw25-data"

import bw2data as bd
import csv

PROJECT = "default"
DATABASE = "ecoinvent-3.11-cutoff"


## THE FOLLOWING CODE EXTRACT IN NOW INCORPORATED IN BW2IO
# this uses an edited version of bw2io to add also the CAS number to the database if it is in the .spold file. only two lines need to be added to the code in `eco_spold2.py` (589-590):
# `        if exc.get("casNumber"):
#            data["CAS number"] = exc.get("casNumber")`
            

# set current project and load database
bd.projects.set_current(PROJECT)
db = bd.Database(DATABASE)

# loop through all activities and exchanges and add the CAS number to a dictionary
dict_cas = {}
for act in db: # type: ignore
    for exc in act.exchanges():
        if exc.get("type") == "production" and exc.get("CAS number"):
            dict_cas[exc.get("name")] = exc.get("CAS number")
            print(f'{exc.get("name"): <40} {exc.get("CAS number")}')


# Save dict_cas as a CSV file
with open(f'{DATABASE.replace(".","")}_CAS_numbers.csv', 'w', encoding='utf-8') as f:
    writer = csv.writer(f, delimiter=';')
    writer.writerow(['name', 'CAS number'])
    for key, value in dict_cas.items():
        writer.writerow([key, value])

print(f"Saved {len(dict_cas)} CAS numbers to {DATABASE.replace('.','')}_CAS_numbers.csv")
