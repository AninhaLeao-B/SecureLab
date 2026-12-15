import importlib
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from servidor import database
from servidor.seguranca import gerar_hash, verificar_senha


with patch.dict(os.environ, {"SECRET_KEY": "chave-apenas-para-testes"}):
    with patch("dotenv.load_dotenv"):
        servidor_app = importlib.import_module("servidor.app")


class ContasSinteticasTestCase(unittest.TestCase):
    def setUp(self):
        self.diretorio_temporario = tempfile.TemporaryDirectory()
        caminho_banco = Path(self.diretorio_temporario.name) / "teste.db"
        self.patch_caminho_banco = patch.object(
            database,
            "CAMINHO_BANCO",
            caminho_banco,
        )
        self.patch_caminho_banco.start()

        database.inicializar_banco()
        self.cliente = servidor_app.app.test_client()

    def tearDown(self):
        self.patch_caminho_banco.stop()
        self.diretorio_temporario.cleanup()

    def test_cadastra_conta_sintetica(self):
        criada = database.criar_conta_teste(
            "usuario_lab_extra",
            "SenhaFicticiaExtra!",
        )

        conta = database.buscar_conta("usuario_lab_extra")
        conexao = database.conectar()
        try:
            registro = conexao.execute(
                """
                SELECT sintetica
                FROM contas_teste
                WHERE username = ?
                """,
                ("usuario_lab_extra",),
            ).fetchone()
        finally:
            conexao.close()

        self.assertTrue(criada)
        self.assertEqual(conta["username"], "usuario_lab_extra")
        self.assertEqual(registro["sintetica"], 1)
        self.assertTrue(
            verificar_senha("SenhaFicticiaExtra!", conta["password_hash"])
        )

    def test_cadastro_repetido_nao_duplica_ou_troca_senha(self):
        database.criar_conta_teste("usuario_lab_repetido", "SenhaOriginal!")
        hash_original = database.buscar_conta(
            "usuario_lab_repetido"
        )["password_hash"]

        criada_novamente = database.criar_conta_teste(
            "usuario_lab_repetido",
            "SenhaDiferente!",
        )
        conta = database.buscar_conta("usuario_lab_repetido")

        self.assertFalse(criada_novamente)
        self.assertEqual(conta["password_hash"], hash_original)
        self.assertTrue(verificar_senha("SenhaOriginal!", hash_original))
        self.assertFalse(verificar_senha("SenhaDiferente!", hash_original))

    def test_inicializacao_preserva_conta_legada_e_hash(self):
        conta_legada = "usuario_teste_01"
        hash_original = gerar_hash("SenhaLegadaPreservada!")
        caminho_legado = (
            Path(self.diretorio_temporario.name) / "legado.db"
        )

        with patch.object(database, "CAMINHO_BANCO", caminho_legado):
            conexao = sqlite3.connect(caminho_legado)
            try:
                conexao.execute("""
                    CREATE TABLE contas_teste (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT NOT NULL UNIQUE,
                        password_hash TEXT NOT NULL,
                        ativa INTEGER NOT NULL DEFAULT 1,
                        criada_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conexao.execute(
                    """
                    INSERT INTO contas_teste (username, password_hash)
                    VALUES (?, ?)
                    """,
                    (conta_legada, hash_original),
                )
                conexao.commit()
            finally:
                conexao.close()

            database.inicializar_banco()
            conta = database.buscar_conta(conta_legada)
            conexao = database.conectar()
            try:
                registro = conexao.execute(
                    """
                    SELECT sintetica
                    FROM contas_teste
                    WHERE username = ?
                    """,
                    (conta_legada,),
                ).fetchone()
            finally:
                conexao.close()

        self.assertEqual(conta["password_hash"], hash_original)
        self.assertEqual(registro["sintetica"], 1)
        self.assertTrue(verificar_senha("SenhaLegadaPreservada!", hash_original))

    def test_lista_retorna_apenas_contas_sinteticas_sem_hash(self):
        conexao = database.conectar()
        conexao.execute(
            """
            INSERT INTO contas_teste (username, password_hash, sintetica)
            VALUES (?, ?, 0)
            """,
            ("conta_nao_sintetica", gerar_hash("NaoExpor!")),
        )
        conexao.commit()
        conexao.close()

        contas = database.listar_contas_sinteticas()
        nomes = {conta["username"] for conta in contas}

        self.assertIn("usuario_teste_01", nomes)
        self.assertIn("usuario_lab_02", nomes)
        self.assertIn("usuario_lab_03", nomes)
        self.assertNotIn("conta_nao_sintetica", nomes)
        for conta in contas:
            self.assertEqual(set(conta), {"id", "username", "sintetica"})
            self.assertIs(conta["sintetica"], True)

    def test_endpoint_expoe_somente_campos_seguros(self):
        resposta = self.cliente.get("/api/contas-sinteticas")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.mimetype, "application/json")
        self.assertTrue(resposta.json)
        for conta in resposta.json:
            self.assertEqual(set(conta), {"id", "username", "sintetica"})

    def test_login_normal_continua_validando_senha_e_sessao(self):
        resposta = self.cliente.post(
            "/",
            data={
                "username": "usuario_teste_01",
                "password": "SenhaLab123!",
            },
        )

        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(resposta.location, "/boas-vindas")
        self.assertEqual(
            self.cliente.get("/boas-vindas").status_code,
            200,
        )

        self.cliente.post("/sair")
        resposta_senha_incorreta = self.cliente.post(
            "/",
            data={
                "username": "usuario_teste_01",
                "password": "SenhaIncorreta!",
            },
        )

        self.assertEqual(resposta_senha_incorreta.status_code, 200)
        self.assertEqual(
            self.cliente.get("/boas-vindas").status_code,
            302,
        )


if __name__ == "__main__":
    unittest.main()
