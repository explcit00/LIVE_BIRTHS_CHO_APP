CHO_BIRTHS_APP_v1.1

A simple desktop application for managing and analyzing birth records for the Cagayan de Oro City Health Office (CHO).

Table of Contents

-Overview
-Features
-Installation
-Usage
-File Structure
-Requirements
-Contributing
-License
-Overview

CHO_BIRTHS_APP_v1.1 is a Python-based application designed to process, analyze, and display birth records efficiently. 
It includes a simple GUI, background images, and support files to provide a user-friendly interface for health office staff.

Features

-Load and process birth data
-Display summary statistics
-User-friendly GUI with background images (app_bg.png, APP_BG.tif)
-Easy deployment with Python

Installation

1. Clone the repository:
   git clone https://github.com/explcit00/CHO_BIRTHS_APP_v1.1.git
2. Navigate to the project folder:
   cd CHO_BIRTHS_APP_v1.1
3. Install required dependencies:
   pip install -r requirements.txt

Usage

1. Run the main Python script:
   python cho_births_v1.1.py
2. Follow the GUI prompts to load and process birth records.
3. Export or save summarized data as needed.

File Structure

CHO_BIRTHS_APP_v1.1/
├─ cho_births_v1.1.py      # Main Python script
├─ requirements.txt        # Python dependencies
├─ APP_BG.tif              # Application background image (TIF)
├─ app_bg.png              # Application background image (PNG)
├─ images.png              # Other UI images
└─ README.md               # Project documentation

Requirements

-Python 3.10+
-Libraries listed in requirements.txt (e.g., pandas, Streamlit, tkinter, etc.)
