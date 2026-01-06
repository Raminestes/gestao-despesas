import sqlite3

class Database:
    def __init__(self):
        self.conn = sqlite3.connect("despesas.db")
        self.cursor = self.conn.cursor()
        self._create_tables()

    def _create_tables(self):
        
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS despesas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            descricao TEXT NOT NULL,
            valor REAL NOT NULL,
            categoria TEXT NOT NULL,
            data TEXT NOT NULL,
            usuario TEXT
        )
        """)

        self.cursor.execute("PRAGMA table_info(despesas)")
        colunas = [col[1] for col in self.cursor.fetchall()]
        if "usuario" not in colunas:
            self.cursor.execute("ALTER TABLE despesas ADD COLUMN usuario TEXT")

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT
        )
        """)

        self.conn.commit()

    def inserir_despesa(self, descricao, valor, categoria, data, usuario):
        self.cursor.execute(
            "INSERT INTO despesas (descricao, valor, categoria, data, usuario) VALUES (?, ?, ?, ?, ?)",
            (descricao, valor, categoria, data, usuario)
        )
        self.conn.commit()

    def listar_despesas(self, usuario):
        self.cursor.execute(
            "SELECT * FROM despesas WHERE usuario = ? ORDER BY id DESC",
            (usuario,)
        )
        return self.cursor.fetchall()

    def listar_categorias_totais(self, usuario):
        self.cursor.execute(
            "SELECT categoria, SUM(valor) FROM despesas WHERE usuario = ? GROUP BY categoria",
            (usuario,)
        )
        return self.cursor.fetchall()
    
    def total_geral(self, usuario):
        self.cursor.execute(
            "SELECT SUM(valor) FROM despesas WHERE usuario = ?",
            (usuario,)
        )
        result = self.cursor.fetchone()
        return result[0] if result[0] is not None else 0
