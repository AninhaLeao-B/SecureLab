from queue import Empty
import unittest
from unittest.mock import MagicMock, Mock, patch

import requests

from cliente.interface.janela_principal import JanelaPrincipal


class ValidacaoContasSinteticasTestCase(unittest.TestCase):
    def test_retorna_apenas_contas_identificadas_como_sinteticas(self):
        dados = [
            {"id": 1, "username": "usuario_lab_01", "sintetica": True},
            {"id": 2, "username": "usuario_nao_lab", "sintetica": False},
        ]

        contas = JanelaPrincipal.validar_contas_sinteticas(dados)

        self.assertEqual(
            contas,
            [{"id": 1, "username": "usuario_lab_01"}],
        )

    def test_retorna_lista_vazia_quando_nao_ha_contas_sinteticas(self):
        self.assertEqual(
            JanelaPrincipal.validar_contas_sinteticas([]),
            [],
        )
        self.assertEqual(
            JanelaPrincipal.validar_contas_sinteticas(
                [{"id": 2, "username": "usuario_comum", "sintetica": False}]
            ),
            [],
        )

    def test_rejeita_resposta_ou_campos_invalidos(self):
        respostas_invalidas = (
            {},
            [{"id": 1, "username": "usuario_lab_01"}],
            [{"id": True, "username": "usuario_lab_01", "sintetica": True}],
            [{"id": 1, "username": " ", "sintetica": True}],
            [{"id": 1, "username": "usuario_lab_01", "sintetica": 1}],
            [
                {
                    "id": 1,
                    "username": "usuario_lab_01",
                    "sintetica": True,
                    "password_hash": "nao deve ser aceito",
                }
            ],
        )

        for resposta in respostas_invalidas:
            with self.subTest(resposta=resposta):
                with self.assertRaises(ValueError):
                    JanelaPrincipal.validar_contas_sinteticas(resposta)

    def test_rejeita_duplicatas_sinteticas(self):
        dados = [
            {"id": 1, "username": "usuario_lab_01", "sintetica": True},
            {"id": 1, "username": "usuario_lab_02", "sintetica": True},
        ]

        with self.assertRaises(ValueError):
            JanelaPrincipal.validar_contas_sinteticas(dados)


class ConsultaContasSinteticasTestCase(unittest.TestCase):
    def criar_janela_para_consulta(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.encerrando = False
        janela.fila_interface = Mock()
        return janela

    @patch("cliente.interface.janela_principal.URL_SERVIDOR", "http://localhost:5000/")
    def test_falha_de_conexao_e_enviada_a_fila(self):
        janela = self.criar_janela_para_consulta()

        with patch(
            "cliente.interface.janela_principal.requests.get",
            side_effect=requests.ConnectionError,
        ):
            janela.consultar_contas_sinteticas()

        mensagem = janela.fila_interface.put.call_args.args[0]
        self.assertEqual(mensagem[0], "contas_indisponiveis")
        self.assertIn("Servidor local indisponível", mensagem[1])

    @patch("cliente.interface.janela_principal.URL_SERVIDOR", "http://localhost:5000/")
    def test_status_http_diferente_de_200_e_rejeitado(self):
        janela = self.criar_janela_para_consulta()
        resposta = Mock(status_code=503)

        with patch(
            "cliente.interface.janela_principal.requests.get",
            return_value=resposta,
        ):
            janela.consultar_contas_sinteticas()

        mensagem = janela.fila_interface.put.call_args.args[0]
        self.assertEqual(mensagem[0], "contas_resposta_invalida")
        self.assertIn("HTTP 503", mensagem[1])
        resposta.json.assert_not_called()

    @patch("cliente.interface.janela_principal.URL_SERVIDOR", "http://localhost:5000/")
    def test_json_invalido_e_rejeitado(self):
        janela = self.criar_janela_para_consulta()
        resposta = Mock(status_code=200)
        resposta.json.side_effect = ValueError("JSON inválido")

        with patch(
            "cliente.interface.janela_principal.requests.get",
            return_value=resposta,
        ):
            janela.consultar_contas_sinteticas()

        mensagem = janela.fila_interface.put.call_args.args[0]
        self.assertEqual(mensagem[0], "contas_resposta_invalida")
        self.assertIn("lista de contas inválida", mensagem[1])

    @patch("cliente.interface.janela_principal.URL_SERVIDOR", "http://localhost:5000/")
    def test_consulta_bem_sucedida_nao_solicita_senhas_ou_hashes(self):
        janela = self.criar_janela_para_consulta()
        resposta = Mock(
            status_code=200,
            json=Mock(
                return_value=[
                    {"id": 7, "username": "usuario_lab_07", "sintetica": True}
                ]
            ),
        )

        with patch(
            "cliente.interface.janela_principal.requests.get",
            return_value=resposta,
        ) as get:
            janela.consultar_contas_sinteticas()

        get.assert_called_once_with(
            "http://localhost:5000/api/contas-sinteticas",
            timeout=unittest.mock.ANY,
        )
        argumentos = get.call_args.kwargs
        self.assertFalse({"auth", "data", "json", "params"} & argumentos.keys())
        self.assertEqual(
            janela.fila_interface.put.call_args.args[0],
            (
                "contas_carregadas",
                [{"id": 7, "username": "usuario_lab_07"}],
            ),
        )

    def test_carregamento_usa_thread_sem_iniciar_servidor(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.encerrando = False
        janela.carregando_contas_sinteticas = False
        janela.botao_atualizar_contas = Mock()
        janela.status_contas = Mock()
        janela.cor_azul = "#38bdf8"
        thread = Mock()

        with (
            patch(
                "cliente.interface.janela_principal.threading.Thread",
                return_value=thread,
            ) as criar_thread,
            patch("cliente.interface.janela_principal.subprocess.Popen") as iniciar_servidor,
        ):
            janela.carregar_contas_sinteticas()

        criar_thread.assert_called_once_with(
            target=janela.consultar_contas_sinteticas,
            daemon=True,
        )
        thread.start.assert_called_once_with()
        iniciar_servidor.assert_not_called()
        self.assertTrue(janela.carregando_contas_sinteticas)
        janela.botao_atualizar_contas.config.assert_called_once_with(state="disabled")

    @patch("cliente.interface.janela_principal.URL_SERVIDOR", "http://localhost:5000/")
    def test_resultado_tardio_apos_encerramento_nao_atualiza_interface(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.encerrando = False
        janela.carregando_contas_sinteticas = False
        janela.botao_atualizar_contas = Mock()
        janela.status_contas = Mock()
        janela.cor_azul = "#38bdf8"
        janela.fila_interface = Mock()
        janela.janela = Mock()
        thread = Mock()

        with patch(
            "cliente.interface.janela_principal.threading.Thread",
            return_value=thread,
        ) as criar_thread:
            janela.carregar_contas_sinteticas()

        janela.botao_atualizar_contas.reset_mock()
        janela.status_contas.reset_mock()
        janela.encerrando = True
        consulta_pendente = criar_thread.call_args.kwargs["target"]
        resposta = Mock(
            status_code=200,
            json=Mock(
                return_value=[
                    {"id": 8, "username": "usuario_lab_08", "sintetica": True}
                ]
            ),
        )
        with patch(
            "cliente.interface.janela_principal.requests.get",
            return_value=resposta,
        ):
            consulta_pendente()

        janela.fila_interface.put.assert_not_called()
        janela.botao_atualizar_contas.config.assert_not_called()
        janela.status_contas.config.assert_not_called()

        janela.fila_interface.get_nowait.side_effect = Empty
        janela.processar_fila()
        janela.fila_interface.get_nowait.assert_not_called()
        janela.janela.after.assert_not_called()


class EstadoCarregamentoContasSinteticasTestCase(unittest.TestCase):
    def criar_janela(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.encerrando = False
        janela.carregando_contas_sinteticas = True
        janela.botao_atualizar_contas = Mock()
        janela.status_contas = Mock()
        janela.seletor_contas = MagicMock()
        janela.conta_sintetica_var = Mock()
        janela.conta_sintetica_id = None
        janela.conta_sintetica_username = None
        janela.contas_sinteticas = []
        janela.cor_azul = "#38bdf8"
        janela.cor_verde = "#14b8a6"
        return janela

    def test_sucesso_restaura_estado_e_botao(self):
        janela = self.criar_janela()

        janela.finalizar_carregamento_contas(
            [{"id": 9, "username": "usuario_lab_09"}]
        )

        self.assertFalse(janela.carregando_contas_sinteticas)
        janela.botao_atualizar_contas.config.assert_called_once_with(state="normal")
        janela.seletor_contas.__setitem__.assert_called_once_with(
            "values",
            ("usuario_lab_09",),
        )

    def test_falha_restaura_estado_e_botao(self):
        janela = self.criar_janela()

        janela.falha_carregamento_contas("Servidor indisponível")

        self.assertFalse(janela.carregando_contas_sinteticas)
        janela.botao_atualizar_contas.config.assert_called_once_with(state="normal")
        janela.seletor_contas.__setitem__.assert_called_once_with("values", ())
        janela.status_contas.config.assert_called_once()


if __name__ == "__main__":
    unittest.main()
