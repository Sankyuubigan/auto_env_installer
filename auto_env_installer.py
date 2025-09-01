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
import ast # Модуль для проверки синтаксиса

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
                if msg_type == "log": self.log_widget.insert(tk.END, data + "\n"); self.log_widget.see(tk.END)
                elif msg_type == "status": self.status_label.config(text=data)
                elif msg_type == "progress_start": self.progress_bar.start(10)
                elif msg_type == "progress_stop": self.progress_bar.stop()
                elif msg_type == "toggle_controls":
                    self.select_button.config(state=data[0])
                    self.stop_button.config(state=data[1])
                self.log_widget.config(state='disabled')
        except queue.Empty: pass
        finally: self.root.after(100, self.process_ui_queue)

    def copy_all_log_to_clipboard(self):
        self.root.clipboard_clear(); self.root.clipboard_append(self.log_widget.get("1.0", tk.END))
        self.update_status("Весь лог скопирован в буфер обмена.")
    
    def copy_selected_log_to_clipboard(self):
        try:
            self.root.clipboard_clear(); self.root.clipboard_append(self.log_widget.get(tk.SEL_FIRST, tk.SEL_LAST))
            self.update_status("Выделенный текст скопирован.")
        except tk.TclError: self.update_status("Нет выделенного текста для копирования.")

    def clear_log(self):
        self.log_widget.config(state='normal'); self.log_widget.delete('1.0', tk.END); self.log_widget.config(state='disabled')

    def log(self, message): self.ui_queue.put(("log", message))
    def update_status(self, text): self.ui_queue.put(("status", text))
    def start_progress(self): self.ui_queue.put(("progress_start", None))
    def stop_progress(self): self.ui_queue.put(("progress_stop", None))
    def toggle_controls(self, select_state, stop_state): self.ui_queue.put(("toggle_controls", (select_state, stop_state)))

    def stop_process(self):
        self.log("⚠️  Запрошена остановка процесса..."); self.stop_requested = True
        if self.active_process:
            try: self.active_process.kill()
            except Exception: pass

    def run_command(self, cmd, cwd=None):
        self.log(f"▶️  Выполняю: {' '.join(cmd)}")
        try:
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', cwd=cwd, creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
            self.active_process = process
            for line in iter(process.stdout.readline, ''):
                if self.stop_requested:
                    process.kill(); self.log("... Процесс остановлен пользователем."); return -1
                self.log(line.strip())
            return_code = process.wait()
            self.log("✅ Успешно." if return_code == 0 else f"❌ Ошибка (код: {return_code}).")
            return return_code
        except Exception as e:
            self.log(f"❌ КРИТИЧЕСКАЯ ОШИБКА при выполнении команды: {e}"); return -1
        finally: self.active_process = None

    def prepare_source_for_analysis(self, project_dir, temp_dir):
        self.log(f"Создана временная папка для анализа: {temp_dir}")
        copied_count, skipped_count = 0, 0
        ignore_dirs = {'env', 'venv', '.git', '__pycache__', '.idea'}
        
        for root, dirs, files in os.walk(project_dir):
            dirs[:] = [d for d in dirs if d not in ignore_dirs]
            
            for file in files:
                if not file.endswith('.py'): continue

                source_path = Path(root) / file
                relative_path = source_path.relative_to(project_dir)
                dest_path = Path(temp_dir) / relative_path
                
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                
                try:
                    with open(source_path, 'r', encoding='utf-8') as f:
                        source_code = f.read()
                    ast.parse(source_code)
                    shutil.copy2(source_path, dest_path)
                    copied_count += 1
                except (SyntaxError, UnicodeDecodeError) as e:
                    self.log(f"⚠️  Пропускаю файл: {relative_path} | Причина: {e}")
                    skipped_count += 1
                except Exception as e:
                    self.log(f"⚠️  Пропускаю файл: {relative_path} | Неизвестная ошибка: {e}")
                    skipped_count += 1

        self.log(f"Анализ синтаксиса завершен. Скопировано: {copied_count}, пропущено: {skipped_count}.")
        return copied_count > 0

    def analyze_with_pipreqs(self, python_exe, analysis_dir, requirements_path):
        self.update_status("Анализ зависимостей с помощью pipreqsnb...")
        self.log("Запускаю pipreqsnb из виртуального окружения...")
        
        pipreqs_cmd = [
            python_exe, '-m', 'pipreqsnb.pipreqsnb',
            '--force',
            '--savepath', requirements_path,
            analysis_dir
        ]
        
        if self.run_command(pipreqs_cmd) == 0:
            self.log("✅ Анализ с pipreqsnb завершен успешно.")
            return True
        else:
            self.log("❌ Pipreqsnb завершился с ошибкой или был остановлен.")
            return False

    # --- НОВАЯ ФУНКЦИЯ ДЛЯ ОЧИСТКИ REQS ---
    def clean_requirements_file(self, requirements_path):
        self.log(f"Очистка файла {requirements_path} от дубликатов и версий...")
        try:
            if not os.path.exists(requirements_path):
                self.log("Файл не найден, очистка не требуется."); return

            with open(requirements_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            packages = set()
            for line in lines:
                line = line.strip()
                if not line or line.startswith('#'): continue
                # Отбрасываем все, что после '==', '>=', '<=', '~=', '['
                package_name = line.split('==')[0].split('>=')[0].split('<=')[0].split('~=')[0].split('[')[0].strip()
                if package_name:
                    packages.add(package_name)
            
            with open(requirements_path, 'w', encoding='utf-8') as f:
                for pkg in sorted(list(packages)):
                    f.write(f"{pkg}\n")
            
            self.log("✅ Файл успешно очищен.")
        except Exception as e:
            self.log(f"❌ Ошибка при очистке файла: {e}")

    def select_project(self):
        project_dir = filedialog.askdirectory(title="Выберите папку с проектом")
        if not project_dir: return
        self.stop_requested = False; self.process_active = True
        self.toggle_controls(tk.DISABLED, tk.NORMAL)
        self.start_progress(); self.clear_log()
        threading.Thread(target=self.process_project, args=(project_dir,), daemon=True).start()
    
    def process_project(self, project_dir):
        try:
            self.log(f"🚀 Начинаю обработку проекта: {project_dir}")
            venv_path = os.path.join(project_dir, 'env')
            if os.path.exists(venv_path):
                self.log("⚠️  Папка 'env' существует, удаляю..."); shutil.rmtree(venv_path)
            
            if self.stop_requested: return self.handle_error("Операция прервана пользователем.")
            self.update_status("Шаг 1/7: Создание виртуального окружения...")
            if self.run_command([sys.executable, '-m', 'venv', venv_path]) != 0:
                return self.handle_error("Ошибка при создании виртуального окружения.")
            
            python_exe = os.path.join(venv_path, 'Scripts', 'python.exe') if sys.platform == 'win32' else os.path.join(venv_path, 'bin', 'python')
            
            if self.stop_requested: return self.handle_error("Операция прервана пользователем.")
            self.update_status("Шаг 2/7: Установка pipreqsnb в виртуальное окружение...")
            if self.run_command([python_exe, '-m', 'pip', 'install', '--upgrade', 'pipreqsnb']) != 0:
                return self.handle_error("Ошибка при установке pipreqsnb.")

            with tempfile.TemporaryDirectory() as temp_dir:
                if self.stop_requested: return self.handle_error("Операция прервана пользователем.")
                self.update_status("Шаг 3/7: Проверка синтаксиса и подготовка файлов...")
                if not self.prepare_source_for_analysis(project_dir, temp_dir):
                    self.log("INFO: Не найдено корректных Python файлов для анализа.")
                
                if self.stop_requested: return self.handle_error("Операция прервана пользователем.")
                self.update_status("Шаг 4/7: Анализ зависимостей...")
                requirements_path = os.path.join(project_dir, 'requirements.txt')
                
                if not self.analyze_with_pipreqs(python_exe, temp_dir, requirements_path):
                    return self.handle_error("Анализ с pipreqsnb не удался.")
            
            # --- НОВЫЙ ШАГ: ОЧИСТКА ФАЙЛА ---
            if self.stop_requested: return self.handle_error("Операция прервана пользователем.")
            self.update_status("Шаг 5/7: Очистка файла зависимостей...")
            self.clean_requirements_file(requirements_path)

            if self.stop_requested: return self.handle_error("Операция прервана пользователем.")
            self.update_status("Шаг 6/7: Обновление pip в виртуальном окружении...")
            self.run_command([python_exe, '-m', 'pip', 'install', '--upgrade', 'pip'])

            if self.stop_requested: return self.handle_error("Операция прервана пользователем.")
            self.update_status("Шаг 7/7: Установка зависимостей...")
            if os.path.exists(requirements_path) and os.path.getsize(requirements_path) > 0:
                if self.run_command([python_exe, '-m', 'pip', 'install', '-r', requirements_path]) == 0:
                    self.update_status("Готово! Все операции успешно завершены.")
                    self.log("\n🎉 ВСЁ ГОТОВО! Процесс успешно завершен.")
                else: self.handle_error("Ошибка при установке зависимостей.")
            else:
                self.update_status("Готово! Внешние зависимости не найдены.")
                self.log("\n🎉 ВСЁ ГОТОВО! Внешние зависимости для установки не найдены.")

        except Exception as e: self.handle_error(f"Необработанная ошибка: {e}")
        finally:
            self.process_active = False; self.stop_progress(); self.toggle_controls(tk.NORMAL, tk.DISABLED)
    
    def handle_error(self, message):
        if not self.stop_requested:
            self.update_status(f"❌ Ошибка: {message}"); self.log(f"\n❌ Процесс прерван. {message}")
    
    def on_closing(self):
        if self.process_active: self.stop_process()
        self.root.destroy()

    def run(self): self.root.mainloop()

if __name__ == "__main__":
    app = SmartDependencyInstaller()
    app.run()