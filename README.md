# Setup File Generator

A Python-based desktop application developed during my application development internship. It helps users configure and generate application setup packages through a graphical interface.

## Features

- Desktop interface built using Python Tkinter
- Directory browsing and configuration
- JSON-based configuration persistence
- Windows service management using WMI
- IIS service control
- Executable generation using PyInstaller
- Input validation and error handling

## Technologies Used

- Python
- Tkinter
- PyInstaller
- WMI
- JSON

## Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/AaishaRasool/setup-file-generator.git
   ```

2. Navigate to the project directory:

   ```bash
   cd setup-file-generator
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

## Run the Application

```bash
python setup_generator.py
```

## Project Structure

```text
setup-file-generator/
├── setup_generator.py
├── requirements.txt
└── .gitignore
```

## Project Background

This project was completed as part of an application development internship at Jaaji Technologies, with guidance from a mentor.

It provided practical experience in Python desktop application development, Windows system management, configuration handling, and executable packaging.

## Note

This application is designed for Windows environments. Some features require appropriate system permissions and Windows components.
