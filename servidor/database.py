import sqlite3
from pathlib import Path
from .seguranca import gerar_hash


CAMINHO_BANCO = Path(__file__).parent / "database" / "securelab.db"

CONTAS_SINTETICAS_INICIAIS = (
    ("usuario_teste_01", "SenhaLab123!"),
    ("usuario_lab_02", "SecureLabTeste02!"),
    ("usuario_lab_03", "SecureLabTeste03!"),
    ("usuario_lab_04", "0123"),
    ("usuario_lab_05", "0062"),
    ("usuario_lab_06", "0023"),
    ("usuario_lab_07", "0013"),
    ("usuario_lab_08", "1234"),
    ("usuario_lab_09", "4321"),
    ("usuario_lab_10", "1111"),
)


def conectar():
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.row_factory = sqlite3.Row

    return conexao


def inicializar_banco():
    CAMINHO_BANCO.parent.mkdir(parents=True, exist_ok=True)
    conexao = conectar()

    try:
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS contas_teste (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                ativa INTEGER NOT NULL DEFAULT 1,
                criada_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                sintetica INTEGER NOT NULL DEFAULT 1
                    CHECK (sintetica IN (0, 1))
            )
        """)

        colunas_contas = {
            coluna["name"]
            for coluna in conexao.execute(
                "PRAGMA table_info(contas_teste)"
            )
        }
        if "sintetica" not in colunas_contas:
            conexao.execute("""
                ALTER TABLE contas_teste
                ADD COLUMN sintetica INTEGER NOT NULL DEFAULT 1
                    CHECK (sintetica IN (0, 1))
            """)

        conexao.execute("""
            CREATE TABLE IF NOT EXISTS experimentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo TEXT NOT NULL,
                modo TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pendente',
                iniciado_em TEXT,
                finalizado_em TEXT
            )
        """)

        conexao.execute("""
            CREATE TABLE IF NOT EXISTS tentativas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                experimento_id INTEGER NOT NULL,
                conta_id INTEGER,
                username_informado TEXT NOT NULL,
                resultado TEXT NOT NULL,
                motivo TEXT,
                duracao_ms REAL,
                realizada_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (experimento_id) REFERENCES experimentos(id),
                FOREIGN KEY (conta_id) REFERENCES contas_teste(id)
            )
        """)

        for username, senha in CONTAS_SINTETICAS_INICIAIS:
            _inserir_conta_sintetica(conexao, username, senha)

        conexao.commit()

    finally:
        conexao.close()


def _inserir_conta_sintetica(conexao, username, senha):
    existente = conexao.execute(
        "SELECT 1 FROM contas_teste WHERE username = ?",
        (username,),
    ).fetchone()
    if existente is not None:
        return False

    cursor = conexao.execute(
        """
        INSERT INTO contas_teste (username, password_hash, sintetica)
        VALUES (?, ?, 1)
        ON CONFLICT(username) DO NOTHING
        """,
        (username, gerar_hash(senha))
    )
    return cursor.rowcount == 1


def criar_conta_teste(username, senha):
    conexao = conectar()

    try:
        criada = _inserir_conta_sintetica(conexao, username, senha)
        conexao.commit()
        return criada

    finally:
        conexao.close()


def buscar_conta(username):
    conexao = conectar()

    try:
        conta = conexao.execute(
            """
            SELECT id, username, password_hash, ativa
            FROM contas_teste
            WHERE username = ?
            """,
            (username,)
        ).fetchone()

        return conta

    finally:
        conexao.close()


def listar_contas_sinteticas():
    conexao = conectar()

    try:
        contas = conexao.execute(
            """
            SELECT id, username, sintetica
            FROM contas_teste
            WHERE sintetica = 1
            ORDER BY username
            """
        ).fetchall()

        return [
            {
                "id": conta["id"],
                "username": conta["username"],
                "sintetica": bool(conta["sintetica"]),
            }
            for conta in contas
        ]

    finally:
        conexao.close()
