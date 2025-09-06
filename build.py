import os
import subprocess
import sys
import shutil
from pathlib import Path

def remove_enum34():
    try:
        print("🔍 Checking for enum34 package...")
        result = subprocess.run([sys.executable, "-m", "pip", "show", "enum34"], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print("⚠️ Found enum34 package - removing it...")
            subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "enum34"], check=True)
            print("✅ enum34 removed successfully")
            return True
        else:
            print("✅ enum34 package not found")
            return False
    except subprocess.CalledProcessError as e:
        print(f"❌ Error removing enum34: {e}")
        return False

def build_executable():
    print("🚀 Starting build process for Auto Environment Installer...")
    
    script_name = "auto_env_installer.py"
    app_name = "AutoEnvInstaller"
    
    if not os.path.exists(script_name):
        print(f"❌ Error: {script_name} not found!")
        return False
    
    remove_enum34()
    
    # Установка необходимых пакетов
    print("📦 Installing required packages...")
    subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pyinstaller", "pipreqsnb"], check=True)
    
    # Очистка
    print("🧹 Cleaning previous builds...")
    for folder in ['build', 'dist']:
        if os.path.exists(folder):
            shutil.rmtree(folder)
            print(f"   Removed {folder}/")
    
    spec_file = f"{app_name}.spec"
    if os.path.exists(spec_file):
        os.remove(spec_file)
        print(f"   Removed {spec_file}")
    
    print("🔨 Building executable...")
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--noconsole",
        "--name", app_name,
        "--clean",
        # Важные скрытые импорты
        "--hidden-import", "pipreqsnb",
        "--hidden-import", "pipreqsnb.pipreqsnb",
        "--hidden-import", "tkinter",
        "--hidden-import", "tkinter.filedialog",
        "--hidden-import", "tkinter.ttk",
        "--hidden-import", "tkinter.scrolledtext",
        "--hidden-import", "pathlib",
        "--hidden-import", "ast",
        "--hidden-import", "queue",
        "--hidden-import", "threading",
        "--hidden-import", "tempfile",
        "--hidden-import", "shutil",
        "--hidden-import", "subprocess",
        # Добавляем модуль venv
        "--hidden-import", "venv",
        # Добавляем все модули для работы с путями
        "--hidden-import", "ntpath",  # для Windows
        "--hidden-import", "posixpath",  # для Unix
        # Добавляем модули для работы с процессами
        "--hidden-import", "win32api",  # для Windows
        "--hidden-import", "win32con",
        "--hidden-import", "win32process",
        script_name
    ]
    
    try:
        print(f"Running command: {' '.join(cmd)}")
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Build completed successfully!")
        print(f"📁 Executable file location: dist/{app_name}.exe")
        
        exe_path = Path("dist") / f"{app_name}.exe"
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"📊 File size: {size_mb:.2f} MB")
        
        return True
        
    except subprocess.CalledProcessError as e:
        print("❌ Build failed!")
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        return False

if __name__ == "__main__":
    success = build_executable()
    if success:
        print("\n🎉 Build successful! You can find your .exe file in the 'dist' folder.")
        print("\n💡 Important: The .exe will now work correctly on systems with Python installed.")
        print("   It will use the system Python to create virtual environments.")
    else:
        print("\n💥 Build failed. Please check the error messages above.")
    
    input("\nPress Enter to exit...")