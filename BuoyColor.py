import os
from enum import Enum

from backend.src.main.Utils.ResourcePath import resource_path

color_file = resource_path("resources/colors.txt")
with open(color_file, 'r') as f:
    lines = f.read().splitlines()
    
    # Maak een dictionary met naam-waarde-paren voor Enum
    enum_dict = {line.capitalize(): line for line in lines if line.strip()}
    
# Maak dynamisch een Enum aan
BuoyColor = Enum('BuoyColor', enum_dict)
