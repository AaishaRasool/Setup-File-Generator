import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import json
import shutil
import subprocess
import wmi
import sys
from datetime import datetime

class SetupGenerator:
    def __init__(self, root):
        self.root = root
        self.root.title("Setup Generator")
        self.root.geometry("800x400")
        self.root.configure(padx=10, pady=10)

        # UI Components
        tk.Label(root, text="Source Files Directory (absolute path)", wraplength=200, justify="left").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.source_entry = tk.Entry(root, width=60)
        self.source_entry.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        tk.Button(root, text="Browse", command=self.browse_source).grid(row=0, column=2, padx=10, pady=10)

        tk.Label(root, text="Destination Directory (absolute path)", wraplength=200, justify="left").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.dest_entry = tk.Entry(root, width=60)
        self.dest_entry.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        tk.Button(root, text="Browse", command=self.browse_dest).grid(row=1, column=2, padx=10, pady=10)

        self.stop_iis_var = tk.BooleanVar()
        tk.Checkbutton(root, text="Stop IIS During Installation", variable=self.stop_iis_var).grid(row=2, column=0, columnspan=3, padx=10, pady=10, sticky="w")

        tk.Label(root, text="Services to Stop", wraplength=200, justify="left").grid(row=3, column=0, padx=10, pady=10, sticky="w")
        self.service_combobox = ttk.Combobox(root, width=57, postcommand=self.update_service_list)
        self.service_combobox.grid(row=3, column=1, padx=10, pady=10, sticky="ew")
        self.service_combobox.bind('<KeyRelease>', self.filter_services)
        self.services = []  # Store all services here
        self.populate_services()

        tk.Button(root, text="Generate", command=self.generate_executable).grid(row=4, column=1, padx=10, pady=20)

        root.grid_columnconfigure(1, weight=1)

        self.load_settings()

    def browse_source(self):
        path = filedialog.askdirectory(initialdir=os.getcwd())  # Use root folder as base
        if path:
            self.source_entry.delete(0, tk.END)
            self.source_entry.insert(0, path)
            self.save_settings()

    def browse_dest(self):
        path = filedialog.askdirectory(initialdir=os.getcwd())  # Use root folder as base
        if path:
            self.dest_entry.delete(0, tk.END)
            self.dest_entry.insert(0, path)
            self.save_settings()

    def populate_services(self):
        try:
            c = wmi.WMI()
            services = c.Win32_Service()
            self.services = [service.Name for service in services if service.State == "Running"]
            self.service_combobox['values'] = self.services
            self.service_combobox.set('')
        except Exception as e:
            messagebox.showerror("WMI Error", f"Failed to load services: {e}")
            self.services = []
            self.service_combobox['values'] = []

    def update_service_list(self):
        current_text = self.service_combobox.get().lower()
        if current_text:
            filtered = [s for s in self.services if current_text in s.lower()]
            self.service_combobox['values'] = filtered
        else:
            self.service_combobox['values'] = self.services

    def filter_services(self, event):
        typed = self.service_combobox.get().lower()
        if typed:
            filtered = [s for s in self.services if typed in s.lower()]
            self.service_combobox['values'] = filtered
        else:
            self.service_combobox['values'] = self.services
            self.service_combobox.set('')

    def save_settings(self):
        settings = {
            "source_path": self.source_entry.get(),
            "dest_path": self.dest_entry.get(),
            "stop_iis": self.stop_iis_var.get(),
            "services": self.service_combobox.get()
        }
        appdata = os.getenv("APPDATA")
        config_dir = os.path.join(appdata, "SetupGenerator")
        os.makedirs(config_dir, exist_ok=True)
        with open(os.path.join(config_dir, "settings.json"), "w") as f:
            json.dump(settings, f, indent=2)

    def load_settings(self):
        config_path = os.path.join(os.getenv("APPDATA"), "SetupGenerator", "settings.json")
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                settings = json.load(f)
                self.source_entry.insert(0, settings.get("source_path", ""))
                self.dest_entry.insert(0, settings.get("dest_path", ""))
                self.stop_iis_var.set(settings.get("stop_iis", False))
                self.service_combobox.set(settings.get("services", ""))

    def generate_executable(self):
        source_path = self.source_entry.get()
        dest_path = self.dest_entry.get()
        stop_iis = self.stop_iis_var.get()
        services = [self.service_combobox.get()] if self.service_combobox.get() else []

        if not source_path or not dest_path:
            messagebox.showerror("Error", "Please select both source and destination directories.")
            return

        # Check if source_path is a zip file or a folder
        source_is_zip = os.path.isfile(source_path) and source_path.lower().endswith('.zip')

        # Create deployment script
        deploy_script = f"""import os
import shutil
import subprocess
import zipfile
import sys
from datetime import datetime

def get_exe_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

# Get directories
exe_dir = get_exe_dir()
dest_path = r"{dest_path}"
stop_iis = {stop_iis}
services = {services}
source_is_zip = {source_is_zip}

# Replace username in paths if they contain a Users folder
try:
    current_username = os.environ['USERNAME']
except KeyError:
    try:
        current_username = os.getlogin()
    except:
        current_username = "Unknown"

# Function to replace username in a path
def replace_username_in_path(path):
    parts = path.split(os.sep)
    if len(parts) > 1 and parts[0].upper().startswith('C:') and 'Users' in parts:
        users_index = parts.index('Users')
        if users_index + 1 < len(parts):
            parts[users_index + 1] = current_username
            return os.sep.join(parts)
    return path

# Apply username replacement to Dest path if it contains Users
dest_path = replace_username_in_path(dest_path)
dest_path = os.path.normpath(dest_path)

# Log file for debugging
log_file = os.path.join(os.getenv("TEMP"), f"SetupGenerator_Logs_{{datetime.now().timestamp()}}.log")

def log(message):
    with open(log_file, 'a') as f:
        f.write(f"{{datetime.now()}} {{message}}\\n")

try:
    log(f"Exe dir: {{exe_dir}}")
    log(f"Current username: {{current_username}}")
    log(f"Dest path: {{dest_path}}")

    # Determine the base path (bundled resources in PyInstaller)
    if getattr(sys, '_MEIPASS', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")

    # Source path is bundled as "source_data" inside the executable
    bundled_source_path = os.path.join(base_path, "source_data")

    # Validate bundled source path
    if not os.path.exists(bundled_source_path):
        log(f"ERROR: Bundled source path {{bundled_source_path}} does not exist inside the executable.")
        raise FileNotFoundError(f"Bundled source path {{bundled_source_path}} does not exist.")

    # Stop IIS and services
    if stop_iis:
        log("Stopping IIS...")
        subprocess.run(["iisreset", "/stop"], check=True)
    for service in services:
        if service:
            log(f"Stopping service {{service}}...")
            subprocess.run(["net", "stop", service], check=True)

    # Create destination directory
    if not os.path.exists(dest_path):
        os.makedirs(dest_path)

    # Handle bundled source path
    if source_is_zip:
        log(f"Extracting bundled zip file {{bundled_source_path}} to {{dest_path}}...")
        with zipfile.ZipFile(bundled_source_path, 'r') as zip_ref:
            zip_ref.extractall(dest_path)
    else:
        log(f"Copying bundled contents from {{bundled_source_path}} to {{dest_path}}...")
        for item in os.listdir(bundled_source_path):
            source_item = os.path.join(bundled_source_path, item)
            dest_item = os.path.join(dest_path, item)
            if os.path.isfile(source_item):
                log(f"Copying file {{item}}...")
                shutil.copy2(source_item, dest_item)
            elif os.path.isdir(source_item):
                log(f"Copying directory {{item}}...")
                shutil.copytree(source_item, dest_item, dirs_exist_ok=True)

    # Start services and IIS
    for service in reversed(services):
        if service:
            log(f"Starting service {{service}}...")
            subprocess.run(["net", "start", service], check=True)
    if stop_iis:
        log("Starting IIS...")
        subprocess.run(["iisreset", "/start"], check=True)

    log("Deployment completed successfully.")
except Exception as e:
    log(f"ERROR: {{str(e)}}")
    raise
"""

        # Write deployment script to a temporary file
        with open("deploy.py", "w") as f:
            f.write(deploy_script)

        # Create version info file for PyInstaller
        version_info = """VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=(1, 0, 0, 0),
    prodvers=(1, 0, 0, 0),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
      StringTable(
        u'040904B0',
        [StringStruct(u'CompanyName', u'YourCompany'),
         StringStruct(u'FileDescription', u'Setup Generator Application'),
         StringStruct(u'FileVersion', u'1.0.0.0'),
         StringStruct(u'InternalName', u'SetupGenerator'),
         StringStruct(u'LegalCopyright', u'© 2025 YourCompany'),
         StringStruct(u'OriginalFilename', u'SetupGenerator.exe'),
         StringStruct(u'ProductName', u'Setup Generator'),
         StringStruct(u'ProductVersion', u'1.0.0')])
      ]),
    VarFileInfo([VarStruct(u'Translation', [1033, 1200])])
  ]
)
"""
        with open("version_info.txt", "w", encoding="utf-8") as f:
            f.write(version_info)

        # Create manifest file to request Administrator privileges
        manifest = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v3">
    <security>
      <requestedPrivileges>
        <requestedExecutionLevel level="requireAdministrator" uiAccess="false"/>
      </requestedPrivileges>
    </security>
  </trustInfo>
</assembly>
"""
        with open("deploy.exe.manifest", "w", encoding="utf-8") as f:
            f.write(manifest)

        # Generate executable using PyInstaller, bundling the source_path
        try:
            # Prepare the --add-data argument for source_path
            if source_is_zip:
                add_data_arg = f"{source_path}{os.pathsep}source_data"
            else:
                add_data_arg = f"{source_path}{os.pathsep}source_data"

            cmd = [
                "pyinstaller",
                "--onefile",
                "--add-data", f"{os.path.dirname(sys.executable)}{os.pathsep}.",
                "--add-data", add_data_arg,
                "--version-file", "version_info.txt",
                "--manifest", "deploy.exe.manifest",
                "deploy.py"
            ]
            debug_log = os.path.join(os.getenv("TEMP"), f"SetupGenerator_Debug_Log_{datetime.now().timestamp()}.log")
            with open(debug_log, "w") as log_file:
                log_file.write(f"Command: {' '.join(cmd)}\n")
                log_file.write(f"CWD: {os.getcwd()}\n")
                subprocess.run(cmd, check=True, stdout=log_file, stderr=log_file, text=True)
            messagebox.showinfo("Success", "Executable generated in dist/ folder.")
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Error", f"Failed to generate executable: {str(e)}")
        finally:
            for file in ["deploy.py", "version_info.txt", "deploy.spec", "deploy.exe.manifest"]:
                if os.path.exists(file):
                    os.remove(file)

if __name__ == "__main__":
    root = tk.Tk()
    app = SetupGenerator(root)
    root.mainloop()