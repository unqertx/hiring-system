import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import mysql.connector
from mysql.connector import Error
from PIL import Image, ImageTk
from datetime import datetime
import io
import hashlib

class HiringApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Система найма сотрудников")
        self.root.geometry("900x700")
        
        # переменные для текущего пользователя
        self.current_user = None
        self.current_role = None
        self.current_user_id = None
        
        # подключение к БД
        self.db_connection = None
        self.connect_to_db()
        
        # окно авторизации
        self.show_auth_frame()
    
    def connect_to_db(self):
        """подключение к MySQL базе данных"""
        try:
            self.db_connection = mysql.connector.connect(
                host="localhost",
                user="root",
                password="12345",
                database="hiring_app",
                auth_plugin='mysql_native_password'
            )
            if self.db_connection.is_connected():
                print("Успешное подключение к БД")
        except Error as e:
            messagebox.showerror("Ошибка БД", f"Не удалось подключиться к БД:\n{e}")
            self.root.quit()
    
    def execute_query(self, query, params=None, fetch=False):
        """выполнение SQL запроса"""
        cursor = self.db_connection.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            if fetch:
                result = cursor.fetchall()
                cursor.close()
                return result
            self.db_connection.commit()
            cursor.close()
            return cursor.lastrowid
        except Error as e:
            messagebox.showerror("Ошибка БД", str(e))
            return None
    
    def clear_frame(self):
        """очистка текущего окна"""
        for widget in self.root.winfo_children():
            widget.destroy()
    
    def show_auth_frame(self):
        """окно авторизации и регистрации"""
        self.clear_frame()
        self.root.geometry("400x380")
        self.root.title("Авторизация - Система найма")
        
        # заголовок
        title = tk.Label(self.root, text="Система найма сотрудников", 
                         font=("Arial", 16, "bold"))
        title.pack(pady=20)
        
        # поля ввода
        tk.Label(self.root, text="Логин:", font=("Arial", 12)).pack(pady=5)
        self.ent_login = tk.Entry(self.root, font=("Arial", 12), width=25)
        self.ent_login.pack(pady=5)
        
        tk.Label(self.root, text="Пароль:", font=("Arial", 12)).pack(pady=5)
        self.ent_pass = tk.Entry(self.root, show="*", font=("Arial", 12), width=25)
        self.ent_pass.pack(pady=5)
        
        # переключатель режима
        self.is_register = tk.BooleanVar(value=False)
        self.register_check = tk.Checkbutton(
            self.root, text="Регистрация нового пользователя",
            variable=self.is_register, command=self.toggle_role_field
        )
        self.register_check.pack(pady=10)
        
        # выбор роли при регистрации
        self.role_frame = tk.Frame(self.root)
        tk.Label(self.role_frame, text="Роль:", font=("Arial", 11)).pack(side=tk.LEFT)
        self.cmb_role = ttk.Combobox(self.role_frame, values=["viewer", "manager"], 
                                      state="readonly", width=12)
        self.cmb_role.set("viewer")
        self.cmb_role.pack(side=tk.LEFT, padx=5)
        self.role_frame.pack_forget()
        
        # кнопка входа/регистрации
        self.btn_auth = tk.Button(self.root, text="Войти", font=("Arial", 12),
                                   bg="#2196F3", fg="white", width=20,
                                   command=self.authenticate)
        self.btn_auth.pack(pady=20)
    
    def toggle_role_field(self):
        """переключение между входом и регистрацией"""
        if self.is_register.get():
            self.role_frame.pack(pady=5)
            self.btn_auth.config(text="Зарегистрироваться")
        else:
            self.role_frame.pack_forget()
            self.btn_auth.config(text="Войти")
    
    def hash_password(self, password):
        return password
    
    def authenticate(self):
        """аутентификация или регистрация пользователя"""
        login = self.ent_login.get().strip()
        password = self.ent_pass.get().strip()
    
        if not login or not password:
            messagebox.showerror("Ошибка", "Заполните все поля")
            return
    
        if self.is_register.get():
            # регистрация нового пользователя
            role = self.cmb_role.get()
        
            # проверка существования пользователя
            result = self.execute_query(
                "SELECT id FROM users WHERE username = %s",
                (login,), fetch=True
            )
            if result:
                messagebox.showerror("Ошибка", "Пользователь уже существует")
                return
        
            # создание пользователя (без хэширования)
            self.execute_query(
                "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                (login, password, role)  # сохраняем пароль как есть
            )
            messagebox.showinfo("Успех", "Регистрация прошла успешно! Теперь войдите.")
            self.is_register.set(False)
            self.toggle_role_field()
            self.ent_login.delete(0, tk.END)
            self.ent_pass.delete(0, tk.END)
        else:
            # вход существующего пользователя (сравниваем без хэширования)
            result = self.execute_query(
                "SELECT id, username, role FROM users WHERE username = %s AND password = %s",
                (login, password), fetch=True  # сравниваем пароли в открытом виде
            )
            if result:
                self.current_user = result[0]['username']
                self.current_role = result[0]['role']
                self.current_user_id = result[0]['id']
                self.show_main_frame()
            else:
                messagebox.showerror("Ошибка", "Неверный логин или пароль")
    
    def show_main_frame(self):
        """главное окно приложения"""
        self.clear_frame()
        self.root.geometry("1100x700")
        self.root.title(f"Система найма - {self.current_user} ({self.current_role})")
        
        # верхняя панель с информацией о пользователе
        info_frame = tk.Frame(self.root, bg="#2C3E50")
        info_frame.pack(fill=tk.X)
        tk.Label(info_frame, text=f"Пользователь: {self.current_user} | Роль: {self.current_role}",
                 font=("Arial", 11), fg="white", bg="#2C3E50").pack(side=tk.LEFT, padx=10, pady=5)
        tk.Button(info_frame, text="Выйти", command=self.logout,
                  bg="#E74C3C", fg="white", font=("Arial", 10)).pack(side=tk.RIGHT, padx=10, pady=5)
        
        # кнопка экспорта
        if self.current_role in ("manager", "admin"):
            tk.Button(info_frame, text="Экспорт в Excel", command=self.export_to_excel,
                  bg="#27AE60", fg="white", font=("Arial", 10)).pack(side=tk.RIGHT, padx=5, pady=5)
        
        # основной контейнер
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # левая панель - список соискателей
        left_frame = tk.LabelFrame(main_frame, text="Список соискателей", font=("Arial", 12, "bold"))
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # treeview для списка соискателей
        columns = ("ID", "ФИО", "Возраст", "Город", "Телефон")
        self.tree = ttk.Treeview(left_frame, columns=columns, show="headings", height=25)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100, anchor="center")
        self.tree.column("ФИО", width=150)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.tree.bind("<<TreeviewSelect>>", self.on_select_applicant)
        
        # кнопки управления списком (в зависимости от роли)
        btn_frame = tk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        if self.current_role in ("manager", "admin"):
            tk.Button(btn_frame, text="Добавить соискателя", command=self.add_applicant,
                      bg="#2ECC71", fg="white").pack(side=tk.LEFT, padx=2)
            tk.Button(btn_frame, text="Редактировать", command=self.edit_applicant,
                      bg="#F39C12", fg="white").pack(side=tk.LEFT, padx=2)
            tk.Button(btn_frame, text="Удалить", command=self.delete_applicant,
                      bg="#E74C3C", fg="white").pack(side=tk.LEFT, padx=2)
        
        # правая панель - детальная информация
        right_frame = tk.LabelFrame(main_frame, text="Детальная информация", font=("Arial", 12, "bold"))
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # контейнер для фото
        self.photo_frame = tk.Frame(right_frame, relief=tk.RAISED, bd=2)
        self.photo_frame.pack(pady=10)
        self.photo_label = tk.Label(self.photo_frame, text="Нет фото", width=30, height=15)
        self.photo_label.pack(padx=10, pady=10)
        
        # информация о соискателе
        self.info_frame = tk.Frame(right_frame)
        self.info_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # загрузка данных
        self.load_applicants()
        
        # дополнительные разделы для manager и admin
        if self.current_role in ("manager", "admin"):
            self.load_additional_tabs()
    
    def load_applicants(self):
        """загрузка списка соискателей из БД"""
        # очистка таблицы
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # запрос с JOIN для получения дополнительной информации
        query = """
            SELECT a.id, a.full_name, a.age, a.city, a.phone,
                   GROUP_CONCAT(p.title SEPARATOR ', ') as positions
            FROM applicants a
            LEFT JOIN applicant_positions ap ON a.id = ap.applicant_id
            LEFT JOIN positions p ON ap.position_id = p.id
            GROUP BY a.id
            ORDER BY a.id
        """
        applicants = self.execute_query(query, fetch=True)
        
        if applicants:
            for app in applicants:
                self.tree.insert("", "end", values=(
                    app['id'], app['full_name'], app['age'], 
                    app['city'], app['phone']
                ), iid=app['id'])
    
    def on_select_applicant(self, event):
        """обработка выбора соискателя"""
        selection = self.tree.selection()
        if not selection:
            return
        
        applicant_id = selection[0]
        
        # получение полной информации о соискателе
        query = """
            SELECT a.*, 
                   GROUP_CONCAT(DISTINCT p.title) as positions,
                   GROUP_CONCAT(DISTINCT p.id) as position_ids
            FROM applicants a
            LEFT JOIN applicant_positions ap ON a.id = ap.applicant_id
            LEFT JOIN positions p ON ap.position_id = p.id
            WHERE a.id = %s
            GROUP BY a.id
        """
        result = self.execute_query(query, (applicant_id,), fetch=True)
        
        if result:
            app = result[0]
            
            # очистка info_frame
            for widget in self.info_frame.winfo_children():
                widget.destroy()
            
            # отображение информации
            info_text = f"""
            ОСНОВНАЯ ИНФОРМАЦИЯ
            ─────────────────────────
            ФИО: {app['full_name']}
            Возраст: {app['age']} лет
            Город: {app['city']}
            
            КОНТАКТЫ
            ─────────────────────────
            Телефон: {app['phone'] or 'не указан'}
            Email: {app['email'] or 'не указан'}
            
            ЖЕЛАЕМЫЕ ДОЛЖНОСТИ
            ─────────────────────────
            {app['positions'] or 'не указаны'}
            
            Дата регистрации: {app['created_at']}
            """
            
            text_widget = tk.Text(self.info_frame, wrap=tk.WORD, font=("Courier", 10), height=18)
            text_widget.insert("1.0", info_text)
            text_widget.config(state=tk.DISABLED)
            text_widget.pack(fill=tk.BOTH, expand=True)
            
            # кнопки для редактирования (manager и admin)
            if self.current_role in ("manager", "admin"):
                btn_edit = tk.Button(self.info_frame, text="Редактировать информацию",
                                     command=lambda: self.edit_applicant_detailed(app),
                                     bg="#3498DB", fg="white", font=("Arial", 10))
                btn_edit.pack(pady=5)
                
                # кнопка для управления собеседованиями
                btn_interviews = tk.Button(self.info_frame, text="Управление собеседованиями",
                                           command=lambda: self.manage_interviews(app['id']),
                                           bg="#9B59B6", fg="white", font=("Arial", 10))
                btn_interviews.pack(pady=5)
            
            # отображение фото
            if app['photo']:
                photo_data = app['photo']
                image = Image.open(io.BytesIO(photo_data))
                image = image.resize((200, 200), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                self.photo_label.config(image=photo, text="")
                self.photo_label.image = photo
            else:
                self.photo_label.config(image="", text="Нет фото\n\nНажмите 'Редактировать'\nдля добавления фото")
    
    def load_additional_tabs(self):
        """загрузка дополнительных вкладок для manager и admin"""
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        # вкладка с должностями
        positions_frame = tk.Frame(notebook)
        notebook.add(positions_frame, text="Должности")
        self.create_positions_tab(positions_frame)
        
        # вкладка со статистикой (только для admin)
        if self.current_role == "admin":
            stats_frame = tk.Frame(notebook)
            notebook.add(stats_frame, text="Статистика")
            self.create_stats_tab(stats_frame)
    
    def create_positions_tab(self, parent):
        """создание вкладки управления должностями"""
        # таблица должностей
        columns = ("ID", "Название", "Отдел", "Зарплата от", "Зарплата до")
        tree_pos = ttk.Treeview(parent, columns=columns, show="headings", height=10)
        for col in columns:
            tree_pos.heading(col, text=col)
            tree_pos.column(col, width=120, anchor="center")
        tree_pos.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # загрузка данных
        positions = self.execute_query("SELECT * FROM positions", fetch=True)
        for pos in positions:
            tree_pos.insert("", "end", values=(
                pos['id'], pos['title'], pos['department'],
                pos['salary_from'], pos['salary_to']
            ))
        
        # кнопки управления
        btn_frame = tk.Frame(parent)
        btn_frame.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Button(btn_frame, text="Добавить должность", 
                  command=self.add_position, bg="#2ECC71", fg="white").pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame, text="Редактировать", 
                  command=lambda: self.edit_position(tree_pos), bg="#F39C12", fg="white").pack(side=tk.LEFT, padx=2)
        
        if self.current_role == "admin":
            tk.Button(btn_frame, text="Удалить", 
                      command=lambda: self.delete_position(tree_pos), bg="#E74C3C", fg="white").pack(side=tk.LEFT, padx=2)
    
    def create_stats_tab(self, parent):
        """создание вкладки со статистикой (только admin)"""
        stats = self.execute_query("""
            SELECT 
                (SELECT COUNT(*) FROM applicants) as total_applicants,
                (SELECT COUNT(*) FROM positions) as total_positions,
                (SELECT COUNT(*) FROM interviews) as total_interviews,
                (SELECT COUNT(*) FROM interviews WHERE result = 'passed') as passed_interviews,
                (SELECT COUNT(*) FROM users) as total_users
        """, fetch=True)
        
        if stats:
            s = stats[0]
            stats_text = f"""
            СТАТИСТИКА СИСТЕМЫ
            ═══════════════════════════════════
            
            Соискатели: {s['total_applicants']}
            Должности: {s['total_positions']}
            Собеседования: {s['total_interviews']}
            Успешных собеседований: {s['passed_interviews']}
            Зарегистрированных пользователей: {s['total_users']}
            
            ═══════════════════════════════════
            """
            label = tk.Label(parent, text=stats_text, font=("Courier", 12), justify=tk.LEFT)
            label.pack(pady=50)
    
    def add_applicant(self):
        """добавление нового соискателя"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавление соискателя")
        dialog.geometry("400x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        fields = {}
        labels = ["ФИО:", "Возраст:", "Город:", "Телефон:", "Email:"]
        
        for i, label in enumerate(labels):
            tk.Label(dialog, text=label, font=("Arial", 11)).pack(pady=(10, 0))
            entry = tk.Entry(dialog, width=30)
            entry.pack()
            fields[label[:-1]] = entry
        
        # выбор должностей
        tk.Label(dialog, text="Желаемые должности:", font=("Arial", 11)).pack(pady=(10, 0))
        positions_frame = tk.Frame(dialog)
        positions_frame.pack(fill=tk.BOTH, expand=True)
        
        positions = self.execute_query("SELECT id, title FROM positions", fetch=True)
        position_vars = {}
        
        for pos in positions:
            var = tk.BooleanVar()
            tk.Checkbutton(positions_frame, text=pos['title'], variable=var).pack(anchor=tk.W)
            position_vars[pos['id']] = var
        
        # выбор фото
        photo_data = None
        
        def select_photo():
            nonlocal photo_data
            file_path = filedialog.askopenfilename(
                filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.bmp")]
            )
            if file_path:
                with open(file_path, "rb") as f:
                    photo_data = f.read()
        
        tk.Button(dialog, text="Выбрать фото", command=select_photo,
                  bg="#3498DB", fg="white").pack(pady=10)
        
        def save():
            # сбор данных
            values = {}
            for key, entry in fields.items():
                values[key] = entry.get().strip()
            
            if not values.get("ФИО"):
                messagebox.showerror("Ошибка", "ФИО обязательно для заполнения")
                return
            
            try:
                age = int(values.get("Возраст", 0)) if values.get("Возраст") else None
            except ValueError:
                messagebox.showerror("Ошибка", "Возраст должен быть числом")
                return
            
            # вставка соискателя
            query = """
                INSERT INTO applicants (user_id, full_name, age, city, phone, email, photo)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            applicant_id = self.execute_query(query, (
                self.current_user_id if self.current_role == "admin" else None,
                values['ФИО'], age, values.get('Город'), values.get('Телефон'),
                values.get('Email'), photo_data
            ))
            
            # добавление связей с должностями
            for pos_id, var in position_vars.items():
                if var.get():
                    self.execute_query(
                        "INSERT INTO applicant_positions (applicant_id, position_id) VALUES (%s, %s)",
                        (applicant_id, pos_id)
                    )
            
            messagebox.showinfo("Успех", "Соискатель успешно добавлен")
            dialog.destroy()
            self.load_applicants()
        
        tk.Button(dialog, text="Сохранить", command=save,
                  bg="#2ECC71", fg="white", font=("Arial", 12, "bold")).pack(pady=20)
    
    def edit_applicant(self):
        """редактирование выбранного соискателя"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите соискателя для редактирования")
            return
        
        applicant_id = selection[0]
        result = self.execute_query("SELECT * FROM applicants WHERE id = %s", (applicant_id,), fetch=True)
        
        if result:
            self.edit_applicant_detailed(result[0])
    
    def edit_applicant_detailed(self, applicant):
        """детальное редактирование соискателя"""
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Редактирование - {applicant['full_name']}")
        dialog.geometry("450x550")
        dialog.transient(self.root)
        dialog.grab_set()
        
        fields = {}
        labels = ["ФИО:", "Возраст:", "Город:", "Телефон:", "Email:"]
        entries = []
        
        for i, label in enumerate(labels):
            tk.Label(dialog, text=label, font=("Arial", 11)).pack(pady=(10, 0))
            entry = tk.Entry(dialog, width=30)
            entry.pack()
            
            # заполнение текущими значениями
            key = label[:-1].lower()
            if key == "фио":
                entry.insert(0, applicant['full_name'] or "")
            elif key == "возраст":
                entry.insert(0, applicant['age'] or "")
            elif key == "город":
                entry.insert(0, applicant['city'] or "")
            elif key == "телефон":
                entry.insert(0, applicant['phone'] or "")
            elif key == "email":
                entry.insert(0, applicant['email'] or "")
            
            fields[label[:-1]] = entry
        
        # выбор должностей
        tk.Label(dialog, text="Желаемые должности:", font=("Arial", 11)).pack(pady=(10, 0))
        positions_frame = tk.Frame(dialog)
        positions_frame.pack(fill=tk.BOTH, expand=True)
        
        # текущие должности соискателя
        current_positions = self.execute_query(
            "SELECT position_id FROM applicant_positions WHERE applicant_id = %s",
            (applicant['id'],), fetch=True
        )
        current_pos_ids = [p['position_id'] for p in current_positions]
        
        positions = self.execute_query("SELECT id, title FROM positions", fetch=True)
        position_vars = {}
        
        for pos in positions:
            var = tk.BooleanVar(value=pos['id'] in current_pos_ids)
            tk.Checkbutton(positions_frame, text=pos['title'], variable=var).pack(anchor=tk.W)
            position_vars[pos['id']] = var
        
        # фото
        photo_data = applicant['photo']
        
        def select_photo():
            nonlocal photo_data
            file_path = filedialog.askopenfilename(
                filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.bmp")]
            )
            if file_path:
                with open(file_path, "rb") as f:
                    photo_data = f.read()
                messagebox.showinfo("Успех", "Фото выбрано")
        
        tk.Button(dialog, text="Изменить фото", command=select_photo,
                  bg="#3498DB", fg="white").pack(pady=10)
        
        def save():
            values = {}
            for key, entry in fields.items():
                values[key] = entry.get().strip()
            
            try:
                age = int(values.get("Возраст", 0)) if values.get("Возраст") else None
            except ValueError:
                messagebox.showerror("Ошибка", "Возраст должен быть числом")
                return
            
            # обновление соискателя
            query = """
                UPDATE applicants 
                SET full_name = %s, age = %s, city = %s, phone = %s, email = %s, photo = %s
                WHERE id = %s
            """
            self.execute_query(query, (
                values['ФИО'], age, values.get('Город'), values.get('Телефон'),
                values.get('Email'), photo_data, applicant['id']
            ))
            
            # обновление должностей
            self.execute_query("DELETE FROM applicant_positions WHERE applicant_id = %s", (applicant['id'],))
            for pos_id, var in position_vars.items():
                if var.get():
                    self.execute_query(
                        "INSERT INTO applicant_positions (applicant_id, position_id) VALUES (%s, %s)",
                        (applicant['id'], pos_id)
                    )
            
            messagebox.showinfo("Успех", "Данные обновлены")
            dialog.destroy()
            self.load_applicants()
        
        tk.Button(dialog, text="Сохранить изменения", command=save,
                  bg="#2ECC71", fg="white", font=("Arial", 12, "bold")).pack(pady=20)
    
    def delete_applicant(self):
        """удаление соискателя"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите соискателя для удаления")
            return
        
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите удалить этого соискателя?"):
            applicant_id = selection[0]
            self.execute_query("DELETE FROM applicants WHERE id = %s", (applicant_id,))
            self.load_applicants()
            # очистка детальной информации
            for widget in self.info_frame.winfo_children():
                widget.destroy()
            self.photo_label.config(image="", text="Нет фото")
    
    def manage_interviews(self, applicant_id):
        """управление собеседованиями"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Управление собеседованиями")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # список собеседований
        interviews = self.execute_query(
            "SELECT * FROM interviews WHERE applicant_id = %s ORDER BY interview_date DESC",
            (applicant_id,), fetch=True
        )
        
        # treeview для собеседований
        columns = ("ID", "Дата", "Интервьюер", "Результат")
        tree_int = ttk.Treeview(dialog, columns=columns, show="headings", height=8)
        for col in columns:
            tree_int.heading(col, text=col)
            tree_int.column(col, width=100, anchor="center")
        tree_int.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        for intv in interviews:
            tree_int.insert("", "end", values=(
                intv['id'], intv['interview_date'], intv['interviewer'], intv['result']
            ))
        
        # форма добавления
        form_frame = tk.LabelFrame(dialog, text="Новое собеседование")
        form_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(form_frame, text="Дата и время:").grid(row=0, column=0, padx=5, pady=5)
        date_entry = tk.Entry(form_frame, width=20)
        date_entry.grid(row=0, column=1, padx=5, pady=5)
        date_entry.insert(0, "2026-05-15 14:00")
        
        tk.Label(form_frame, text="Интервьюер:").grid(row=1, column=0, padx=5, pady=5)
        interviewer_entry = tk.Entry(form_frame, width=20)
        interviewer_entry.grid(row=1, column=1, padx=5, pady=5)
        
        tk.Label(form_frame, text="Результат:").grid(row=2, column=0, padx=5, pady=5)
        result_cmb = ttk.Combobox(form_frame, values=["pending", "passed", "failed"], state="readonly")
        result_cmb.set("pending")
        result_cmb.grid(row=2, column=1, padx=5, pady=5)
        
        def add_interview():
            interview_date = date_entry.get().strip()
            interviewer = interviewer_entry.get().strip()
            result = result_cmb.get()
            
            if not interview_date or not interviewer:
                messagebox.showerror("Ошибка", "Заполните дату и интервьюера")
                return
            
            self.execute_query("""
                INSERT INTO interviews (applicant_id, interview_date, interviewer, result)
                VALUES (%s, %s, %s, %s)
            """, (applicant_id, interview_date, interviewer, result))
            
            messagebox.showinfo("Успех", "Собеседование добавлено")
            dialog.destroy()
            self.manage_interviews(applicant_id)
        
        tk.Button(form_frame, text="Добавить собеседование", command=add_interview,
                  bg="#2ECC71", fg="white").grid(row=3, column=0, columnspan=2, pady=10)
    
    def add_position(self):
        """добавление должности"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавление должности")
        dialog.geometry("400x450")
        dialog.transient(self.root)
        dialog.grab_set()
        
        fields = {}
        labels = ["Название:", "Отдел:", "Зарплата от:", "Зарплата до:", "Требования:"]
        
        for i, label in enumerate(labels):
            tk.Label(dialog, text=label, font=("Arial", 11)).pack(pady=(10, 0))
            if label == "Требования:":
                entry = tk.Text(dialog, height=5, width=35)
            else:
                entry = tk.Entry(dialog, width=30)
            entry.pack()
            fields[label[:-1]] = entry
        
        def save():
            values = {}
            for key, widget in fields.items():
                if key == "Требования":
                    values[key] = widget.get("1.0", tk.END).strip()
                else:
                    values[key] = widget.get().strip()
            
            if not values.get("Название"):
                messagebox.showerror("Ошибка", "Название обязательно")
                return
            
            try:
                salary_from = float(values.get("Зарплата от", 0)) if values.get("Зарплата от") else None
                salary_to = float(values.get("Зарплата до", 0)) if values.get("Зарплата до") else None
            except ValueError:
                messagebox.showerror("Ошибка", "Зарплата должна быть числом")
                return
            
            query = """
                INSERT INTO positions (title, department, salary_from, salary_to, requirements)
                VALUES (%s, %s, %s, %s, %s)
            """
            self.execute_query(query, (
                values['Название'], values.get('Отдел'), salary_from, salary_to, values.get('Требования')
            ))
            
            messagebox.showinfo("Успех", "Должность добавлена")
            dialog.destroy()
            self.show_main_frame()  # обновление интерфейса
        
        tk.Button(dialog, text="Сохранить", command=save,
                  bg="#2ECC71", fg="white", font=("Arial", 12, "bold")).pack(pady=20)
    
    def edit_position(self, tree):
        """редактирование должности"""
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите должность")
            return
        
        values = tree.item(selection[0])['values']
        position_id = values[0]
        
        result = self.execute_query("SELECT * FROM positions WHERE id = %s", (position_id,), fetch=True)
        if not result:
            return
        pos = result[0]
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Редактирование - {pos['title']}")
        dialog.geometry("400x450")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # поля с текущими значениями
        tk.Label(dialog, text="Название:").pack(pady=(10, 0))
        title_entry = tk.Entry(dialog, width=30)
        title_entry.insert(0, pos['title'] or "")
        title_entry.pack()
        
        tk.Label(dialog, text="Отдел:").pack(pady=(10, 0))
        dept_entry = tk.Entry(dialog, width=30)
        dept_entry.insert(0, pos['department'] or "")
        dept_entry.pack()
        
        tk.Label(dialog, text="Зарплата от:").pack(pady=(10, 0))
        from_entry = tk.Entry(dialog, width=30)
        from_entry.insert(0, pos['salary_from'] or "")
        from_entry.pack()
        
        tk.Label(dialog, text="Зарплата до:").pack(pady=(10, 0))
        to_entry = tk.Entry(dialog, width=30)
        to_entry.insert(0, pos['salary_to'] or "")
        to_entry.pack()
        
        tk.Label(dialog, text="Требования:").pack(pady=(10, 0))
        req_text = tk.Text(dialog, height=5, width=35)
        req_text.insert("1.0", pos['requirements'] or "")
        req_text.pack()
        
        def save():
            try:
                salary_from = float(from_entry.get()) if from_entry.get() else None
                salary_to = float(to_entry.get()) if to_entry.get() else None
            except ValueError:
                messagebox.showerror("Ошибка", "Зарплата должна быть числом")
                return
            
            self.execute_query("""
                UPDATE positions 
                SET title = %s, department = %s, salary_from = %s, salary_to = %s, requirements = %s
                WHERE id = %s
            """, (title_entry.get(), dept_entry.get(), salary_from, salary_to, 
                  req_text.get("1.0", tk.END).strip(), position_id))
            
            messagebox.showinfo("Успех", "Должность обновлена")
            dialog.destroy()
            self.show_main_frame()
        
        tk.Button(dialog, text="Сохранить", command=save,
                  bg="#2ECC71", fg="white", font=("Arial", 12, "bold")).pack(pady=20)
    
    def delete_position(self, tree):
        """удаление должности"""
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите должность")
            return
        
        if messagebox.askyesno("Подтверждение", "Удаление должности также удалит все связи с соискателями. Продолжить?"):
            position_id = tree.item(selection[0])['values'][0]
            self.execute_query("DELETE FROM positions WHERE id = %s", (position_id,))
            messagebox.showinfo("Успех", "Должность удалена")
            self.show_main_frame()
            
    def export_to_excel(self):
        """экспорт данных о соискателях в Excel файл"""
        try:
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel Workbook", "*.xlsx"), ("Excel 97-2003", "*.xls")],
                title="Сохранить таблицу соискателей"
            )
            if not file_path:
                return
        
            # импортируем openpyxl (если не импортирован ранее)
            try:
                import openpyxl
                from openpyxl.styles import Font, PatternFill, Alignment
                from openpyxl.utils import get_column_letter
            except ImportError:
                messagebox.showerror("Ошибка", "Библиотека openpyxl не установлена. Установите: pip install openpyxl")
                return
        
            # получаем данные из БД
            query = """
                SELECT a.id, a.full_name, a.age, a.city, a.phone, a.email, a.created_at,
                    GROUP_CONCAT(DISTINCT p.title SEPARATOR ', ') as desired_positions,
                    (SELECT COUNT(*) FROM interviews WHERE applicant_id = a.id) as interviews_count
                FROM applicants a
                LEFT JOIN applicant_positions ap ON a.id = ap.applicant_id
                LEFT JOIN positions p ON ap.position_id = p.id
                GROUP BY a.id
                ORDER BY a.id
            """
            applicants = self.execute_query(query, fetch=True)
        
            if not applicants:
                messagebox.showwarning("Внимание", "Нет данных для экспорта")
                return
        
            # создаем Excel файл
            wb = openpyxl.Workbook()
        
            # лист 1: Соискатели
            ws_applicants = wb.active
            ws_applicants.title = "Соискатели"
        
            # заголовки
            headers = ["ID", "ФИО", "Возраст", "Город", "Телефон", "Email", 
                        "Желаемые должности", "Кол-во собеседований", "Дата регистрации"]
        
            # стили для заголовков
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center")
        
            for col_num, header in enumerate(headers, 1):
                cell = ws_applicants.cell(row=1, column=col_num, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
        
            # заполнение данными
            for row_num, app in enumerate(applicants, 2):
                ws_applicants.cell(row=row_num, column=1, value=app['id'])
                ws_applicants.cell(row=row_num, column=2, value=app['full_name'])
                ws_applicants.cell(row=row_num, column=3, value=app['age'] or "")
                ws_applicants.cell(row=row_num, column=4, value=app['city'] or "")
                ws_applicants.cell(row=row_num, column=5, value=app['phone'] or "")
                ws_applicants.cell(row=row_num, column=6, value=app['email'] or "")
                ws_applicants.cell(row=row_num, column=7, value=app['desired_positions'] or "")
                ws_applicants.cell(row=row_num, column=8, value=app['interviews_count'] or 0)
                ws_applicants.cell(row=row_num, column=9, value=str(app['created_at']) if app['created_at'] else "")
        
            # автоширина колонок
            for col_num in range(1, len(headers) + 1):
                column_letter = get_column_letter(col_num)
                max_length = len(headers[col_num - 1])
                for row_num in range(2, len(applicants) + 2):
                    cell_value = ws_applicants.cell(row=row_num, column=col_num).value
                    if cell_value:
                        max_length = max(max_length, len(str(cell_value)))
                adjusted_width = min(max_length + 2, 50)
                ws_applicants.column_dimensions[column_letter].width = adjusted_width
        
            # лист 2: Должности
            ws_positions = wb.create_sheet("Должности")
        
            pos_headers = ["ID", "Название", "Отдел", "Зарплата от", "Зарплата до", "Требования"]
            for col_num, header in enumerate(pos_headers, 1):
                cell = ws_positions.cell(row=1, column=col_num, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
        
            positions = self.execute_query("SELECT * FROM positions", fetch=True)
            for row_num, pos in enumerate(positions, 2):
                ws_positions.cell(row=row_num, column=1, value=pos['id'])
                ws_positions.cell(row=row_num, column=2, value=pos['title'])
                ws_positions.cell(row=row_num, column=3, value=pos['department'] or "")
                ws_positions.cell(row=row_num, column=4, value=float(pos['salary_from']) if pos['salary_from'] else "")
                ws_positions.cell(row=row_num, column=5, value=float(pos['salary_to']) if pos['salary_to'] else "")
                ws_positions.cell(row=row_num, column=6, value=pos['requirements'] or "")
        
            for col_num in range(1, len(pos_headers) + 1):
                column_letter = get_column_letter(col_num)
                max_length = len(pos_headers[col_num - 1])
                for row_num in range(2, len(positions) + 2):
                    cell_value = ws_positions.cell(row=row_num, column=col_num).value
                    if cell_value:
                        max_length = max(max_length, len(str(cell_value)))
                adjusted_width = min(max_length + 2, 40)
                ws_positions.column_dimensions[column_letter].width = adjusted_width
        
            # лист 3: Статистика
            ws_stats = wb.create_sheet("Статистика")
        
            stats_data = self.execute_query("""
                SELECT 
                    (SELECT COUNT(*) FROM applicants) as total_applicants,
                    (SELECT COUNT(*) FROM positions) as total_positions,
                    (SELECT COUNT(*) FROM interviews) as total_interviews,
                    (SELECT COUNT(*) FROM interviews WHERE result = 'passed') as passed_interviews,
                    (SELECT COUNT(*) FROM users) as total_users,
                    (SELECT COUNT(*) FROM users WHERE role = 'admin') as admin_count,
                    (SELECT COUNT(*) FROM users WHERE role = 'manager') as manager_count,
                    (SELECT COUNT(*) FROM users WHERE role = 'viewer') as viewer_count
            """, fetch=True)
        
            stats = stats_data[0] if stats_data else {}
        
            stat_rows = [
                ["СТАТИСТИКА СИСТЕМЫ", ""],
                ["", ""],
                ["Показатель", "Значение"],
                ["------------------", "------------------"],
                ["Всего соискателей", stats.get('total_applicants', 0)],
                ["Всего должностей", stats.get('total_positions', 0)],
                ["Всего собеседований", stats.get('total_interviews', 0)],
                ["Успешных собеседований", stats.get('passed_interviews', 0)],
                ["", ""],
                ["ПОЛЬЗОВАТЕЛИ", ""],
                ["Всего пользователей", stats.get('total_users', 0)],
                ["Администраторов", stats.get('admin_count', 0)],
                ["Менеджеров", stats.get('manager_count', 0)],
                ["Просматривающих", stats.get('viewer_count', 0)],
                ["", ""],
                ["Дата выгрузки:", str(datetime.now().strftime("%d.%m.%Y %H:%M:%S"))]
            ]
        
            for row_num, row_data in enumerate(stat_rows, 1):
                for col_num, value in enumerate(row_data, 1):
                    cell = ws_stats.cell(row=row_num, column=col_num, value=value)
                    if row_num == 1:
                        cell.font = Font(bold=True, size=14)
        
            ws_stats.column_dimensions['A'].width = 30
            ws_stats.column_dimensions['B'].width = 30
        
        # сохраняем файл
            wb.save(file_path)
            messagebox.showinfo("Успех", f"✅ Данные успешно экспортированы!\n\n📁 Файл сохранен:\n{file_path}\n\n📄 Экспортировано {len(applicants)} соискателей")
        
        except Exception as e:
            messagebox.showerror("Ошибка экспорта", f"Не удалось создать файл:\n{str(e)}")
    
    def logout(self):
        """выход из системы"""
        self.current_user = None
        self.current_role = None
        self.current_user_id = None
        self.show_auth_frame()


if __name__ == "__main__":
    root = tk.Tk()
    app = HiringApp(root)
    root.mainloop()