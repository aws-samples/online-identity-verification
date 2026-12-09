import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# CDK asset paths in this project are relative to the repository root.
os.chdir(ROOT)
sys.path.insert(0, ROOT)
