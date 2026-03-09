#!/usr/bin/env python3
"""
Main entry point for the Shelfie application.
This script sets up the Python path and runs the Streamlit app.
"""
import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = str(Path(__file__).parent.absolute())
sys.path.insert(0, project_root)

# Now run the Streamlit app without importing it to avoid bare mode warnings
from streamlit.web import cli as stcli

if __name__ == "__main__":
    # Set the app's working directory to the project root
    os.chdir(project_root)

    # Invoke Streamlit to run the UI script
    sys.argv = ["streamlit", "run", "shelfie/frontend/ui.py"]
    sys.exit(stcli.main())
