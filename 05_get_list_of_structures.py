"""
Get a list of all structures in the ChemicalStructureGallery directory and save it to a text file.

This is then used in the gallery-ecoinvent-chemical-structures.html file.

Currently, it needs to be copied in man
"""


import os
PATH = "ChemicalStructureGallery"

structure_list = os.listdir(PATH)
structure_paths = [os.path.join(PATH, structure) for structure in structure_list]

with open("list_of_structures.txt", "w") as f:
    f.write("[\n")
    for structure_path in structure_paths:
        f.write(f'    "{structure_path}",\n')
    f.write("]\n")