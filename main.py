import customtkinter as ctk
from tkinter import messagebox
from tkcalendar import DateEntry
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from datetime import datetime, date
from collections import defaultdict
import hashlib
import sys

from database import Database

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


def hash_password(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Gestão de Despesas")
        self.attributes("-fullscreen", True)
        self.bind("<Escape>", lambda e: self.attributes("-fullscreen", False))
        self.db = Database()
        self.ensure_users_table()
        self.current_user = None
        self.categorias = ["Alimentação", "Transporte", "Lazer", "Contas", "Outros"]
        self.show_login()

    def ensure_users_table(self):
        self.db.cursor.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT
        )
        """)
        self.db.conn.commit()
        self.db.cursor.execute("SELECT COUNT(*) FROM users")
        if self.db.cursor.fetchone()[0] == 0:
            self.db.cursor.execute(
                "INSERT INTO users(username, password_hash) VALUES (?, ?)",
                ("admin", hash_password("admin"))
            )
            self.db.conn.commit()

    def show_login(self):
        self.clear_window()
        login_frame = ctk.CTkFrame(self, corner_radius=12, width=420, height=340)
        login_frame.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(login_frame, text="Login", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=10)
        ctk.CTkLabel(login_frame, text="Usuário").pack(anchor="w", padx=30)
        self.login_user = ctk.CTkEntry(login_frame, placeholder_text="Digite seu usuário", width=320)
        self.login_user.pack(pady=6)
        ctk.CTkLabel(login_frame, text="Senha").pack(anchor="w", padx=30)
        self.login_pass = ctk.CTkEntry(login_frame, placeholder_text="Digite sua senha", show="*", width=320)
        self.login_pass.pack(pady=6)
        btn_frame = ctk.CTkFrame(login_frame, fg_color="transparent")
        btn_frame.pack(pady=12)
        ctk.CTkButton(btn_frame, text="Entrar", width=120, command=self.handle_login).pack(side="left", padx=8)
        ctk.CTkButton(btn_frame, text="Registrar", width=120, fg_color="#0a84d0",
                      hover_color="#0c9cf5", command=self.show_register_modal).pack(side="left", padx=8)
        ctk.CTkButton(login_frame, text="Sair", width=120, fg_color="#b02a2a",
                      hover_color="#d34040", command=self.quit).pack(pady=(12, 4))
        ctk.CTkLabel(login_frame, text="Usuário padrão: admin / Senha: admin",
                     text_color="#8da0b3", font=ctk.CTkFont(size=10)).pack(pady=(6, 0))

    def handle_login(self):
        user = self.login_user.get().strip()
        pw = self.login_pass.get().strip()
        if not user or not pw:
            messagebox.showwarning("Aviso", "Preencha usuário e senha.")
            return
        self.db.cursor.execute("SELECT password_hash FROM users WHERE username = ?", (user,))
        row = self.db.cursor.fetchone()
        if not row:
            messagebox.showerror("Erro", "Usuário não encontrado.")
            return
        if hash_password(pw) == row[0]:
            self.current_user = user
            self.build_main_ui()
        else:
            messagebox.showerror("Erro", "Senha incorreta.")

    def show_register_modal(self):
        modal = ctk.CTkToplevel(self)
        modal.title("Registrar usuário")
        modal.geometry("420x300")
        modal.grab_set()
        ctk.CTkLabel(modal, text="Criar novo usuário", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=12)
        entry_user = ctk.CTkEntry(modal, placeholder_text="Usuário")
        entry_user.pack(pady=6)
        entry_pass1 = ctk.CTkEntry(modal, placeholder_text="Senha", show="*")
        entry_pass1.pack(pady=6)
        entry_pass2 = ctk.CTkEntry(modal, placeholder_text="Confirmar Senha", show="*")
        entry_pass2.pack(pady=6)

        def register():
            u = entry_user.get().strip()
            p1 = entry_pass1.get().strip()
            p2 = entry_pass2.get().strip()
            if not u or not p1 or not p2:
                messagebox.showwarning("Aviso", "Preencha todos os campos.")
                return
            if p1 != p2:
                messagebox.showwarning("Aviso", "Senhas não conferem.")
                return
            try:
                self.db.cursor.execute(
                    "INSERT INTO users(username, password_hash) VALUES (?, ?)",
                    (u, hash_password(p1))
                )
                self.db.conn.commit()
                messagebox.showinfo("OK", "Usuário registrado com sucesso!")
                modal.destroy()
            except Exception as e:
                messagebox.showerror("Erro", f"Não foi possível registrar: {e}")

        ctk.CTkButton(modal, text="Registrar", command=register).pack(pady=14)

    def clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def build_main_ui(self):
        self.clear_window()
        self.create_sidebar()
        self.create_main_frame()
        self.show_dashboard()

    def create_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=260, fg_color="#10171d")
        self.sidebar.pack(side="left", fill="y")
        header = ctk.CTkFrame(self.sidebar, fg_color="#0b1116")
        header.pack(fill="x", padx=12, pady=20)
        ctk.CTkLabel(header, text=f"Olá, {self.current_user}",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", pady=(10, 0))
        ctk.CTkLabel(header, text="Painel pessoal", text_color="#8fa1b7").pack(anchor="w", pady=(0, 10))
        self.sidebar_button("Dashboard", self.show_dashboard)
        self.sidebar_button("Adicionar Despesa", self.show_add_expense)
        self.sidebar_button("Listar Despesas", self.show_list_expenses)
        self.sidebar_button("Pizza", self.show_pizza_chart)
        self.sidebar_button("Barras", self.show_bar_chart)
        ctk.CTkButton(self.sidebar, text="Logout", fg_color="#a08b00",
                      hover_color="#c9b62f", command=self.logout).pack(side="bottom", fill="x", padx=16, pady=(10, 6))
        ctk.CTkButton(self.sidebar, text="Sair", fg_color="#b02a2a",
                      hover_color="#d34040", command=self.quit).pack(side="bottom", fill="x", padx=16, pady=(6, 16))

    def sidebar_button(self, text, command):
        ctk.CTkButton(self.sidebar, text=text, height=44, fg_color="#1a2128",
                      hover_color="#2d4c66", command=lambda: self.fade_in(command)).pack(fill="x", padx=16, pady=6)

    def logout(self):
        self.current_user = None
        self.clear_window()
        self.show_login()

    def create_main_frame(self):
        self.main_frame = ctk.CTkFrame(self, fg_color="#0d1318")
        self.main_frame.pack(side="right", expand=True, fill="both")

    def clear_main_frame(self):
        for w in self.main_frame.winfo_children():
            w.destroy()

    def show_dashboard(self):
        if not hasattr(self, "main_frame") or self.main_frame is None:
            self.create_main_frame()
        self.clear_main_frame()
        ctk.CTkLabel(self.main_frame, text="Dashboard", font=ctk.CTkFont(size=26, weight="bold")).pack(pady=16)
        cards = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        cards.pack(fill="x", padx=20)

        def make_card(title, value, desc):
            card = ctk.CTkFrame(cards, fg_color="#131920", corner_radius=12)
            card.pack(side="left", expand=True, fill="both", padx=10, pady=6)
            ctk.CTkLabel(card, text=title, text_color="#90a2b7").pack(anchor="w", padx=12, pady=(12, 2))
            ctk.CTkLabel(card, text=value, font=ctk.CTkFont(size=18, weight="bold")).pack(anchor="w", padx=12)
            ctk.CTkLabel(card, text=desc, font=ctk.CTkFont(size=11),
                         text_color="#7f8d99").pack(anchor="w", padx=12, pady=(2, 12))
            return card

        rows = self.db.listar_despesas(self.current_user)
        total = self.db.total_geral(self.current_user) or 0.0
        total_mes = 0
        hoje = date.today()

        for r in rows:
            try:
                dt = datetime.strptime(r[4], "%d/%m/%Y")
                if dt.month == hoje.month and dt.year == hoje.year:
                    total_mes += r[2]
            except:
                pass

        categorias_sum = defaultdict(float)
        for r in rows:
            categorias_sum[r[3]] += r[2]

        top_categoria = max(categorias_sum.items(), key=lambda x: x[1])[0] if categorias_sum else "-"

        make_card("Total Geral", f"R$ {total:.2f}", "Todas as despesas somadas")
        make_card("Mês Atual", f"R$ {total_mes:.2f}", "Gastos do mês")
        make_card("Categoria Mais Cara", top_categoria, "Maior gasto acumulado")

        area = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        area.pack(fill="both", expand=True, padx=20, pady=10)
        left = ctk.CTkFrame(area, fg_color="transparent")
        left.pack(side="left", expand=True, fill="both", padx=10)
        right = ctk.CTkFrame(area, fg_color="transparent")
        right.pack(side="right", expand=True, fill="both", padx=10)
        self.embed_pizza(left)
        self.embed_barras_resumo(right)

    def embed_pizza(self, parent):
        dados = self.db.listar_categorias_totais(self.current_user)
        cont = ctk.CTkFrame(parent, fg_color="#131920", corner_radius=12)
        cont.pack(fill="both", expand=True)
        ctk.CTkLabel(cont, text="Distribuição por Categoria",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=8)
        if not dados:
            ctk.CTkLabel(cont, text="Sem dados", text_color="gray").pack(pady=20)
            return
        categorias = [d[0] for d in dados]
        valores = [d[1] for d in dados]
        fig = Figure(figsize=(4.5, 3.5), dpi=100)
        ax = fig.add_subplot(111)
        ax.pie(valores, labels=categorias, autopct="%1.1f%%", startangle=90)
        ax.set_axis_off()
        canvas = FigureCanvasTkAgg(fig, master=cont)
        canvas.get_tk_widget().pack(pady=6)
        canvas.draw()

    def embed_barras_resumo(self, parent):
        rows = self.db.listar_despesas(self.current_user)
        cont = ctk.CTkFrame(parent, fg_color="#131920", corner_radius=12)
        cont.pack(fill="both", expand=True)
        ctk.CTkLabel(cont, text="Evolução Mensal",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=8)
        if not rows:
            ctk.CTkLabel(cont, text="Sem dados disponíveis", text_color="gray").pack(pady=20)
            return
        agrup = defaultdict(float)
        for r in rows:
            try:
                dt = datetime.strptime(r[4], "%d/%m/%Y")
                agrup[dt.strftime("%Y-%m")] += r[2]
            except:
                pass
        items = sorted(agrup.items())[-6:]
        labels = [datetime.strptime(k, "%Y-%m").strftime("%b/%Y") for k, _ in items]
        valores = [v for _, v in items]
        import matplotlib.cm as cm
        cmap = cm.get_cmap("tab10")
        colors = [cmap(i % 10) for i in range(len(valores))]
        fig = Figure(figsize=(4.5, 3.5), dpi=100)
        ax = fig.add_subplot(111)
        bars = ax.bar(labels, valores, color=colors)
        ax.set_ylabel("R$")
        ax.set_xticklabels(labels, rotation=18, ha="right")
        for bar, val in zip(bars, valores):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 1, f"R$ {val:.0f}",
                    ha="center", fontsize=8)
        canvas = FigureCanvasTkAgg(fig, master=cont)
        canvas.get_tk_widget().pack(pady=6)
        canvas.draw()

    def show_add_expense(self):
        self.clear_main_frame()
        ctk.CTkLabel(self.main_frame, text="Adicionar Despesa",
                     font=ctk.CTkFont(size=24, weight="bold")).pack(pady=14)
        frame = ctk.CTkFrame(self.main_frame)
        frame.pack(pady=10)
        self.entry_desc = ctk.CTkEntry(frame, placeholder_text="Descrição", width=380)
        self.entry_desc.grid(row=0, column=0, padx=8, pady=6)
        self.entry_valor = ctk.CTkEntry(frame, placeholder_text="Valor (R$)", width=160)
        self.entry_valor.grid(row=1, column=0, padx=8, pady=6)
        self.combo_cat = ctk.CTkComboBox(frame, values=self.categorias, width=180)
        self.combo_cat.grid(row=0, column=1, padx=8, pady=6)
        ctk.CTkButton(frame, text="Adicionar Categoria", command=self.add_category,
                      width=120).grid(row=1, column=1, padx=8, pady=6)
        self.date_picker = DateEntry(frame, date_pattern="dd/mm/yyyy", width=14)
        self.date_picker.grid(row=2, column=0, padx=8, pady=6, sticky="w")
        ctk.CTkButton(self.main_frame, text="Salvar", fg_color="#0a84d0",
                      command=self.save_expense).pack(pady=10)

    def add_category(self):
        nova = self.entry_desc.get().strip()
        if not nova:
            messagebox.showwarning("Aviso", "Digite o nome da categoria no campo descrição.")
            return
        if nova not in self.categorias:
            self.categorias.append(nova)
            try:
                self.combo_cat.configure(values=self.categorias)
            except:
                pass
            messagebox.showinfo("OK", f"Categoria '{nova}' adicionada.")
        else:
            messagebox.showinfo("Aviso", "Categoria já existe.")

    def save_expense(self):
        desc = self.entry_desc.get().strip()
        cat = self.combo_cat.get().strip()
        data = self.date_picker.get()
        try:
            valor = float(self.entry_valor.get().replace(",", "."))
        except:
            messagebox.showerror("Erro", "Valor inválido.")
            return
        if not desc or not cat:
            messagebox.showwarning("Aviso", "Preencha todos os campos.")
            return
        self.db.inserir_despesa(desc, valor, cat, data, self.current_user)
        messagebox.showinfo("OK", "Despesa salva!")
        self.show_dashboard()

    def show_list_expenses(self):
        self.clear_main_frame()
        ctk.CTkLabel(self.main_frame, text="Minhas Despesas",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=10)
        filter_frame = ctk.CTkFrame(self.main_frame)
        filter_frame.pack(fill="x", padx=20)
        ctk.CTkLabel(filter_frame, text="Descrição").grid(row=0, column=0, padx=8, pady=6)
        self.search_entry = ctk.CTkEntry(filter_frame, placeholder_text="Buscar...", width=200)
        self.search_entry.grid(row=1, column=0, padx=8, pady=6)
        ctk.CTkLabel(filter_frame, text="Categoria").grid(row=0, column=1, padx=8)
        self.filter_cat = ctk.CTkComboBox(filter_frame, values=["Todas"] + self.categorias, width=150)
        self.filter_cat.set("Todas")
        self.filter_cat.grid(row=1, column=1, padx=8)
        ctk.CTkLabel(filter_frame, text="De").grid(row=0, column=2, padx=8)
        self.filter_from = DateEntry(filter_frame, width=12, date_pattern="dd/mm/yyyy")
        self.filter_from.grid(row=1, column=2, padx=8)
        ctk.CTkLabel(filter_frame, text="Até").grid(row=0, column=3, padx=8)
        self.filter_to = DateEntry(filter_frame, width=12, date_pattern="dd/mm/yyyy")
        self.filter_to.grid(row=1, column=3, padx=8)
        ctk.CTkButton(filter_frame, text="Aplicar", fg_color="#0a84d0",
                      command=self.apply_filters).grid(row=1, column=4, padx=8)
        ctk.CTkButton(filter_frame, text="Limpar",
                      command=self.clear_filters).grid(row=1, column=5, padx=8)

        scroll = ctk.CTkScrollableFrame(self.main_frame, width=980, height=440)
        scroll.pack(padx=12, pady=12, fill="both", expand=True)

        rows = self.get_filtered_rows()
        if not rows:
            ctk.CTkLabel(scroll, text="Nenhuma despesa encontrada.", text_color="gray").pack(pady=20)
            return

        for r in rows:
            _id, desc, valor, categoria, data = r
            card = ctk.CTkFrame(scroll, fg_color="#131920", corner_radius=12)
            card.pack(fill="x", pady=8, padx=10)
            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", padx=14, pady=14)
            ctk.CTkLabel(left, text=desc, font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w")
            ctk.CTkLabel(left, text=f"{categoria} • {data}", text_color="#9ba6b2",
                         font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(6, 0))
            right_value = ctk.CTkLabel(card, text=f"R$ {valor:.2f}",
                                       font=ctk.CTkFont(size=16, weight="bold"),
                                       text_color="#4da6ff")
            right_value.pack(side="right", padx=20, pady=14)
            btns = ctk.CTkFrame(card, fg_color="transparent")
            btns.pack(side="right", pady=14)
            ctk.CTkButton(btns, text="✏️", width=44,
                          command=lambda id=_id: self.open_edit_modal(id)).pack(side="left", padx=4)
            ctk.CTkButton(btns, text="🗑️", width=44, fg_color="#a01c1c",
                          hover_color="#d22a2a",
                          command=lambda id=_id: self.confirm_delete(id)).pack(side="left", padx=4)

    def get_filtered_rows(self):

        rows_full = self.db.listar_despesas(self.current_user)

        q = self.search_entry.get().strip().lower() if hasattr(self, "search_entry") else ""
        cat = self.filter_cat.get() if hasattr(self, "filter_cat") else "Todas"

        filtrado = []
        for r in rows_full:
            _id, desc, val, categoria, data, usuario = r

            if q and q not in desc.lower():
                continue
            if cat != "Todas" and categoria != cat:
                continue
            
            filtrado.append((_id, desc, val, categoria, data))

        return filtrado

    def apply_filters(self):
        self.show_list_expenses()

    def clear_filters(self):
        if hasattr(self, "search_entry"):
            self.search_entry.delete(0, "end")
        if hasattr(self, "filter_cat"):
            self.filter_cat.set("Todas")
        if hasattr(self, "filter_from"):
            self.filter_from.set_date(date.today())
        if hasattr(self, "filter_to"):
            self.filter_to.set_date(date.today())
        self.show_list_expenses()

    def open_edit_modal(self, expense_id):
        self.db.cursor.execute("SELECT * FROM despesas WHERE id=?", (expense_id,))
        row = self.db.cursor.fetchone()
        if not row:
            messagebox.showerror("Erro", "Despesa não encontrada.")
            return
        _id, desc, valor, categoria, data, usuario = row

        modal = ctk.CTkToplevel(self)
        modal.title("Editar Despesa")
        modal.geometry("420x350")
        modal.grab_set()
        frame = ctk.CTkFrame(modal)
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        entry_desc = ctk.CTkEntry(frame, placeholder_text="Descrição")
        entry_desc.pack(fill="x", pady=6)
        entry_desc.insert(0, desc)
        entry_valor = ctk.CTkEntry(frame, placeholder_text="Valor")
        entry_valor.pack(fill="x", pady=6)
        entry_valor.insert(0, f"{valor:.2f}")
        combo = ctk.CTkComboBox(frame, values=self.categorias)
        combo.pack(fill="x", pady=6)
        combo.set(categoria)
        d = DateEntry(frame, date_pattern="dd/mm/yyyy")
        d.pack(fill="x", pady=6)
        try:
            d.set_date(datetime.strptime(data, "%d/%m/%Y"))
        except:
            pass

        def salvar():
            new_desc = entry_desc.get().strip()
            new_cat = combo.get()
            new_date = d.get()
            try:
                new_val = float(entry_valor.get().replace(",", "."))
            except:
                messagebox.showerror("Erro", "Valor inválido.")
                return
            self.db.cursor.execute("""
                UPDATE despesas SET descricao=?, valor=?, categoria=?, data=?
                WHERE id=?
            """, (new_desc, new_val, new_cat, new_date, _id))
            self.db.conn.commit()
            messagebox.showinfo("OK", "Despesa atualizada.")
            modal.destroy()
            self.show_list_expenses()

        ctk.CTkButton(frame, text="Salvar alterações", command=salvar).pack(pady=12)

    def confirm_delete(self, expense_id):
        if not messagebox.askyesno("Excluir", "Deseja excluir esta despesa?"):
            return
        self.db.cursor.execute("DELETE FROM despesas WHERE id=?", (expense_id,))
        self.db.conn.commit()
        self.show_list_expenses()

    def show_pizza_chart(self):
        self.clear_main_frame()
        dados = self.db.listar_categorias_totais(self.current_user)
        ctk.CTkLabel(self.main_frame, text="Distribuição por Categoria",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=10)
        if not dados:
            ctk.CTkLabel(self.main_frame, text="Sem dados", text_color="gray").pack()
            return
        categorias = [d[0] for d in dados]
        valores = [d[1] for d in dados]
        fig = Figure(figsize=(6, 4), dpi=100)
        ax = fig.add_subplot(111)
        ax.pie(valores, labels=categorias, autopct='%1.1f%%', startangle=90)
        ax.set_axis_off()
        canvas = FigureCanvasTkAgg(fig, master=self.main_frame)
        canvas.get_tk_widget().pack(pady=6)
        canvas.draw()

    def show_bar_chart(self):
        self.clear_main_frame()
        rows = self.db.listar_despesas(self.current_user)
        ctk.CTkLabel(self.main_frame, text="Gastos Mensais",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=10)
        if not rows:
            ctk.CTkLabel(self.main_frame, text="Sem dados", text_color="gray").pack()
            return
        agrup = defaultdict(float)
        for r in rows:
            try:
                dt = datetime.strptime(r[4], "%d/%m/%Y")
                agrup[dt.strftime("%Y-%m")] += r[2]
            except:
                pass
        items = sorted(agrup.items())
        labels = [datetime.strptime(k, "%Y-%m").strftime("%b %Y") for k, _ in items]
        valores = [v for _, v in items]
        import matplotlib.cm as cm
        cmap = cm.get_cmap("tab10")
        colors = [cmap(i % 10) for i in range(len(valores))]
        fig = Figure(figsize=(6, 4), dpi=100)
        ax = fig.add_subplot(111)
        bars = ax.bar(labels, valores, color=colors)
        ax.set_ylabel("R$")
        ax.set_xticklabels(labels, rotation=22, ha="right")
        for bar, val in zip(bars, valores):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 1, f"R$ {val:.2f}",
                    ha="center", fontsize=8)
        canvas = FigureCanvasTkAgg(fig, master=self.main_frame)
        canvas.get_tk_widget().pack(pady=6)
        canvas.draw()

    def fade_in(self, func):
        func()


if __name__ == "__main__":
    App().mainloop()
