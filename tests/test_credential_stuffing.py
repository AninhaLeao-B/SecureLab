import unittest
from unittest.mock import patch

from cliente.simulacoes.credential_stuffing import (
    executar_credential_stuffing,
)


class CredentialStuffingCompatibilityTestCase(unittest.TestCase):
    @patch("cliente.simulacoes.credential_stuffing.ClienteHTTP")
    def test_preserva_o_limite_original_de_vinte_credenciais(
        self,
        criar_cliente,
    ):
        cliente = criar_cliente.return_value
        cliente.autenticar.return_value = {
            "sucesso": False,
            "status_code": 401,
            "tempo_resposta": 0.01,
            "erro": None,
        }
        credenciais = [
            {"usuario": f"usuario-{numero}", "senha": f"senha-{numero}"}
            for numero in range(25)
        ]

        resultados = executar_credential_stuffing(credenciais)

        self.assertEqual(len(resultados), 20)
        self.assertEqual(cliente.autenticar.call_count, 20)
        self.assertEqual(cliente.aguardar_intervalo.call_count, 19)
        cliente.encerrar.assert_called_once_with()
