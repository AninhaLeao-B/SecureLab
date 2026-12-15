import importlib
import os
import time
import unittest
from unittest.mock import Mock, patch

import requests

from cliente.comunicacao import ClienteHTTP


with patch.dict(os.environ, {"SECRET_KEY": "chave-apenas-para-testes"}):
    with patch("dotenv.load_dotenv"):
        servidor_app = importlib.import_module("servidor.app")


class TransferenciaSessaoServidorTestCase(unittest.TestCase):
    def setUp(self):
        servidor_app._tokens_transferencia.clear()
        servidor_app.app.config["TESTING"] = True
        self.cliente = servidor_app.app.test_client()

    def tearDown(self):
        servidor_app._tokens_transferencia.clear()

    def autenticar_sessao_teste(self, cliente=None):
        cliente = cliente or self.cliente
        with cliente.session_transaction() as sessao:
            sessao["usuario"] = "usuario_lab_02"

    def emitir_token(self):
        self.autenticar_sessao_teste()
        resposta = self.cliente.post("/api/token-transferencia")
        self.assertEqual(resposta.status_code, 200)
        return resposta.json["token"]

    def test_emissao_sem_autenticacao_e_negada(self):
        resposta = self.cliente.post("/api/token-transferencia")

        self.assertEqual(resposta.status_code, 401)
        self.assertEqual(servidor_app._tokens_transferencia, {})

    def test_emissao_autenticada_cria_token_temporario(self):
        self.autenticar_sessao_teste()

        with patch.object(
            servidor_app.secrets,
            "token_urlsafe",
            return_value="token-ficticio",
        ) as gerar_token:
            resposta = self.cliente.post("/api/token-transferencia")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json, {"token": "token-ficticio"})
        gerar_token.assert_called_once_with(32)
        self.assertEqual(
            servidor_app._tokens_transferencia["token-ficticio"]["usuario"],
            "usuario_lab_02",
        )

    def test_consumo_valido_estabelece_sessao_e_redireciona(self):
        token = self.emitir_token()
        navegador = servidor_app.app.test_client()

        resposta = navegador.get(f"/transferir-sessao/{token}")

        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(resposta.location, "/boas-vindas")
        self.assertEqual(navegador.get("/boas-vindas").status_code, 200)

    def test_token_expirado_e_rejeitado(self):
        token = "token-expirado"
        servidor_app._tokens_transferencia[token] = {
            "usuario": "usuario_lab_02",
            "expira_em": time.monotonic() - 1,
        }

        resposta = self.cliente.get(f"/transferir-sessao/{token}")

        self.assertEqual(resposta.status_code, 410)
        self.assertNotIn(token, servidor_app._tokens_transferencia)

    def test_token_reutilizado_e_rejeitado(self):
        token = self.emitir_token()
        primeiro_navegador = servidor_app.app.test_client()
        segundo_navegador = servidor_app.app.test_client()

        primeira_resposta = primeiro_navegador.get(
            f"/transferir-sessao/{token}"
        )
        segunda_resposta = segundo_navegador.get(
            f"/transferir-sessao/{token}"
        )

        self.assertEqual(primeira_resposta.status_code, 302)
        self.assertEqual(segunda_resposta.status_code, 404)

    def test_token_inexistente_e_rejeitado(self):
        resposta = self.cliente.get(
            "/transferir-sessao/token-que-nao-existe"
        )

        self.assertEqual(resposta.status_code, 404)


class ClienteTokenTransferenciaTestCase(unittest.TestCase):
    def test_solicita_token_pela_mesma_sessao_http(self):
        sessao = Mock()
        resposta = Mock()
        resposta.json.return_value = {"token": "token-ficticio"}
        sessao.post.return_value = resposta

        with patch(
            "cliente.comunicacao.requests.Session",
            return_value=sessao,
        ) as criar_sessao:
            cliente = ClienteHTTP()
            token = cliente.solicitar_token_transferencia()

        criar_sessao.assert_called_once_with()
        self.assertIs(cliente.sessao, sessao)
        self.assertEqual(token, "token-ficticio")
        sessao.post.assert_called_once()
        self.assertTrue(
            sessao.post.call_args.args[0].endswith(
                "/api/token-transferencia"
            )
        )
        self.assertEqual(
            set(sessao.post.call_args.kwargs),
            {"timeout", "allow_redirects"},
        )
        resposta.raise_for_status.assert_called_once_with()

    def test_preserva_erro_de_conexao(self):
        cliente = ClienteHTTP.__new__(ClienteHTTP)
        cliente.sessao = Mock()
        cliente.sessao.post.side_effect = requests.ConnectionError(
            "conexão indisponível"
        )

        with self.assertRaisesRegex(
            requests.ConnectionError,
            "conexão indisponível",
        ):
            cliente.solicitar_token_transferencia()

    def test_preserva_erro_http(self):
        cliente = ClienteHTTP.__new__(ClienteHTTP)
        cliente.sessao = Mock()
        resposta = Mock()
        resposta.raise_for_status.side_effect = requests.HTTPError(
            "HTTP 403"
        )
        cliente.sessao.post.return_value = resposta

        with self.assertRaisesRegex(requests.HTTPError, "HTTP 403"):
            cliente.solicitar_token_transferencia()


if __name__ == "__main__":
    unittest.main()
