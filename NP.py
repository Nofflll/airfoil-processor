import numpy as np
from scipy.interpolate import interp1d
import os
import threading
from tkinter import Tk, filedialog, messagebox, scrolledtext, StringVar, Label, Entry, Button, END, Frame, BOTH, LEFT, X, TOP, Radiobutton, RIGHT
import matplotlib.pyplot as plt

# Словарь переводов
TRANSLATIONS = {
    'RU': {
        'title': "Обработка профилей крыла",
        'input_dir': "Входная папка:",
        'output_dir': "Выходная папка:",
        'browse': "Обзор...",
        'start': "ЗАПУСТИТЬ ОБРАБОТКУ",
        'visualize': "ВИЗУАЛИЗАЦИЯ РЕЗУЛЬТАТА",
        'log_label': "Лог работы:",
        'error': "Ошибка",
        'select_folders': "Выберите обе папки!",
        'no_files': "Файлы .dat не найдены!",
        'processing': "Обработка: ",
        'done': "\n--- ГОТОВО! Обработано файлов: ",
        'success': "Успех",
        'crit_error': "КРИТИЧЕСКАЯ ОШИБКА: ",
        'viz_title': "Выберите файл профиля для просмотра",
        'dat_files': "DAT файлы",
        'all_files': "Все файлы",
        'viz_error_cols': "Файл должен содержать как минимум два столбца (X, Y)",
        'viz_plot_title': "Визуализация: ",
        'profile': "Профиль",
        'save_error': "Ошибка сохранения: "
    },
    'EN': {
        'title': "Airfoil Processor",
        'input_dir': "Input folder:",
        'output_dir': "Output folder:",
        'browse': "Browse...",
        'start': "START PROCESSING",
        'visualize': "VISUALIZE RESULT",
        'log_label': "Log:",
        'error': "Error",
        'select_folders': "Please select both folders!",
        'no_files': ".dat files not found!",
        'processing': "Processing: ",
        'done': "\n--- DONE! Files processed: ",
        'success': "Success",
        'crit_error': "CRITICAL ERROR: ",
        'viz_title': "Select a profile file to view",
        'dat_files': "DAT files",
        'all_files': "All files",
        'viz_error_cols': "File must contain at least two columns (X, Y)",
        'viz_plot_title': "Visualization: ",
        'profile': "Profile",
        'save_error': "Save error: "
    }
}

def load_airfoil_from_file(filepath):
    """
    Загружает координаты профиля крыла из файла .dat.
    """
    try:
        data = np.loadtxt(filepath)
        points = data[:, :2]
        return points
    except Exception as e:
        return None

def add_chord_to_plot_with_colored_edges(points, title="Профиль крыла", chord_color='green', leading_color='red', trailing_color='blue', is_initial=False):
    """
    Заглушка для визуализации (графики отключены для стабильности GUI, 
    но логику можно вернуть при необходимости).
    """
    pass

def normalize_airfoil(points):
    """
    Нормализует профиль крыла так, чтобы:
    1. Минимальное значение x стало 0.
    2. Длина хорды стала равна 1.
    """
    min_x = np.min(points[:, 0])
    shifted_points = points - [min_x, 0]
    chord_length = np.max(shifted_points[:, 0])
    if chord_length == 0: return shifted_points
    normalized_points = shifted_points / chord_length
    return normalized_points

def align_airfoil_to_chord_and_trailing_edge(points, step_angle=0.1, tolerance=1e-6):
    """
    Выравнивает профиль по хорде.
    """
    trailing_edge = points[np.argmax(points[:, 0])]
    initial_translation = -trailing_edge
    shifted_points = points + initial_translation

    total_rotation_angle = 0.0
    iteration = 0
    while iteration < 100: # Ограничение итераций
        trailing_edge = shifted_points[np.argmax(shifted_points[:, 0])]
        leading_edge = shifted_points[np.argmin(shifted_points[:, 0])]

        dx = trailing_edge[0] - leading_edge[0]
        dy = trailing_edge[1] - leading_edge[1]
        angle = np.arctan2(dy, dx)

        if abs(angle) < tolerance:
            break

        angle_step = -angle
        rotation_matrix = np.array([
            [np.cos(angle_step), -np.sin(angle_step)],
            [np.sin(angle_step), np.cos(angle_step)]
        ])
        shifted_points = np.dot(shifted_points, rotation_matrix.T)

        total_rotation_angle += angle_step
        iteration += 1

    final_translation = np.array([1, 0])
    shifted_points += final_translation

    return shifted_points, np.degrees(total_rotation_angle)

def interpolate_airfoil(points, num_points):
    """
    Интерполирует профиль крыла.
    """
    x = points[:, 0]
    y = points[:, 1]
    
    # Удаление дубликатов для корректной интерполяции
    _, unique_indices = np.unique(np.linspace(0, 1, len(points)), return_index=True)
    t = np.linspace(0, 1, len(points))
    
    interp_x = interp1d(t, x, kind='linear', bounds_error=False, fill_value="extrapolate")
    interp_y = interp1d(t, y, kind='linear', bounds_error=False, fill_value="extrapolate")
    t_new = np.linspace(0, 1, num_points)
    x_new = interp_x(t_new)
    y_new = interp_y(t_new)
    return np.column_stack((x_new, y_new))

def save_to_dat_file_with_percentage(points, output_filepath, chord_length, fi_angle, z_value, log_callback=None):
    """
    Сохраняет результат с прогрессивным распределением точек.
    """
    try:
        chord_length_total = np.max(points[:, 0]) - np.min(points[:, 0])
        upper_points = points[points[:, 1] >= 0]
        lower_points = points[points[:, 1] < 0]
        upper_points = upper_points[np.argsort(-upper_points[:, 0])]
        lower_points = lower_points[np.argsort(lower_points[:, 0])]

        def sample_points(cross_section, start_percent, end_percent, step_percent):
            sampled = []
            if len(cross_section) == 0: return np.array([])
            # Определяем направление шага
            step = step_percent if end_percent > start_percent else -step_percent
            percent_range = np.arange(start_percent, end_percent + (step/100), step)
            for percent in percent_range:
                target_distance = percent / 100 * chord_length_total
                distances = np.abs(cross_section[:, 0] - target_distance)
                closest_index = np.argmin(distances)
                sampled.append(cross_section[closest_index])
            return np.array(sampled)

        # Шаги для верхней (от 100 до 0)
        percentage_steps_upper = [(100.0, 95.0, 1.0), (95.0, 10.0, 5.0), (10.0, 7.5, 2.5), (7.5, 5.0, 1.5), (5.0, 1.75, 0.75), (1.75, 1.25, 0.5), (1.25, 0.25, 0.25), (0.25, 0.0, 0.05)]
        # Шаги для нижней (от 0 до 100)
        percentage_steps_lower = [(0.0, 0.25, 0.05), (0.25, 1.25, 0.25), (1.25, 1.75, 0.5), (1.75, 5.0, 0.75), (5.0, 7.5, 1.5), (7.5, 10.0, 2.5), (10.0, 95.0, 5.0), (95.0, 100.0, 1.0)]

        final_points_list = []
        for s, e, st in percentage_steps_upper:
            pts = sample_points(upper_points, s, e, st)
            if pts.size > 0: final_points_list.extend(pts)
        
        final_points_list.append([0.0, 0.0]) # Носок

        for s, e, st in percentage_steps_lower:
            pts = sample_points(lower_points, s, e, st)
            if pts.size > 0: final_points_list.extend(pts)
        
        final_points_list.append([1.0, 0.0]) # Хвостик

        final_points = np.array(final_points_list)
        header = f"z: {z_value if z_value is not None else 'N/A'} mm, b: {chord_length:.3f} mm, fi: {fi_angle:.3f} deg"
        np.savetxt(output_filepath, final_points, fmt="%.6f", header=header, comments="")
        return True
    except Exception as e:
        if log_callback: log_callback(f"Ошибка сохранения: {e}")
        return False

class AirfoilGUI:
    def __init__(self, root):
        self.root = root
        self.current_lang = 'RU' # Язык по умолчанию
        
        # Переменные путей
        self.input_dir = StringVar()
        self.output_dir = StringVar()

        # Основной контейнер
        self.main_frame = Frame(root, padx=10, pady=10)
        self.main_frame.pack(fill=BOTH, expand=True)

        # Переключатель языка
        self.lang_frame = Frame(self.main_frame)
        self.lang_frame.pack(fill=X)
        self.lang_var = StringVar(value='RU')
        Radiobutton(self.lang_frame, text="RU", variable=self.lang_var, value='RU', command=self.change_language).pack(side=RIGHT)
        Radiobutton(self.lang_frame, text="EN", variable=self.lang_var, value='EN', command=self.change_language).pack(side=RIGHT)

        # Создаем элементы интерфейса
        self.setup_ui()
        self.update_ui_text()

    def setup_ui(self):
        # Поля выбора папок
        self.input_row = Frame(self.main_frame, pady=5)
        self.input_row.pack(fill=X)
        self.lbl_input = Label(self.input_row, width=15, anchor="w")
        self.lbl_input.pack(side=LEFT)
        self.ent_input = Entry(self.input_row, textvariable=self.input_dir)
        self.ent_input.pack(side=LEFT, fill=X, expand=True, padx=5)
        self.btn_browse_in = Button(self.input_row, command=lambda: self.browse_dir(self.input_dir))
        self.btn_browse_in.pack(side=LEFT)

        self.output_row = Frame(self.main_frame, pady=5)
        self.output_row.pack(fill=X)
        self.lbl_output = Label(self.output_row, width=15, anchor="w")
        self.lbl_output.pack(side=LEFT)
        self.ent_output = Entry(self.output_row, textvariable=self.output_dir)
        self.ent_output.pack(side=LEFT, fill=X, expand=True, padx=5)
        self.btn_browse_out = Button(self.output_row, command=lambda: self.browse_dir(self.output_dir))
        self.btn_browse_out.pack(side=LEFT)

        # Кнопки
        self.btn_frame = Frame(self.main_frame)
        self.btn_frame.pack(fill=X, pady=5)

        self.start_btn = Button(self.btn_frame, command=self.start_processing, bg="#4CAF50", fg="white", font=("Arial", 10, "bold"), pady=10)
        self.start_btn.pack(side=LEFT, fill=X, expand=True, padx=(0, 5))

        self.view_btn = Button(self.btn_frame, command=self.visualize_result, bg="#2196F3", fg="white", font=("Arial", 10, "bold"), pady=10)
        self.view_btn.pack(side=LEFT, fill=X, expand=True)

        # Лог
        self.lbl_log = Label(self.main_frame)
        self.lbl_log.pack(anchor="w")
        self.log_area = scrolledtext.ScrolledText(self.main_frame, height=15, font=("Consolas", 9))
        self.log_area.pack(fill=BOTH, expand=True)

    def change_language(self):
        self.current_lang = self.lang_var.get()
        self.update_ui_text()

    def update_ui_text(self):
        t = TRANSLATIONS[self.current_lang]
        self.root.title(t['title'])
        self.lbl_input.config(text=t['input_dir'])
        self.lbl_output.config(text=t['output_dir'])
        self.btn_browse_in.config(text=t['browse'])
        self.btn_browse_out.config(text=t['browse'])
        self.start_btn.config(text=t['start'])
        self.view_btn.config(text=t['visualize'])
        self.lbl_log.config(text=t['log_label'])

    def browse_dir(self, text_var):
        directory = filedialog.askdirectory()
        if directory:
            text_var.set(directory)

    def visualize_result(self):
        t = TRANSLATIONS[self.current_lang]
        filepath = filedialog.askopenfilename(
            title=t['viz_title'],
            filetypes=[(t['dat_files'], "*.dat"), (t['all_files'], "*.*")]
        )
        if not filepath:
            return

        try:
            # Загружаем данные, пропуская заголовок если он есть
            with open(filepath, 'r') as f:
                first_line = f.readline()
                skip = 1 if 'z:' in first_line.lower() or 'b:' in first_line.lower() else 0
            
            data = np.loadtxt(filepath, skiprows=skip)
            if data.shape[1] < 2:
                messagebox.showerror(t['error'], t['viz_error_cols'])
                return
            
            x = data[:, 0]
            y = data[:, 1]

            plt.figure(figsize=(10, 5))
            plt.plot(x, y, 'b-', label=t['profile'], marker='.')
            plt.axhline(0, color='black', lw=0.5, ls='--')
            plt.grid(True, alpha=0.3)
            plt.axis('equal')
            plt.title(f"{t['viz_plot_title']} {os.path.basename(filepath)}")
            plt.xlabel("X")
            plt.ylabel("Y")
            plt.legend()
            plt.show()

        except Exception as e:
            messagebox.showerror(t['error'], f"{e}")

    def log(self, message):
        self.log_area.insert(END, message + "\n")
        self.log_area.see(END)

    def start_processing(self):
        t = TRANSLATIONS[self.current_lang]
        in_dir = self.input_dir.get()
        out_dir = self.output_dir.get()

        if not in_dir or not out_dir:
            messagebox.showwarning(t['error'], t['select_folders'])
            return

        self.start_btn.config(state="disabled")
        self.log_area.delete(1.0, END)
        self.log(f"--- {t['title']} ---")
        
        # Запуск в потоке, чтобы GUI не вис
        thread = threading.Thread(target=self.run_process, args=(in_dir, out_dir))
        thread.start()

    def run_process(self, in_dir, out_dir):
        t = TRANSLATIONS[self.current_lang]
        try:
            if not os.path.exists(out_dir):
                os.makedirs(out_dir)
            
            files = [f for f in os.listdir(in_dir) if f.endswith(".dat")]
            if not files:
                self.log(t['no_files'])
                return

            processed_count = 0
            for filename in files:
                self.log(f"{t['processing']} {filename}...")
                filepath = os.path.join(in_dir, filename)
                
                # Загрузка
                data = np.loadtxt(filepath)
                points = data[:, :2]
                z_val = data[0, 2] if data.shape[1] > 2 else None
                
                # Параметры
                chord_len = np.max(points[:, 0]) - np.min(points[:, 0])
                
                # Алгоритм
                aligned, angle = align_airfoil_to_chord_and_trailing_edge(points)
                interpolated = interpolate_airfoil(aligned, 1000)
                normalized = normalize_airfoil(interpolated)
                
                # Сохранение
                out_path = os.path.join(out_dir, f"final_{filename}")
                if save_to_dat_file_with_percentage(normalized, out_path, chord_len, angle, z_val, self.log):
                    processed_count += 1
            
            self.log(f"{t['done']} {processed_count} ---")
            messagebox.showinfo(t['success'], f"{t['done']} {processed_count}")
        except Exception as e:
            self.log(f"{t['crit_error']} {e}")
        finally:
            self.start_btn.config(state="normal")

def main():
    root = Tk()
    app = AirfoilGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()




