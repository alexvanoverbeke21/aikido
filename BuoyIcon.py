from enum import Enum
import re
from os import path, listdir

from backend.src.main.Utils.ResourcePath import resource_path

# load icons from images folder
images_path = resource_path("resources/images")
names = listdir(images_path)
names = [re.sub(r"\.[^.]*$", "", name) for name in names]
names = {name: name for name in names}
names["None"] = "None"
#print(names)
BuoyIcon = Enum("BuoyIcon", names)