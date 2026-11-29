# To make absolute imports work...
import sys
from os.path import dirname
sys.path.append(dirname(__file__))

from .reference_tabs import ReferenceTabsDocker
