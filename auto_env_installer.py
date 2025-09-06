import os
import subprocess
import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext
import sys
import shutil
import queue
import threading
import tempfile
from pathlib import Path
import ast
import re
import time

class SmartDependencyInstaller:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Smart Dependency Resolver v26.0 - Final")
        self.root.geometry("900x700")
        
        self.ui_queue = queue.Queue()
        self.stop_requested = False
        self.process_active = False
        self.active_process = None
        
        self.setup_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.after(100, self.process_ui_queue)
        
    def setup_ui(self):
        top_frame = tk.Frame(self.root)
        top_frame.pack(pady=10, padx=10, fill=tk.X)
        
        self.select_button = tk.Button(top_frame, text="Выбрать папку и начать", command=self.select_project, bg="#4CAF50", fg="white", font=("Arial", 12, "bold"), padx=10, pady=5)
        self.select_button.pack(side=tk.LEFT, expand=True, fill=tk.X)
        
        self.stop_button = tk.Button(top_frame, text="Остановить", command=self.stop_process, bg="#F44336", fg="white", font=("Arial", 12, "bold"), padx=10, pady=5, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=(5, 0))
        
        progress_frame = tk.Frame(self.root)
        progress_frame.pack(pady=5, padx=10, fill=tk.X)
        
        self.status_label = tk.Label(progress_frame, text="Ожидание выбора проекта...", font=("Arial", 10), anchor="w")
        self.status_label.pack(fill=tk.X)
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='indeterminate')
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        log_frame = tk.Frame(self.root)
        log_frame.pack(pady=5, padx=10, expand=True, fill=tk.BOTH)
        
        log_header_frame = tk.Frame(log_frame)
        log_header_frame.pack(fill=tk.X)
        log_label = tk.Label(log_header_frame, text="Логи выполнения:", font=("Arial", 10, "bold"))
        log_label.pack(side=tk.LEFT, anchor="w")
        
        self.copy_all_button = tk.Button(log_header_frame, text="Копировать все", command=self.copy_all_log_to_clipboard)
        self.copy_all_button.pack(side=tk.RIGHT)
        
        self.copy_selected_button = tk.Button(log_header_frame, text="Копировать выделенное", command=self.copy_selected_log_to_clipboard)
        self.copy_selected_button.pack(side=tk.RIGHT, padx=(0, 5))
        
        self.clear_log_button = tk.Button(log_header_frame, text="Очистить", command=self.clear_log)
        self.clear_log_button.pack(side=tk.RIGHT, padx=(0, 5))
        
        self.log_widget = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, font=("Courier New", 9), bg="#2b2b2b", fg="#d3d3d3")
        self.log_widget.pack(expand=True, fill=tk.BOTH, pady=(5,0))
        self.log_widget.config(state='disabled')
        
    def process_ui_queue(self):
        try:
            while True:
                msg_type, data = self.ui_queue.get_nowait()
                self.log_widget.config(state='normal')
                if msg_type == "log": 
                    self.log_widget.insert(tk.END, data + "\n"); 
                    self.log_widget.see(tk.END)
                elif msg_type == "status": 
                    self.status_label.config(text=data)
                elif msg_type == "progress_start": 
                    self.progress_bar.start(10)
                elif msg_type == "progress_stop": 
                    self.progress_bar.stop()
                elif msg_type == "toggle_controls":
                    self.select_button.config(state=data[0])
                    self.stop_button.config(state=data[1])
                self.log_widget.config(state='disabled')
        except queue.Empty: 
            pass
        finally: 
            self.root.after(100, self.process_ui_queue)
    
    def copy_all_log_to_clipboard(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.log_widget.get("1.0", tk.END))
        self.update_status("Весь лог скопирован в буфер обмена.")
    
    def copy_selected_log_to_clipboard(self):
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.log_widget.get(tk.SEL_FIRST, tk.SEL_LAST))
            self.update_status("Выделенный текст скопирован.")
        except tk.TclError: 
            self.update_status("Нет выделенного текста для копирования.")
    
    def clear_log(self):
        self.log_widget.config(state='normal')
        self.log_widget.delete('1.0', tk.END)
        self.log_widget.config(state='disabled')
    
    def log(self, message): 
        self.ui_queue.put(("log", message))
    
    def update_status(self, text): 
        self.ui_queue.put(("status", text))
    
    def start_progress(self): 
        self.ui_queue.put(("progress_start", None))
    
    def stop_progress(self): 
        self.ui_queue.put(("progress_stop", None))
    
    def toggle_controls(self, select_state, stop_state): 
        self.ui_queue.put(("toggle_controls", (select_state, stop_state)))
    
    def stop_process(self):
        self.log("⚠️  Запрошена остановка процесса...")
        self.stop_requested = True
        if self.active_process:
            try: 
                self.active_process.kill()
            except Exception: 
                pass
    
    def get_system_python(self):
        """Возвращает путь к системному Python, а не к .exe файлу"""
        self.log("🔍 Поиск системного Python...")
        if getattr(sys, 'frozen', False):
            # Если скомпилировано в .exe, ищем Python более надежными способами
            
            # Сначала проверяем, есть ли python.exe в той же директории, что и .exe
            base_dir = os.path.dirname(sys.executable)
            local_python = os.path.join(base_dir, 'python.exe')
            if os.path.exists(local_python):
                self.log(f"✅ Найден локальный Python: {local_python}")
                return local_python
            
            # Затем ищем в системных путях
            try:
                self.log("🔍 Поиск Python в системных путях...")
                result = subprocess.run(['where', 'python'], capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    python_paths = result.stdout.strip().split('\n')
                    for path in python_paths:
                        if 'python.exe' in path.lower() and os.path.exists(path.strip()):
                            self.log(f"✅ Найден Python в PATH: {path.strip()}")
                            return path.strip()
            except Exception as e:
                self.log(f"⚠️  Ошибка при поиске Python в PATH: {e}")
            
            # Если не нашли, пробуем стандартные пути установки
            self.log("🔍 Поиск Python в стандартных местах установки...")
            python_versions = ['312', '311', '310', '39', '38']
            possible_paths = []
            
            for version in python_versions:
                possible_paths.extend([
                    rf"C:\Python{version}\python.exe",
                    rf"C:\Program Files\Python{version}\python.exe",
                    rf"C:\Program Files (x86)\Python{version}\python.exe",
                    rf"C:\Users\{os.getenv('USERNAME')}\AppData\Local\Programs\Python\Python{version}\python.exe"
                ])
            
            for path in possible_paths:
                if os.path.exists(path):
                    self.log(f"✅ Найден Python: {path}")
                    return path
            
            # Если ничего не помогло, возвращаем 'python' и надеемся, что он в PATH
            self.log("⚠️  Не удалось найти системный Python, будет использована команда 'python'")
            return "python"
        else:
            # Если не скомпилировано, используем текущий интерпретатор
            self.log(f"✅ Используется текущий интерпретатор: {sys.executable}")
            return sys.executable
    
    def is_venv_directory(self, path):
        """Проверяет, является ли директория виртуальным окружением"""
        # Проверяем наличие характерных файлов виртуального окружения
        venv_markers = ['pyvenv.cfg', 'Scripts/activate.bat', 'bin/activate']
        
        for marker in venv_markers:
            if os.path.exists(os.path.join(path, marker)):
                return True
        
        # Проверяем по именам директорий
        dir_name = os.path.basename(path).lower()
        if dir_name in {'env', 'venv', '.env', '.venv'}:
            return True
        
        return False
    
    def run_command(self, cmd, cwd=None, timeout=300):
        """Выполняет команду с таймаутом"""
        self.log(f"▶️  Выполняю: {' '.join(cmd)}")
        self.log(f"⏱️  Таймаут: {timeout} секунд")
        
        try:
            start_time = time.time()
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, 
                                    text=True, encoding='utf-8', errors='replace', 
                                    cwd=cwd, 
                                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
            self.active_process = process
            
            while True:
                if self.stop_requested:
                    process.kill()
                    self.log("... Процесс остановлен пользователем.")
                    return -1
                
                # Проверяем таймаут
                if time.time() - start_time > timeout:
                    process.kill()
                    self.log(f"❌ Превышен таймаут ({timeout} секунд)")
                    return -1
                
                # Читаем вывод
                line = process.stdout.readline()
                if line:
                    self.log(line.strip())
                elif process.poll() is not None:
                    break
                
                time.sleep(0.1)  # Небольшая задержка, чтобы не нагружать CPU
            
            return_code = process.wait()
            elapsed_time = time.time() - start_time
            self.log(f"⏱️  Время выполнения: {elapsed_time:.2f} секунд")
            self.log("✅ Успешно." if return_code == 0 else f"❌ Ошибка (код: {return_code}).")
            return return_code
            
        except subprocess.TimeoutExpired:
            self.log(f"❌ Превышен таймаут выполнения команды")
            return -1
        except Exception as e:
            self.log(f"❌ КРИТИЧЕСКАЯ ОШИБКА при выполнении команды: {e}")
            return -1
        finally: 
            self.active_process = None
    
    def prepare_source_for_analysis(self, project_dir, temp_dir):
        self.log(f"📁 Создана временная папка для анализа: {temp_dir}")
        copied_count, skipped_count = 0, 0
        ignore_dirs = {'env', 'venv', '.git', '__pycache__', '.idea', '.vscode'}
        found_files = []
        
        self.log("🔍 Поиск Python файлов в проекте...")
        file_count = 0
        
        for root, dirs, files in os.walk(project_dir):
            # Удаляем из списка директорий те, которые нужно игнорировать
            dirs_to_remove = []
            
            for d in dirs:
                full_path = os.path.join(root, d)
                # Проверяем по списку игнорируемых имен
                if d.lower() in ignore_dirs:
                    dirs_to_remove.append(d)
                    continue
                
                # Проверяем, является ли директория виртуальным окружением
                if self.is_venv_directory(full_path):
                    dirs_to_remove.append(d)
                    self.log(f"🔍 Пропущено виртуальное окружение: {full_path}")
                    continue
            
            # Удаляем ненужные директории из списка для обхода
            for d in dirs_to_remove:
                dirs.remove(d)
            
            for file in files:
                file_count += 1
                if file_count % 50 == 0:  # Логируем прогресс каждые 50 файлов
                    self.log(f"🔍 Проверено файлов: {file_count}")
                
                if file.endswith('.py'): 
                    source_path = Path(root) / file
                    relative_path = source_path.relative_to(project_dir)
                    dest_path = Path(temp_dir) / relative_path
                    found_files.append(str(relative_path))
                    
                    dest_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    try:
                        # Проверяем размер файла
                        file_size = source_path.stat().st_size
                        if file_size > 10 * 1024 * 1024:  # Если файл больше 10MB
                            self.log(f"⚠️  Файл слишком большой ({file_size/1024/1024:.2f}MB): {relative_path}")
                            skipped_count += 1
                            continue
                        
                        with open(source_path, 'r', encoding='utf-8') as f:
                            source_code = f.read()
                        ast.parse(source_code)
                        shutil.copy2(source_path, dest_path)
                        copied_count += 1
                        self.log(f"📄 Скопирован файл: {relative_path} ({file_size/1024:.2f}KB)")
                        
                    except (SyntaxError, UnicodeDecodeError) as e:
                        self.log(f"⚠️  Пропускаю файл: {relative_path} | Причина: {e}")
                        skipped_count += 1
                    except Exception as e:
                        self.log(f"⚠️  Пропускаю файл: {relative_path} | Неизвестная ошибка: {e}")
                        skipped_count += 1
        
        self.log(f"🔍 Всего проверено файлов: {file_count}")
        self.log(f"🔍 Найдено Python файлов: {len(found_files)}")
        self.log(f"Анализ синтаксиса завершен. Скопировано: {copied_count}, пропущено: {skipped_count}.")
        return copied_count > 0, found_files
    
    def analyze_with_pipreqsnb(self, python_exe, analysis_dir, requirements_path):
        self.update_status("Анализ зависимостей с помощью pipreqsnb...")
        self.log("🔧 Запускаю pipreqsnb из виртуального окружения...")
        
        pipreqs_cmd = [
            python_exe, '-m', 'pipreqsnb.pipreqsnb',
            '--force',
            '--savepath', requirements_path,
            analysis_dir
        ]
        
        # Запускаем команду и сохраняем вывод
        self.log(f"🔧 Команда: {' '.join(pipreqs_cmd)}")
        
        try:
            start_time = time.time()
            process = subprocess.Popen(pipreqs_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, 
                                    text=True, encoding='utf-8', errors='replace')
            
            while True:
                if self.stop_requested:
                    process.kill()
                    self.log("... Процесс остановлен пользователем.")
                    return False
                
                # Проверяем таймаут (5 минут)
                if time.time() - start_time > 300:
                    process.kill()
                    self.log("❌ Превышен таймаут выполнения pipreqsnb (5 минут)")
                    return False
                
                line = process.stdout.readline()
                if line:
                    self.log(f"   {line.strip()}")
                elif process.poll() is not None:
                    break
                
                time.sleep(0.1)
            
            return_code = process.wait()
            elapsed_time = time.time() - start_time
            self.log(f"⏱️  Время выполнения pipreqsnb: {elapsed_time:.2f} секунд")
            
            # Проверяем, создался ли файл
            if os.path.exists(requirements_path):
                self.log("✅ Файл requirements.txt создан")
                try:
                    with open(requirements_path, 'r', encoding='utf-8') as f:
                        content = f.read().strip()
                        if content:
                            self.log(f"📋 Содержимое requirements.txt:")
                            self.log(content)
                        else:
                            self.log("⚠️ Файл requirements.txt пустой")
                    return True
                except Exception as e:
                    self.log(f"❌ Ошибка при чтении requirements.txt: {e}")
                    return False
            else:
                self.log("❌ Файл requirements.txt не создан")
                self.log(f"📊 Код возврата: {return_code}")
                return False
                
        except Exception as e:
            self.log(f"❌ Ошибка при запуске pipreqsnb: {e}")
            return False
    
    def create_requirements_manually(self, project_dir, requirements_path):
        """Создает requirements.txt вручную на основе анализа файлов"""
        self.log("📝 Создаю requirements.txt вручную...")
        
        # Словарь для хранения найденных зависимостей
        dependencies = set()
        
        # Расширенный список популярных библиотек для поиска
        common_libs = [
            'PySide6', 'PyQt6', 'PyQt5', 'tkinter', 'numpy', 'pandas', 
            'matplotlib', 'requests', 'flask', 'django', 'scipy',
            'sklearn', 'tensorflow', 'torch', 'opencv-python', 'PIL',
            'beautifulsoup4', 'selenium', 'pytest', 'sqlalchemy'
        ]
        
        # Ищем зависимости в файлах проекта
        file_count = 0
        for root, dirs, files in os.walk(project_dir):
            # Пропускаем виртуальные окружения и другие ненужные директории
            dirs[:] = [d for d in dirs if not self.is_venv_directory(os.path.join(root, d)) 
                      and d.lower() not in {'__pycache__', '.git', '.idea', '.vscode'}]
            
            for file in files:
                file_count += 1
                if file_count % 50 == 0:
                    self.log(f"🔍 Проанализировано файлов: {file_count}")
                
                if file.endswith('.py'):
                    file_path = Path(root) / file
                    try:
                        # Проверяем размер файла
                        file_size = file_path.stat().st_size
                        if file_size > 5 * 1024 * 1024:  # Если файл больше 5MB
                            self.log(f"⚠️  Файл слишком большой для анализа: {file}")
                            continue
                        
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            
                            # Ищем импорты
                            for lib in common_libs:
                                if lib in content:
                                    dependencies.add(lib)
                                    self.log(f"✅ Найдена зависимость: {lib} в файле: {file}")
                            
                            # Дополнительный анализ импортов через AST
                            try:
                                tree = ast.parse(content)
                                for node in ast.walk(tree):
                                    if isinstance(node, ast.Import):
                                        for alias in node.names:
                                            dependencies.add(alias.name.split('.')[0])
                                    elif isinstance(node, ast.ImportFrom):
                                        if node.module:
                                            dependencies.add(node.module.split('.')[0])
                            except SyntaxError:
                                pass
                                
                    except Exception as e:
                        self.log(f"⚠️  Ошибка при чтении файла {file}: {e}")
        
        # Удаляем стандартные библиотеки Python
        std_libs = {'os', 'sys', 'json', 'datetime', 'math', 'random', 're', 'subprocess', 
                    'threading', 'multiprocessing', 'argparse', 'logging', 'unittest', 
                    'tkinter', 'sqlite3', 'xml', 'csv', 'collections', 'itertools',
                    'functools', 'operator', 'pathlib', 'tempfile', 'shutil', 'ast'}
        
        dependencies = {dep for dep in dependencies if dep not in std_libs}
        
        if dependencies:
            with open(requirements_path, 'w', encoding='utf-8') as f:
                for dep in sorted(dependencies):
                    f.write(f"{dep}\n")
            self.log(f"✅ Создан requirements.txt с зависимостями: {', '.join(dependencies)}")
            return True
        else:
            self.log("❌ Не найдено внешних зависимостей в проекте")
            return False
    
    def clean_requirements_file(self, requirements_path):
        self.log(f"🧹 Очистка файла {requirements_path} от дубликатов и версий...")
        try:
            if not os.path.exists(requirements_path):
                self.log("Файл не найден, очистка не требуется.")
                return False
            with open(requirements_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            packages = set()
            for line in lines:
                line = line.strip()
                if not line or line.startswith('#'): 
                    continue
                package_name = line.split('==')[0].split('>=')[0].split('<=')[0].split('~=')[0].split('[')[0].strip()
                if package_name:
                    packages.add(package_name)
            
            with open(requirements_path, 'w', encoding='utf-8') as f:
                for pkg in sorted(list(packages)):
                    f.write(f"{pkg}\n")
            
            self.log("✅ Файл успешно очищен.")
            return True
        except Exception as e:
            self.log(f"❌ Ошибка при очистке файла: {e}")
            return False
    
    def select_project(self):
        project_dir = filedialog.askdirectory(title="Выберите папку с проектом")
        if not project_dir: 
            return
        self.stop_requested = False
        self.process_active = True
        self.toggle_controls(tk.DISABLED, tk.NORMAL)
        self.start_progress()
        self.clear_log()
        threading.Thread(target=self.process_project, args=(project_dir,), daemon=True).start()
    
    def process_project(self, project_dir):
        try:
            self.log(f"🚀 Начинаю обработку проекта: {project_dir}")
            venv_path = os.path.join(project_dir, 'env')
            
            # Проверяем и удаляем существующее окружение
            if os.path.exists(venv_path):
                self.log("⚠️  Папка 'env' существует, удаляю...")
                try:
                    shutil.rmtree(venv_path)
                    self.log("✅ Существующее окружение удалено")
                except Exception as e:
                    self.log(f"❌ Ошибка при удалении существующего окружения: {e}")
                    return self.handle_error("Не удалось удалить существующее виртуальное окружение.")
            
            if self.stop_requested: 
                return self.handle_error("Операция прервана пользователем.")
            
            # Получаем системный Python для создания окружения
            system_python = self.get_system_python()
            
            # Проверяем доступность Python
            try:
                self.log("🔍 Проверка доступности Python...")
                result = subprocess.run([system_python, '--version'], capture_output=True, text=True, timeout=10)
                if result.returncode != 0:
                    self.log(f"❌ Не удалось запустить Python: {result.stderr}")
                    return self.handle_error("Системный Python недоступен.")
                self.log(f"🐍 Версия Python: {result.stdout.strip()}")
            except Exception as e:
                self.log(f"❌ Ошибка при проверке Python: {e}")
                return self.handle_error("Не удалось проверить системный Python.")
            
            self.update_status("Шаг 1/7: Создание виртуального окружения...")
            if self.run_command([system_python, '-m', 'venv', venv_path], timeout=120) != 0:
                return self.handle_error("Ошибка при создании виртуального окружения.")
            
            python_exe = os.path.join(venv_path, 'Scripts', 'python.exe') if sys.platform == 'win32' else os.path.join(venv_path, 'bin', 'python')
            self.log(f"🐍 Путь к Python в виртуальном окружении: {python_exe}")
            
            if self.stop_requested: 
                return self.handle_error("Операция прервана пользователем.")
            
            self.update_status("Шаг 2/7: Установка pipreqsnb в виртуальное окружение...")
            if self.run_command([python_exe, '-m', 'pip', 'install', '--upgrade', 'pipreqsnb'], timeout=180) != 0:
                return self.handle_error("Ошибка при установке pipreqsnb.")
            
            # Проверяем установку pipreqsnb
            if self.stop_requested: 
                return self.handle_error("Операция прервана пользователем.")
            
            self.update_status("Шаг 2/7: Проверка установки pipreqsnb...")
            check_cmd = [python_exe, '-c', 'import pipreqsnb; print("pipreqsnb успешно установлен")']
            if self.run_command(check_cmd, timeout=30) != 0:
                self.log("⚠️  Не удалось проверить установку pipreqsnb, но продолжаем...")
            
            with tempfile.TemporaryDirectory() as temp_dir:
                if self.stop_requested: 
                    return self.handle_error("Операция прервана пользователем.")
                
                self.update_status("Шаг 3/7: Проверка синтаксиса и подготовка файлов...")
                self.log(f"📁 Временная директория для анализа: {temp_dir}")
                
                analysis_result = self.prepare_source_for_analysis(project_dir, temp_dir)
                copied_success, found_files = analysis_result
                
                if not copied_success:
                    self.log("INFO: Не найдено корректных Python файлов для анализа.")
                
                if self.stop_requested: 
                    return self.handle_error("Операция прервана пользователем.")
                
                self.update_status("Шаг 4/7: Анализ зависимостей...")
                requirements_path = os.path.join(project_dir, 'requirements.txt')
                
                # Пробуем pipreqsnb
                pipreqs_success = self.analyze_with_pipreqsnb(python_exe, temp_dir, requirements_path)
                
                # Если pipreqsnb не смог создать requirements.txt или он пустой, создаем вручную
                if not pipreqs_success or not os.path.exists(requirements_path) or os.path.getsize(requirements_path) == 0:
                    self.log("⚠️ Pipreqsnb не смог создать requirements.txt, создаю вручную...")
                    self.create_requirements_manually(project_dir, requirements_path)
            
            if self.stop_requested: 
                return self.handle_error("Операция прервана пользователем.")
            
            self.update_status("Шаг 5/7: Очистка файла зависимостей...")
            self.clean_requirements_file(requirements_path)
            
            if self.stop_requested: 
                return self.handle_error("Операция прервана пользователем.")
            
            self.update_status("Шаг 6/7: Обновление pip в виртуальном окружении...")
            self.run_command([python_exe, '-m', 'pip', 'install', '--upgrade', 'pip'], timeout=120)
            
            if self.stop_requested: 
                return self.handle_error("Операция прервана пользователем.")
            
            self.update_status("Шаг 7/7: Установка зависимостей...")
            if os.path.exists(requirements_path) and os.path.getsize(requirements_path) > 0:
                # Показываем содержимое requirements.txt для отладки
                try:
                    with open(requirements_path, 'r', encoding='utf-8') as f:
                        content = f.read().strip()
                        if content:
                            self.log(f"📋 Содержимое requirements.txt:\n{content}")
                except Exception as e:
                    self.log(f"❌ Ошибка при чтении requirements.txt: {e}")
                
                if self.run_command([python_exe, '-m', 'pip', 'install', '-r', requirements_path], timeout=600) == 0:
                    self.update_status("Готово! Все операции успешно завершены.")
                    self.log("\n🎉 ВСЁ ГОТОВО! Процесс успешно завершен.")
                else: 
                    self.handle_error("Ошибка при установке зависимостей.")
            else:
                self.update_status("Готово! Внешние зависимости не найдены.")
                self.log("\n🎉 ВСЁ ГОТОВО! Внешние зависимости для установки не найдены.")
                
        except Exception as e: 
            self.log(f"❌ НЕОБРАБОТАННАЯ ОШИБКА: {e}")
            import traceback
            self.log(f"📊 Traceback:\n{traceback.format_exc()}")
            self.handle_error(f"Необработанная ошибка: {e}")
        finally:
            self.process_active = False
            self.stop_progress()
            self.toggle_controls(tk.NORMAL, tk.DISABLED)
            self.log("🏁 Процесс завершен")
    
    def handle_error(self, message):
        if not self.stop_requested:
            self.update_status(f"❌ Ошибка: {message}")
            self.log(f"\n❌ Процесс прерван. {message}")
    
    def on_closing(self):
        if self.process_active: 
            self.stop_process()
        self.root.destroy()
    
    def run(self): 
        self.root.mainloop()

if __name__ == "__main__":
    app = SmartDependencyInstaller()
    app.run()