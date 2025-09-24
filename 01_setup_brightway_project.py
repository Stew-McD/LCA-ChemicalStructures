"""
A simple script to set up a Brightway2 project and import ecoinvent data.
"""

import os

# set the Brightway2 data directory (if custom location is desired)
os.environ["BRIGHTWAY2_DIR"] = "/home/stew/code/bw25-data"
import bw2data as bd
import bw2io as bi

# from ecoinvent_interface import EcoinventRelease, Settings, ReleaseType

# # user name and password are read from environment variables
# my_settings = Settings()
# ei = EcoinventRelease(my_settings)
#ei.list_versions()
#ei.list_system_models(ei.list_versions()[0])

PROJECT_NAME = "default-3.11-cutoff"
EI_VERSION = "3.11"
EI_SYSTEM_MODEL = "cutoff"

bd.projects.set_current(PROJECT_NAME)
print(f"Current project: {bd.projects.current}")
print(f"Importing ecoinvent {EI_VERSION} {EI_SYSTEM_MODEL}...")
bi.import_ecoinvent_release(EI_VERSION, EI_SYSTEM_MODEL)
