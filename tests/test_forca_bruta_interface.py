from queue import Queue
from threading import Event
import unittest
from unittest.mock import Mock, call, patch

import requests
from cliente.interface.janela_principal import JanelaPrincipal
from cliente.simulacoes.forca_bruta import executar_forca_bruta


class ForcaBrutaCallbackTestCase(unittest.TestCase):
    @patch("cliente.simulacoes.forca_bruta.LIMITE_TENTATIVAS", 2)
    @patch("cliente.simulacoes.forca_bruta.ClienteHTTP")
    def test_registra_senha_testada_e_preserva_callback_de_progresso(
        self,
        criar_cliente,
    ):
        cliente = criar_cliente.return_value
        cliente.autenticar.side_effect = [
            {
                "sucesso": False,
                "status_code": 401,
                "tempo_resposta": 0.01,
                "erro": None,
            },
            {
                "sucesso": True,
                "status_code": 200,
                "tempo_resposta": 0.02,
                "erro": None,
            },
        ]
        cliente.solicitar_token_transferencia.return_value = "token-unico"
        tentativas_notificadas = []
        progresso = []

        resultados = executar_forca_bruta(
            "usuario_lab_01",
            ["candidato-lab-01", "candidato-lab-02"],
            ao_concluir=lambda concluida, total: progresso.append(
                (concluida, total)
            ),
            ao_tentar=tentativas_notificadas.append,
        )

        self.assertEqual(
            [tentativa["senha_testada"] for tentativa in resultados],
            ["candidato-lab-01", "candidato-lab-02"],
        )
        resultados_notificados = [
            {
                chave: valor
                for chave, valor in tentativa.items()
                if chave not in ("token_transferencia", "erro_transferencia")
            }
            for tentativa in resultados
        ]
        self.assertEqual(tentativas_notificadas, resultados_notificados)
        self.assertEqual(progresso, [(1, 2), (2, 2)])
        self.assertEqual(
            resultados[1]["token_transferencia"],
            "token-unico",
        )
        self.assertIsNone(resultados[1]["erro_transferencia"])
        cliente.solicitar_token_transferencia.assert_called_once_with()
        self.assertLess(
            cliente.mock_calls.index(call.solicitar_token_transferencia()),
            cliente.mock_calls.index(call.encerrar()),
        )
        cliente.aguardar_intervalo.assert_called_once_with()
        cliente.encerrar.assert_called_once_with()

    @patch("cliente.simulacoes.forca_bruta.ClienteHTTP")
    def test_falha_ao_emitir_token_nao_apaga_autenticacao_bem_sucedida(
        self,
        criar_cliente,
    ):
        cliente = criar_cliente.return_value
        cliente.autenticar.return_value = {
            "sucesso": True,
            "status_code": 302,
            "tempo_resposta": 0.01,
            "erro": None,
        }
        cliente.solicitar_token_transferencia.side_effect = (
            requests.ConnectionError("servidor indisponível")
        )

        resultados = executar_forca_bruta(
            "usuario_lab_01",
            ["candidato-lab-01"],
        )

        self.assertEqual(len(resultados), 1)
        self.assertTrue(resultados[0]["sucesso"])
        self.assertEqual(resultados[0]["status_code"], 302)
        self.assertIsNone(resultados[0]["token_transferencia"])
        self.assertIn(
            "servidor indisponível",
            resultados[0]["erro_transferencia"],
        )
        cliente.encerrar.assert_called_once_with()

    @patch("cliente.simulacoes.forca_bruta.ClienteHTTP")
    def test_cancelamento_entre_tentativas_interrompe_e_fecha_sessao(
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
        cancelamento = Event()
        cancelamento_observado = Mock()
        progresso = []

        def solicitar_cancelamento(_tentativa):
            cancelamento.set()

        resultados = executar_forca_bruta(
            "usuario_lab_01",
            ["candidato-lab-01", "candidato-lab-02"],
            ao_concluir=lambda concluidas, total: progresso.append(
                (concluidas, total)
            ),
            ao_tentar=solicitar_cancelamento,
            cancelamento=cancelamento,
            ao_cancelar=cancelamento_observado,
        )

        self.assertEqual(len(resultados), 1)
        cliente.autenticar.assert_called_once_with(
            "usuario_lab_01",
            "candidato-lab-01",
        )
        self.assertEqual(progresso, [(1, 2)])
        cliente.aguardar_intervalo.assert_not_called()
        cliente.encerrar.assert_called_once_with()
        cancelamento_observado.assert_called_once_with()

    @patch("cliente.simulacoes.forca_bruta.ClienteHTTP")
    def test_cancelamento_antes_da_primeira_tentativa_fecha_sessao(
        self,
        criar_cliente,
    ):
        cliente = criar_cliente.return_value
        cancelamento = Event()
        cancelamento.set()
        cancelamento_observado = Mock()

        resultados = executar_forca_bruta(
            "usuario_lab_01",
            ["candidato-lab-01"],
            cancelamento=cancelamento,
            ao_cancelar=cancelamento_observado,
        )

        self.assertEqual(resultados, [])
        cliente.autenticar.assert_not_called()
        cliente.encerrar.assert_called_once_with()
        cancelamento_observado.assert_called_once_with()


class ForcaBrutaInterfaceTestCase(unittest.TestCase):
    def test_nova_simulacao_limpa_a_area_de_resultados(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.simulacao_selecionada = "Força Bruta"
        janela.conta_sintetica_username = "usuario_lab_01"
        janela.simulacao_em_andamento = False
        janela.cancelamento_forca_bruta = Event()
        janela.cancelamento_forca_bruta.set()
        janela.botao_iniciar = Mock()
        janela.botao_cancelar = Mock()
        janela.status_execucao = Mock()
        janela.cor_azul = "#38bdf8"
        janela.area_resultados = Mock()

        with patch(
            "cliente.interface.janela_principal.threading.Thread"
        ) as criar_thread:
            janela.iniciar_simulacao()

        janela.area_resultados.delete.assert_called_once_with("1.0", "end")
        self.assertFalse(janela.cancelamento_forca_bruta.is_set())
        janela.botao_cancelar.config.assert_called_once_with(state="normal")
        criar_thread.return_value.start.assert_called_once_with()

    def test_iniciar_credential_stuffing_mantem_cancelamento_desabilitado(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.simulacao_selecionada = "Credential Stuffing"
        janela.simulacao_em_andamento = False
        janela.cancelamento_forca_bruta = Event()
        janela.botao_iniciar = Mock()
        janela.botao_cancelar = Mock()
        janela.status_execucao = Mock()
        janela.cor_azul = "#38bdf8"
        janela.area_resultados = Mock()

        with patch(
            "cliente.interface.janela_principal.threading.Thread"
        ):
            janela.iniciar_simulacao()

        janela.botao_cancelar.config.assert_called_once_with(
            state="disabled"
        )

    def test_cancelar_simulacao_sinaliza_evento_e_desabilita_botao(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.simulacao_selecionada = "Força Bruta"
        janela.simulacao_em_andamento = True
        janela.cancelamento_forca_bruta = Event()
        janela.botao_cancelar = Mock()
        janela.status_execucao = Mock()
        janela.cor_azul = "#38bdf8"

        janela.cancelar_simulacao()

        self.assertTrue(janela.cancelamento_forca_bruta.is_set())
        janela.botao_cancelar.config.assert_called_once_with(state="disabled")
        janela.status_execucao.config.assert_called_once_with(
            text="Cancelamento solicitado...",
            fg="#38bdf8",
        )

    def test_exibe_resultado_de_falha(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.area_resultados = Mock()

        janela.exibir_tentativa_forca_bruta(
            {
                "numero": 2,
                "senha_testada": "candidato-lab-02",
                "sucesso": False,
            }
        )

        mensagem = janela.area_resultados.insert.call_args.args[1]
        self.assertIn("Tentativa 2", mensagem)
        self.assertIn("candidato-lab-02", mensagem)
        self.assertIn("FALHA", mensagem)
        janela.area_resultados.delete.assert_not_called()

    def test_encaminha_tentativa_pela_fila_e_a_exibe_na_area_existente(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.simulacao_selecionada = "Força Bruta"
        janela.conta_sintetica_username = "usuario_lab_01"
        janela.cancelamento_forca_bruta = Event()
        janela.encerrando = False
        janela.fila_interface = Queue()
        janela.servidor_disponivel = Mock(return_value=True)
        janela.atualizar_progresso = Mock()
        janela.finalizar_simulacao = Mock()
        janela.area_resultados = Mock()
        janela.janela = Mock()
        tentativa = {
            "numero": 1,
            "senha_testada": "candidato-lab-01",
            "sucesso": True,
            "status_code": 200,
            "tempo_resposta": 0.01,
            "erro": None,
            "bloqueada": False,
            "token_transferencia": "token-nao-persistir",
            "erro_transferencia": None,
        }

        def simular_forca_bruta(
            usuario,
            senhas,
            ao_concluir=None,
            ao_tentar=None,
            cancelamento=None,
            ao_cancelar=None,
        ):
            ao_tentar(tentativa)
            ao_concluir(1, 1)
            return [tentativa]

        with (
            patch(
                "cliente.interface.janela_principal.executar_forca_bruta",
                side_effect=simular_forca_bruta,
            ) as executar,
            patch(
                "cliente.interface.janela_principal.calcular_metricas",
                return_value={},
            ),
            patch(
                "cliente.interface.janela_principal.salvar_resultado",
                return_value="resultado.json",
            ) as salvar,
        ):
            janela.executar_simulacao()

        executar.assert_called_once()
        dados_salvos = salvar.call_args.args[1]["tentativas"][0]
        self.assertNotIn("token_transferencia", dados_salvos)
        self.assertIsNone(dados_salvos["erro_transferencia"])
        mensagem_tentativa = janela.fila_interface.get_nowait()
        self.assertEqual(mensagem_tentativa[0], "tentativa_forca_bruta")
        self.assertEqual(mensagem_tentativa[1], tentativa)
        self.assertEqual(janela.fila_interface.get_nowait()[0], "progresso")
        self.assertEqual(janela.fila_interface.get_nowait()[0], "concluido")

        janela.fila_interface.put(mensagem_tentativa)
        JanelaPrincipal.processar_fila(janela)

        janela.area_resultados.insert.assert_called_once_with(
            "end",
            "Tentativa 1 | Senha testada: candidato-lab-01 | SUCESSO\n",
        )
        janela.area_resultados.delete.assert_not_called()
        janela.janela.after.assert_called_once()

    def test_execucao_encaminha_cancelamento_e_enfileira_resultado_parcial(
        self,
    ):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.simulacao_selecionada = "Força Bruta"
        janela.conta_sintetica_username = "usuario_lab_01"
        janela.cancelamento_forca_bruta = Event()
        janela.fila_interface = Queue()
        janela.servidor_disponivel = Mock(return_value=True)
        tentativa = {"sucesso": False}

        def simular_cancelamento(
            usuario,
            senhas,
            ao_concluir=None,
            ao_tentar=None,
            cancelamento=None,
            ao_cancelar=None,
        ):
            self.assertIs(cancelamento, janela.cancelamento_forca_bruta)
            cancelamento.set()
            ao_cancelar()
            return [tentativa]

        with (
            patch(
                "cliente.interface.janela_principal.executar_forca_bruta",
                side_effect=simular_cancelamento,
            ) as executar,
            patch(
                "cliente.interface.janela_principal.calcular_metricas",
                return_value={"total_tentativas": 1},
            ),
            patch(
                "cliente.interface.janela_principal.salvar_resultado",
                return_value="resultado.json",
            ),
        ):
            janela.executar_simulacao()

        executar.assert_called_once()
        self.assertEqual(
            janela.fila_interface.get_nowait(),
            ("cancelado", [tentativa], "resultado.json"),
        )

    def test_fila_encaminha_resultado_cancelado_para_finalizador(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.encerrando = False
        janela.fila_interface = Queue()
        janela.fila_interface.put(("cancelado", [], None))
        janela.finalizar_cancelamento_simulacao = Mock()
        janela.janela = Mock()

        janela.processar_fila()

        janela.finalizar_cancelamento_simulacao.assert_called_once_with(
            [],
            None,
        )
        janela.janela.after.assert_called_once()

    def test_fechar_aplicacao_solicita_cancelamento_de_forca_bruta(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.encerrando = False
        janela.simulacao_em_andamento = True
        janela.simulacao_selecionada = "Força Bruta"
        janela.cancelamento_forca_bruta = Event()
        janela.processo_servidor = None
        janela.janela = Mock()

        janela.fechar_aplicacao()

        self.assertTrue(janela.cancelamento_forca_bruta.is_set())
        janela.janela.destroy.assert_called_once_with()

    def test_resumo_final_acrescenta_sem_apagar_tentativas(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.simulacao_em_andamento = True
        janela.simulacao_selecionada = "Força Bruta"
        janela.botao_iniciar = Mock()
        janela.botao_cancelar = Mock()
        janela.status_execucao = Mock()
        janela.cor_verde = "#14b8a6"
        janela.atualizar_progresso = Mock()
        janela.area_resultados = Mock()
        janela.registrar_evento = Mock()
        metricas = {
            "total_tentativas": 1,
            "sucessos": 1,
            "falhas": 0,
            "bloqueadas": 0,
            "taxa_sucesso": 100.0,
            "taxa_falha": 0.0,
            "tempo_medio_resposta": 0.01,
        }

        janela.finalizar_simulacao([], metricas, "resultado.json")

        janela.area_resultados.delete.assert_not_called()
        texto_acrescentado = janela.area_resultados.insert.call_args.args[1]
        self.assertIn("Total de tentativas: 1", texto_acrescentado)
        self.assertIn("Resultado salvo em:\nresultado.json", texto_acrescentado)

    def test_sucesso_antecipado_mantem_130_como_denominador(self):
        janela = self.criar_janela_para_finalizar()
        metricas = self.metricas_teste()
        metricas["total_tentativas"] = 4

        janela.finalizar_simulacao(
            [{"sucesso": False} for _ in range(3)]
            + [{"sucesso": True}],
            metricas,
            "resultado.json",
        )

        janela.atualizar_progresso.assert_called_once_with(4, 130)
        janela.status_execucao.config.assert_called_with(
            text="Simulação concluída!",
            fg=janela.cor_verde,
        )

    def test_credential_stuffing_mantem_progresso_original(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.simulacao_em_andamento = True
        janela.simulacao_selecionada = "Credential Stuffing"
        janela.botao_iniciar = Mock()
        janela.botao_cancelar = Mock()
        janela.status_execucao = Mock()
        janela.cor_verde = "#14b8a6"
        janela.atualizar_progresso = Mock()
        janela.exibir_resultado = Mock()
        janela.registrar_evento = Mock()
        metricas = self.metricas_teste()
        metricas["total_tentativas"] = 3

        janela.finalizar_simulacao([], metricas, "resultado.json")

        janela.atualizar_progresso.assert_called_once_with(3, 3)

    @staticmethod
    def metricas_teste():
        return {
            "total_tentativas": 1,
            "sucessos": 1,
            "falhas": 0,
            "bloqueadas": 0,
            "taxa_sucesso": 100.0,
            "taxa_falha": 0.0,
            "tempo_medio_resposta": 0.01,
        }

    def criar_janela_para_finalizar(self):
        janela = JanelaPrincipal.__new__(JanelaPrincipal)
        janela.simulacao_em_andamento = True
        janela.simulacao_selecionada = "Força Bruta"
        janela.botao_iniciar = Mock()
        janela.botao_cancelar = Mock()
        janela.status_execucao = Mock()
        janela.cor_verde = "#14b8a6"
        janela.atualizar_progresso = Mock()
        janela.area_resultados = Mock()
        janela.registrar_evento = Mock()
        return janela

    def test_finaliza_cancelamento_sem_apresentar_erro_ou_sucesso(self):
        janela = self.criar_janela_para_finalizar()
        janela.cor_azul = "#38bdf8"

        janela.finalizar_cancelamento_simulacao(
            [{"sucesso": False}],
            "resultado.json",
        )

        janela.atualizar_progresso.assert_called_once_with(1, 130)
        self.assertFalse(janela.simulacao_em_andamento)
        janela.botao_iniciar.config.assert_called_once_with(state="normal")
        janela.botao_cancelar.config.assert_called_once_with(
            state="disabled"
        )
        janela.status_execucao.config.assert_called_with(
            text="Simulação cancelada.",
            fg="#38bdf8",
        )
        texto = janela.area_resultados.insert.call_args.args[1]
        self.assertIn("Simulação cancelada pelo usuário", texto)
        self.assertIn("Tentativas concluídas: 1", texto)
        self.assertNotIn("Erro:", texto)
        self.assertNotIn("Autenticação bem-sucedida", texto)

    def test_conclusao_abre_rota_de_transferencia_com_token(self):
        resultados = [
            {
                "sucesso": True,
                "token_transferencia": "token-unico",
                "erro_transferencia": None,
            }
        ]
        janela = self.criar_janela_para_finalizar()
        with patch(
            "cliente.interface.janela_principal.webbrowser.open",
            return_value=True,
        ) as abrir_navegador:
            janela.finalizar_simulacao(
                resultados,
                self.metricas_teste(),
                "resultado.json",
            )

        abrir_navegador.assert_called_once_with(
            "http://127.0.0.1:5000/transferir-sessao/token-unico"
        )

    def test_conclusao_sem_token_informa_falha_de_transferencia(self):
        resultados = [
            {
                "sucesso": True,
                "token_transferencia": None,
                "erro_transferencia": "HTTP 503",
            }
        ]
        janela = self.criar_janela_para_finalizar()
        with patch(
            "cliente.interface.janela_principal.webbrowser.open"
        ) as abrir_navegador:
            janela.finalizar_simulacao(
                resultados,
                self.metricas_teste(),
                "resultado.json",
            )

        abrir_navegador.assert_not_called()
        textos = [
            chamada.args[1]
            for chamada in janela.area_resultados.insert.call_args_list
        ]
        self.assertTrue(
            any("Autenticação bem-sucedida" in texto for texto in textos)
        )
        self.assertTrue(
            any("Falha na transferência: HTTP 503" in texto for texto in textos)
        )


if __name__ == "__main__":
    unittest.main()
