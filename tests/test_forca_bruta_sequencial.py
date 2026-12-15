import unittest
from unittest.mock import call, patch

from cliente import configuracao
from cliente.app import SENHAS_TESTE
from cliente.comunicacao import ClienteHTTP
from cliente.simulacoes.forca_bruta import (
    executar_forca_bruta,
    gerar_senhas_numericas,
)


class GeradorSenhasNumericasTestCase(unittest.TestCase):
    def test_sequencia_cobre_0000_a_0129_com_zeros_a_esquerda(self):
        senhas = list(gerar_senhas_numericas())
        esperadas = [f"{numero:04d}" for numero in range(130)]

        self.assertEqual(len(senhas), 130)
        self.assertEqual(senhas, esperadas)
        self.assertEqual(senhas[0], "0000")
        self.assertEqual(senhas[-1], "0129")
        self.assertTrue(all(isinstance(senha, str) for senha in senhas))
        self.assertTrue(all(len(senha) == 4 for senha in senhas))
        self.assertEqual(SENHAS_TESTE, tuple(senhas))

    def test_configuracao_mantem_limite_e_intervalo_definidos(self):
        self.assertEqual(configuracao.LIMITE_TENTATIVAS, 130)
        self.assertEqual(configuracao.INTERVALO_ENTRE_TENTATIVAS, 1.0)

    @patch("cliente.comunicacao.time.sleep")
    def test_intervalo_http_usa_um_segundo_configurado(self, dormir):
        cliente = ClienteHTTP()
        try:
            cliente.aguardar_intervalo()
        finally:
            cliente.encerrar()

        dormir.assert_called_once_with(1.0)


class ForcaBrutaSequencialTestCase(unittest.TestCase):
    @patch("cliente.simulacoes.forca_bruta.ClienteHTTP")
    def test_motor_nao_consume_ou_requisita_acima_do_limite(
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
        consumidas = []
        tentativas_notificadas = []
        progresso = []

        def gerar_candidatas():
            for numero in range(1000):
                consumidas.append(numero)
                yield f"{numero:04d}"

        resultados = executar_forca_bruta(
            "usuario_lab_01",
            gerar_candidatas(),
            ao_concluir=lambda concluidas, total: progresso.append(
                (concluidas, total)
            ),
            ao_tentar=tentativas_notificadas.append,
        )

        esperadas = [f"{numero:04d}" for numero in range(130)]
        self.assertEqual(consumidas, list(range(130)))
        self.assertEqual(
            [tentativa["senha_testada"] for tentativa in resultados],
            esperadas,
        )
        self.assertEqual(
            [tentativa["senha_testada"] for tentativa in tentativas_notificadas],
            esperadas,
        )
        self.assertEqual(progresso, [(numero, 130) for numero in range(1, 131)])
        self.assertEqual(cliente.autenticar.call_count, 130)
        self.assertEqual(cliente.aguardar_intervalo.call_count, 129)
        cliente.encerrar.assert_called_once_with()

    @patch("cliente.simulacoes.forca_bruta.ClienteHTTP")
    def test_encontra_senha_sequencial_e_preserva_transferencia(
        self,
        criar_cliente,
    ):
        cliente = criar_cliente.return_value

        def autenticar(_usuario, senha):
            sucesso = senha == "0003"
            return {
                "sucesso": sucesso,
                "status_code": 302 if sucesso else 401,
                "tempo_resposta": 0.01,
                "erro": None,
            }

        cliente.autenticar.side_effect = autenticar
        cliente.solicitar_token_transferencia.return_value = "token-unico"

        resultados = executar_forca_bruta(
            "usuario_lab_01",
            gerar_senhas_numericas(),
        )

        self.assertEqual(
            [tentativa["senha_testada"] for tentativa in resultados],
            ["0000", "0001", "0002", "0003"],
        )
        self.assertEqual(
            resultados[-1]["token_transferencia"],
            "token-unico",
        )
        cliente.solicitar_token_transferencia.assert_called_once_with()
        self.assertLess(
            cliente.mock_calls.index(call.solicitar_token_transferencia()),
            cliente.mock_calls.index(call.encerrar()),
        )
        cliente.encerrar.assert_called_once_with()
