import os
import subprocess
import sys
import shutil
from pathlib import Path

def build_executable():
    print("🚀 Starting build process for Smart Dependency Installer...")
    
    # Имя вашего основного файла (измените если нужно)
    script_name = "auto_env_installer.py"
    app_name = "SmartDependencyInstaller"
    
    # Проверяем существование файла
    if not os.path.exists(script_name):
        print(f"❌ Error: {script_name} not found!")
        return
    
    # Установка PyInstaller если не установлен
    try:
        import PyInstaller
        print("✅ PyInstaller is already installed")
    except ImportError:
        print("📦 Installing PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
    
    # Очистка предыдущих сборок
    print("🧹 Cleaning previous builds...")
    for folder in ['build', 'dist']:
        if os.path.exists(folder):
            shutil.rmtree(folder)
            print(f"   Removed {folder}/")
    
    # Удаление .spec файла если существует
    spec_file = f"{app_name}.spec"
    if os.path.exists(spec_file):
        os.remove(spec_file)
        print(f"   Removed {spec_file}")
    
    # Команда для сборки
    print("🔨 Building executable...")
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",           # Создать один .exe файл
        "--noconsole",         # Без консольного окна (для GUI)
        "--name", app_name,    # Имя исполняемого файла
        "--clean",             # Очистить кеш перед сборкой
        "--add-data", "requirements.txt;.",  # Включить requirements.txt если нужен
        script_name
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Build completed successfully!")
        print(f"📁 Executable file location: dist/{app_name}.exe")
        
        # Показать размер файла
        exe_path = Path("dist") / f"{app_name}.exe"
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"📊 File size: {size_mb:.2f} MB")
        
    except subprocess.CalledProcessError as e:
        print("❌ Build failed!")
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        return False
    
    return True

if __name__ == "__main__":
    build_executable()
    input("\nPress Enter to exit...")