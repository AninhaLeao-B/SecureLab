import logging
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk
import webbrowser

import requests

from cliente.configuracao import (
    TEMPO_LIMITE_REQUISICAO,
    URL_SERVIDOR,
)
from cliente.app import SENHAS_TESTE, CREDENCIAIS_TESTE
from cliente.simulacoes.forca_bruta import executar_forca_bruta
from cliente.simulacoes.credential_stuffing import (
    executar_credential_stuffing,
)
from cliente.resultados.armazenamento import salvar_resultado
from cliente.analise.metricas import calcular_metricas


class JanelaPrincipal:
    def __init__(self):
        self.janela = tk.Tk()

        self.janela.title("SecureLab | Central de Segurança")
        self.janela.geometry("950x680")
        self.janela.minsize(850, 620)
        self.janela.configure(bg="#0f172a")

        self.cor_fundo = "#0f172a"
        self.cor_painel = "#1e293b"
        self.cor_texto = "#f1f5f9"
        self.cor_secundaria = "#94a3b8"
        self.cor_verde = "#14b8a6"
        self.cor_azul = "#38bdf8"

        self.simulacao_selecionada = None
        self.processo_servidor = None
        self.lock_processo_servidor = threading.Lock()
        self.nivel_seguranca_ativo = None
        self.iniciando_servidor = False
        self.encerrando = False
        self.simulacao_em_andamento = False
        self.cancelamento_forca_bruta = threading.Event()
        self.contas_sinteticas = []
        self.conta_sintetica_id = None
        self.conta_sintetica_username = None
        self.carregando_contas_sinteticas = False

        self.fila_interface = queue.Queue()

        self.criar_interface()

        self.janela.protocol(
            "WM_DELETE_WINDOW",
            self.fechar_aplicacao,
        )

        self.janela.after(100, self.processar_fila)
        self.carregar_contas_sinteticas()

    def criar_interface(self):
        self.criar_cabecalho()

        corpo = tk.Frame(
            self.janela,
            bg=self.cor_fundo,
            padx=18,
            pady=12,
        )
        corpo.pack(fill="both", expand=True)

        self.criar_painel_simulacoes(corpo)
        self.criar_painel_execucao(corpo)
        self.criar_painel_monitoramento(corpo)

        self.criar_rodape()

    def criar_cabecalho(self):
        cabecalho = tk.Frame(
            self.janela,
            bg=self.cor_painel,
            height=72,
        )
        cabecalho.pack(fill="x")
        cabecalho.pack_propagate(False)

        tk.Label(
            cabecalho,
            text="SECURELAB",
            font=("Arial", 21, "bold"),
            bg=self.cor_painel,
            fg=self.cor_texto,
        ).pack(pady=(9, 0))

        tk.Label(
            cabecalho,
            text="CENTRAL DE SEGURANÇA DA INFORMAÇÃO",
            font=("Arial", 8),
            bg=self.cor_painel,
            fg=self.cor_secundaria,
        ).pack()

        self.botao_site = tk.Button(
            cabecalho,
            text="ABRIR SITE DE TESTE",
            command=self.abrir_site,
            font=("Arial", 8, "bold"),
            bg=self.cor_azul,
            fg=self.cor_fundo,
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=6,
        )
        self.botao_site.place(relx=1.0, rely=0.5, x=-18, anchor="e")

    def criar_painel_simulacoes(self, pai):
        tk.Label(
            pai,
            text="SIMULAÇÕES",
            font=("Arial", 11, "bold"),
            bg=self.cor_fundo,
            fg=self.cor_texto,
        ).pack(anchor="w", pady=(0, 5))

        painel = tk.Frame(
            pai,
            bg=self.cor_painel,
            padx=12,
            pady=10,
        )
        painel.pack(fill="x", pady=(0, 9))

        linha_contas = tk.Frame(painel, bg=self.cor_painel)
        linha_contas.pack(fill="x", pady=(0, 8))

        tk.Label(
            linha_contas,
            text="Conta sintética:",
            font=("Arial", 9),
            bg=self.cor_painel,
            fg=self.cor_texto,
        ).pack(side="left", padx=(0, 8))

        self.conta_sintetica_var = tk.StringVar()
        self.seletor_contas = ttk.Combobox(
            linha_contas,
            textvariable=self.conta_sintetica_var,
            state="readonly",
            width=28,
        )
        self.seletor_contas.pack(side="left", fill="x", expand=True)
        self.seletor_contas.bind(
            "<<ComboboxSelected>>",
            self.selecionar_conta_sintetica,
        )

        self.botao_atualizar_contas = tk.Button(
            linha_contas,
            text="ATUALIZAR",
            command=self.carregar_contas_sinteticas,
            font=("Arial", 8, "bold"),
            bg=self.cor_azul,
            fg=self.cor_fundo,
            relief="flat",
            cursor="hand2",
            padx=8,
            pady=5,
        )
        self.botao_atualizar_contas.pack(side="left", padx=(8, 0))

        self.status_contas = tk.Label(
            painel,
            text="Aguardando consulta das contas sintéticas.",
            font=("Arial", 8),
            bg=self.cor_painel,
            fg=self.cor_secundaria,
            anchor="w",
        )
        self.status_contas.pack(fill="x", pady=(0, 8))

        botoes = tk.Frame(painel, bg=self.cor_painel)
        botoes.pack(fill="x")

        tk.Button(
            botoes,
            text="FORÇA BRUTA",
            command=lambda: self.selecionar_simulacao("Força Bruta"),
            font=("Arial", 9, "bold"),
            bg=self.cor_verde,
            fg=self.cor_fundo,
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=8,
        ).pack(side="left", expand=True, fill="x", padx=(0, 4))

        tk.Button(
            botoes,
            text="CREDENTIAL STUFFING",
            command=lambda: self.selecionar_simulacao(
                "Credential Stuffing"
            ),
            font=("Arial", 9, "bold"),
            bg=self.cor_azul,
            fg=self.cor_fundo,
            relief="flat",
            cursor="hand2",
            padx=10,
            pady=8,
        ).pack(side="left", expand=True, fill="x", padx=(4, 0))

    def criar_painel_execucao(self, pai):
        tk.Label(
            pai,
            text="PAINEL DE EXECUÇÃO",
            font=("Arial", 11, "bold"),
            bg=self.cor_fundo,
            fg=self.cor_texto,
        ).pack(anchor="w", pady=(0, 5))

        self.painel_execucao = tk.Frame(
            pai,
            bg=self.cor_painel,
            padx=14,
            pady=10,
        )
        self.painel_execucao.pack(fill="x", pady=(0, 9))

        self.titulo_execucao = tk.Label(
            self.painel_execucao,
            text="Nenhuma simulação selecionada",
            font=("Arial", 12, "bold"),
            bg=self.cor_painel,
            fg=self.cor_texto,
        )
        self.titulo_execucao.pack(anchor="w")

        self.descricao_execucao = tk.Label(
            self.painel_execucao,
            text="Selecione uma modalidade acima para visualizar sua configuração.",
            font=("Arial", 9),
            bg=self.cor_painel,
            fg=self.cor_secundaria,
            justify="left",
        )
        self.descricao_execucao.pack(anchor="w", pady=(4, 7))

        self.status_execucao = tk.Label(
            self.painel_execucao,
            text="Aguardando seleção",
            font=("Arial", 9, "bold"),
            bg=self.cor_painel,
            fg=self.cor_verde,
        )
        self.status_execucao.pack(anchor="w")

        self.barra_progresso = tk.Canvas(
            self.painel_execucao,
            height=9,
            bg="#334155",
            highlightthickness=0,
        )
        self.barra_progresso.pack(fill="x", pady=(7, 3))

        self.barra_progresso.create_rectangle(
            0, 0, 0, 9,
            fill=self.cor_verde,
            outline="",
            tags="progresso",
        )

        self.texto_progresso = tk.Label(
            self.painel_execucao,
            text="0/0 tentativas",
            font=("Arial", 8),
            bg=self.cor_painel,
            fg=self.cor_secundaria,
        )
        self.texto_progresso.pack(anchor="e")

        self.botao_iniciar = tk.Button(
            self.painel_execucao,
            text="INICIAR SIMULAÇÃO",
            command=self.iniciar_simulacao,
            font=("Arial", 9, "bold"),
            bg=self.cor_verde,
            fg=self.cor_fundo,
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=7,
            state="disabled",
        )
        self.botao_iniciar.pack(anchor="w", pady=(7, 7))

        self.botao_cancelar = tk.Button(
            self.painel_execucao,
            text="CANCELAR SIMULAÇÃO",
            command=self.cancelar_simulacao,
            font=("Arial", 9, "bold"),
            bg="#f87171",
            fg=self.cor_fundo,
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=7,
            state="disabled",
        )
        self.botao_cancelar.pack(anchor="w", pady=(0, 7))

        tk.Label(
            self.painel_execucao,
            text="RESULTADO DA SIMULAÇÃO",
            font=("Arial", 9, "bold"),
            bg=self.cor_painel,
            fg=self.cor_texto,
        ).pack(anchor="w", pady=(2, 4))

        self.area_resultados = tk.Text(
            self.painel_execucao,
            height=4,
            bg="#0f172a",
            fg=self.cor_texto,
            font=("Consolas", 8),
            relief="flat",
            state="disabled",
            wrap="word",
        )
        self.area_resultados.pack(fill="x")

    def criar_painel_monitoramento(self, pai):
        tk.Label(
            pai,
            text="MONITORAMENTO DE EVENTOS",
            font=("Arial", 11, "bold"),
            bg=self.cor_fundo,
            fg=self.cor_texto,
        ).pack(anchor="w", pady=(0, 5))

        painel = tk.Frame(
            pai,
            bg=self.cor_painel,
            padx=12,
            pady=9,
        )
        painel.pack(fill="both", expand=True)

        cabecalho = tk.Frame(painel, bg=self.cor_painel)
        cabecalho.pack(fill="x", pady=(0, 5))

        tk.Label(
            cabecalho,
            text="Eventos recebidos pelo servidor local",
            font=("Arial", 9, "bold"),
            bg=self.cor_painel,
            fg=self.cor_texto,
        ).pack(side="left")

        self.status_monitoramento = tk.Label(
            cabecalho,
            text="AGUARDANDO",
            font=("Arial", 8, "bold"),
            bg=self.cor_painel,
            fg=self.cor_verde,
        )
        self.status_monitoramento.pack(side="right")

        self.area_eventos = tk.Text(
            painel,
            height=3,
            bg="#0f172a",
            fg=self.cor_texto,
            font=("Consolas", 8),
            relief="flat",
            state="disabled",
            wrap="word",
        )
        self.area_eventos.pack(fill="both", expand=True)

        self.registrar_evento(
            "Monitoramento preparado. Aguardando integração com o servidor."
        )

    def selecionar_simulacao(self, nome):
        if self.simulacao_em_andamento:
            return

        self.simulacao_selecionada = nome

        self.titulo_execucao.config(text=nome)

        self.descricao_execucao.config(
            text=(
                "Servidor local: http://127.0.0.1:5000\n"
                "Ambiente de testes com credenciais sintéticas."
            )
        )

        self.status_execucao.config(
            text="Simulação selecionada. Aguardando início."
        )

        self.texto_progresso.config(text="0/0 tentativas")
        self.barra_progresso.coords("progresso", 0, 0, 0, 9)

        self.exibir_resultado("Nenhuma simulação executada ainda.")

        self.botao_iniciar.config(state="normal")

    def exibir_resultado(self, mensagem):
        self.area_resultados.config(state="normal")
        self.area_resultados.delete("1.0", "end")
        self.area_resultados.insert("end", mensagem)
        self.area_resultados.config(state="disabled")

    def adicionar_resultado(self, mensagem):
        self.area_resultados.config(state="normal")
        self.area_resultados.insert("end", mensagem)
        self.area_resultados.see("end")
        self.area_resultados.config(state="disabled")

    def exibir_tentativa_forca_bruta(self, tentativa):
        resultado = "SUCESSO" if tentativa["sucesso"] else "FALHA"
        self.adicionar_resultado(
            f'Tentativa {tentativa["numero"]} | '
            f'Senha testada: {tentativa["senha_testada"]} | '
            f"{resultado}\n"
        )

    def registrar_evento(self, mensagem):
        self.area_eventos.config(state="normal")
        self.area_eventos.insert("end", mensagem + "\n")
        self.area_eventos.see("end")
        self.area_eventos.config(state="disabled")

    def servidor_disponivel(self):
        try:
            resposta = requests.get(
                URL_SERVIDOR,
                timeout=1,
            )
            return resposta.status_code < 500
        except requests.RequestException:
            return False

    def selecionar_nivel_seguranca(self):
        janela = tk.Toplevel(self.janela)
        janela.title("Nível de segurança")
        janela.resizable(False, False)
        janela.transient(self.janela)
        janela.grab_set()

        nivel = tk.IntVar(value=0)

        ttk.Label(
            janela,
            text="Escolha o nível de segurança do servidor:",
            padding=10,
        ).pack(anchor="w")

        opcoes = [
            ("Nível 0 - Sem proteção contra tentativas automatizadas", 0),
            ("Nível 1 - Limitação de tentativas", 1),
            ("Nível 2 - Limitação e bloqueio temporário", 2),
        ]

        for texto, valor in opcoes:
            ttk.Radiobutton(
                janela,
                text=texto,
                variable=nivel,
                value=valor,
            ).pack(anchor="w", padx=10, pady=4)

        resultado = {"nivel": None}

        def confirmar():
            resultado["nivel"] = nivel.get()
            janela.destroy()

        def cancelar():
            janela.destroy()

        botoes = ttk.Frame(janela, padding=10)
        botoes.pack(fill="x")

        ttk.Button(
            botoes,
            text="Cancelar",
            command=cancelar,
        ).pack(side="right", padx=5)

        ttk.Button(
            botoes,
            text="Confirmar",
            command=confirmar,
        ).pack(side="right")

        self.janela.wait_window(janela)

        return resultado["nivel"]

    def abrir_site(self):
        if self.iniciando_servidor:
            self.registrar_evento(
                "Inicialização do servidor já está em andamento."
            )
            return

        nivel = self.selecionar_nivel_seguranca()

        if nivel is None:
            return

        self.iniciando_servidor = True
        self.botao_site.config(state="disabled")
        self.status_monitoramento.config(
            text="VERIFICANDO",
            fg=self.cor_azul,
        )

        threading.Thread(
            target=self.verificar_e_abrir_site,
            args=(nivel,),
            daemon=True,
        ).start()

    
    def verificar_e_abrir_site(self, nivel):
        if self.encerrando:
            return

        servidor_disponivel = self.servidor_disponivel()

        if self.encerrando:
            return

        if servidor_disponivel:
            processo_ativo = (
                self.processo_servidor is not None
                and self.processo_servidor.poll() is None
            )

            if processo_ativo and self.nivel_seguranca_ativo == nivel:
                self.fila_interface.put(
                    ("servidor_online", "Servidor já estava em execução.")
                )
            else:
                self.fila_interface.put(
                    (
                        "erro_servidor",
                        "Já existe um servidor em execução com nível "
                        "desconhecido ou diferente. Encerre-o antes de "
                        "selecionar outro nível.",
                    )
                )
            return

        ambiente = os.environ.copy()
        ambiente["SECURELAB_NIVEL_SEGURANCA"] = str(nivel)

        try:
            with self.lock_processo_servidor:
                if self.encerrando:
                    return

                processo = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "servidor.app",
                    ],
                    cwd=".",
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    env=ambiente,
                    creationflags=(
                        subprocess.CREATE_NO_WINDOW
                        | subprocess.CREATE_NEW_PROCESS_GROUP
                        if sys.platform == "win32"
                        else 0
                    ),
                )

                self.processo_servidor = processo

        except OSError as erro:
            self.fila_interface.put(("erro_servidor", str(erro)))
            return

        for _ in range(30):
            if self.encerrando:
                return

            if processo.poll() is not None:
                self.fila_interface.put(
                    ("erro_servidor", "O servidor foi encerrado inesperadamente.")
                )
                return

            if self.servidor_disponivel():
                self.nivel_seguranca_ativo = nivel
                self.fila_interface.put(
                    ("servidor_online", "Servidor iniciado pelo SecureLab.")
                )
                return

            time.sleep(0.5)

        self.fila_interface.put(
            (
                "erro_servidor",
                "O servidor não respondeu dentro do tempo esperado.",
            )
        )


    def finalizar_abertura(self, mensagem):
        if self.encerrando:
            return

        self.iniciando_servidor = False
        self.botao_site.config(state="normal")

        self.status_monitoramento.config(
            text="SERVIDOR ONLINE",
            fg=self.cor_verde,
        )

        self.registrar_evento(mensagem)
        self.carregar_contas_sinteticas()
        webbrowser.open(URL_SERVIDOR)

    def falha_servidor(self, mensagem):
        if self.encerrando:
            return

        self.iniciando_servidor = False
        self.botao_site.config(state="normal")

        self.status_monitoramento.config(
            text="INDISPONÍVEL",
            fg="#f87171",
        )

        self.registrar_evento(f"Falha: {mensagem}")

    @staticmethod
    def validar_contas_sinteticas(dados):
        if not isinstance(dados, list):
            raise ValueError("A resposta precisa ser uma lista.")

        campos_esperados = {"id", "username", "sintetica"}
        contas = []
        ids_vistos = set()
        usuarios_vistos = set()

        for registro in dados:
            if not isinstance(registro, dict):
                raise ValueError("A lista contém um registro inválido.")

            if set(registro) != campos_esperados:
                raise ValueError("Os campos do registro são inválidos.")

            conta_id = registro["id"]
            username = registro["username"]
            sintetica = registro["sintetica"]

            if type(conta_id) is not int or conta_id <= 0:
                raise ValueError("O identificador da conta é inválido.")

            if not isinstance(username, str) or not username.strip():
                raise ValueError("O nome de usuário é inválido.")

            if type(sintetica) is not bool:
                raise ValueError("A identificação sintética é inválida.")

            if not sintetica:
                continue

            username = username.strip()
            if conta_id in ids_vistos or username in usuarios_vistos:
                raise ValueError("A resposta contém contas duplicadas.")

            ids_vistos.add(conta_id)
            usuarios_vistos.add(username)
            contas.append(
                {
                    "id": conta_id,
                    "username": username,
                }
            )

        return contas

    def carregar_contas_sinteticas(self):
        if self.encerrando or self.carregando_contas_sinteticas:
            return

        self.carregando_contas_sinteticas = True
        self.botao_atualizar_contas.config(state="disabled")
        self.status_contas.config(
            text="Carregando contas sintéticas...",
            fg=self.cor_azul,
        )

        threading.Thread(
            target=self.consultar_contas_sinteticas,
            daemon=True,
        ).start()

    def consultar_contas_sinteticas(self):
        url = f"{URL_SERVIDOR.rstrip('/')}/api/contas-sinteticas"

        try:
            resposta = requests.get(
                url,
                timeout=TEMPO_LIMITE_REQUISICAO,
            )
        except requests.RequestException:
            if not self.encerrando:
                self.fila_interface.put(
                    (
                        "contas_indisponiveis",
                        "Servidor local indisponível. Inicie-o pelo botão "
                        "ABRIR SITE DE TESTE e atualize a lista.",
                    )
                )
            return

        if resposta.status_code != 200:
            if not self.encerrando:
                self.fila_interface.put(
                    (
                        "contas_resposta_invalida",
                        f"O servidor respondeu com HTTP {resposta.status_code}.",
                    )
                )
            return

        try:
            contas = self.validar_contas_sinteticas(resposta.json())
        except (TypeError, ValueError):
            if not self.encerrando:
                self.fila_interface.put(
                    (
                        "contas_resposta_invalida",
                        "O servidor retornou uma lista de contas inválida.",
                    )
                )
            return

        if not self.encerrando:
            self.fila_interface.put(("contas_carregadas", contas))

    def finalizar_carregamento_contas(self, contas):
        if self.encerrando:
            return

        self.carregando_contas_sinteticas = False
        self.botao_atualizar_contas.config(state="normal")

        conta_selecionada_anterior = self.conta_sintetica_id
        self.contas_sinteticas = contas
        self.seletor_contas["values"] = tuple(
            conta["username"] for conta in contas
        )

        conta_selecionada = next(
            (
                conta
                for conta in contas
                if conta["id"] == conta_selecionada_anterior
            ),
            None,
        )

        if conta_selecionada is not None:
            self.conta_sintetica_var.set(conta_selecionada["username"])
            self.conta_sintetica_id = conta_selecionada["id"]
            self.conta_sintetica_username = conta_selecionada["username"]
        else:
            self.conta_sintetica_var.set("")
            self.conta_sintetica_id = None
            self.conta_sintetica_username = None

        if not contas:
            self.status_contas.config(
                text="Nenhuma conta sintética disponível.",
                fg="#f87171",
            )
        else:
            self.status_contas.config(
                text=(
                    f"{len(contas)} conta(s) sintética(s) disponível(is). "
                    "Selecione uma conta."
                ),
                fg=self.cor_verde,
            )

    def falha_carregamento_contas(self, mensagem):
        if self.encerrando:
            return

        self.carregando_contas_sinteticas = False
        self.botao_atualizar_contas.config(state="normal")
        self.contas_sinteticas = []
        self.seletor_contas["values"] = ()
        self.conta_sintetica_var.set("")
        self.conta_sintetica_id = None
        self.conta_sintetica_username = None
        self.status_contas.config(
            text=mensagem,
            fg="#f87171",
        )

    def selecionar_conta_sintetica(self, evento=None):
        username = self.conta_sintetica_var.get()
        conta = next(
            (
                conta
                for conta in self.contas_sinteticas
                if conta["username"] == username
            ),
            None,
        )

        if conta is None:
            self.conta_sintetica_id = None
            self.conta_sintetica_username = None
            return

        self.conta_sintetica_id = conta["id"]
        self.conta_sintetica_username = conta["username"]

    def iniciar_simulacao(self):
        if self.simulacao_selecionada is None:
            return

        if self.simulacao_em_andamento:
            return

        if (
            self.simulacao_selecionada == "Força Bruta"
            and not self.conta_sintetica_username
        ):
            self.falha_simulacao(
                "Selecione uma conta sintética antes de iniciar Força Bruta."
            )
            return

        self.simulacao_em_andamento = True
        self.botao_iniciar.config(state="disabled")
        self.cancelamento_forca_bruta.clear()
        self.botao_cancelar.config(
            state=(
                "normal"
                if self.simulacao_selecionada == "Força Bruta"
                else "disabled"
            )
        )

        self.status_execucao.config(
            text="Verificando servidor local...",
            fg=self.cor_azul,
        )

        self.exibir_resultado("Executando simulação...")

        threading.Thread(
            target=self.executar_simulacao,
            daemon=True,
        ).start()

    def cancelar_simulacao(self):
        if (
            not self.simulacao_em_andamento
            or self.simulacao_selecionada != "Força Bruta"
        ):
            return

        self.cancelamento_forca_bruta.set()
        self.botao_cancelar.config(state="disabled")
        self.status_execucao.config(
            text="Cancelamento solicitado...",
            fg=self.cor_azul,
        )

    def executar_simulacao(self):
        try:
            if not self.servidor_disponivel():
                if (
                    self.simulacao_selecionada == "Força Bruta"
                    and self.cancelamento_forca_bruta.is_set()
                ):
                    self.fila_interface.put(("cancelado", [], None))
                    return

                self.fila_interface.put(
                    (
                        "erro_simulacao",
                        "O servidor está desligado. Clique em ABRIR SITE DE TESTE antes de iniciar.",
                    )
                )
                return

            callback_progresso = (
                lambda concluidas, total: self.fila_interface.put(
                    ("progresso", concluidas, total)
                )
            )

            if self.simulacao_selecionada == "Força Bruta":
                tipo = "forca_bruta"
                cancelamento_detectado = threading.Event()

                resultados = executar_forca_bruta(
                    self.conta_sintetica_username,
                    SENHAS_TESTE,
                    ao_concluir=callback_progresso,
                    ao_tentar=lambda tentativa: self.fila_interface.put(
                        ("tentativa_forca_bruta", tentativa.copy())
                    ),
                    cancelamento=self.cancelamento_forca_bruta,
                    ao_cancelar=cancelamento_detectado.set,
                )

            else:
                tipo = "credential_stuffing"

                resultados = executar_credential_stuffing(
                    CREDENCIAIS_TESTE,
                    ao_concluir=callback_progresso,
                )

            metricas = calcular_metricas(resultados)

            tentativas_salvas = resultados
            if tipo == "forca_bruta":
                tentativas_salvas = [
                    {
                        chave: valor
                        for chave, valor in tentativa.items()
                        if chave != "token_transferencia"
                    }
                    for tentativa in resultados
                ]

            caminho = salvar_resultado(
                tipo,
                {
                    "tentativas": tentativas_salvas,
                    "metricas": metricas,
                },
            )

            if (
                tipo == "forca_bruta"
                and cancelamento_detectado.is_set()
            ):
                self.fila_interface.put(
                    (
                        "cancelado",
                        resultados,
                        str(caminho),
                    )
                )
            else:
                self.fila_interface.put(
                    (
                        "concluido",
                        resultados,
                        metricas,
                        str(caminho),
                    )
                )

        except Exception as erro:
            self.fila_interface.put(
                ("erro_simulacao", str(erro))
            )

    def processar_fila(self):
        if self.encerrando:
            return

        try:
            while True:
                mensagem = self.fila_interface.get_nowait()
                tipo = mensagem[0]

                if tipo == "progresso":
                    self.atualizar_progresso(
                        mensagem[1],
                        mensagem[2],
                    )

                elif tipo == "tentativa_forca_bruta":
                    self.exibir_tentativa_forca_bruta(mensagem[1])

                elif tipo == "concluido":
                    self.finalizar_simulacao(
                        mensagem[1],
                        mensagem[2],
                        mensagem[3],
                    )

                elif tipo == "cancelado":
                    self.finalizar_cancelamento_simulacao(
                        mensagem[1],
                        mensagem[2],
                    )

                elif tipo == "erro_simulacao":
                    self.falha_simulacao(mensagem[1])

                elif tipo == "servidor_online":
                    self.finalizar_abertura(mensagem[1])

                elif tipo == "erro_servidor":
                    self.falha_servidor(mensagem[1])

                elif tipo == "contas_carregadas":
                    self.finalizar_carregamento_contas(mensagem[1])

                elif tipo in (
                    "contas_indisponiveis",
                    "contas_resposta_invalida",
                ):
                    self.falha_carregamento_contas(mensagem[1])

        except queue.Empty:
            pass

        self.janela.after(100, self.processar_fila)

    def atualizar_progresso(self, concluidas, total):
        percentual = concluidas / total if total else 0

        largura = self.barra_progresso.winfo_width()
        preenchimento = largura * percentual

        self.barra_progresso.coords(
            "progresso",
            0,
            0,
            preenchimento,
            9,
        )

        self.texto_progresso.config(
            text=f"{concluidas}/{total} tentativas ({percentual:.0%})"
        )

        self.status_execucao.config(
            text="Simulação em andamento...",
            fg=self.cor_azul,
        )

    def finalizar_simulacao(self, resultados, metricas, caminho):
        self.simulacao_em_andamento = False
        self.botao_iniciar.config(state="normal")
        self.botao_cancelar.config(state="disabled")

        total = metricas["total_tentativas"]
        if self.simulacao_selecionada == "Força Bruta":
            self.atualizar_progresso(total, len(SENHAS_TESTE))
            self.status_execucao.config(
                text="Simulação concluída!",
                fg=self.cor_verde,
            )
        else:
            self.status_execucao.config(
                text="Simulação concluída!",
                fg=self.cor_verde,
            )
            self.atualizar_progresso(total, total)

        texto = (
            f"Total de tentativas: {total}\n"
            f"Sucessos: {metricas['sucessos']}\n"
            f"Falhas: {metricas['falhas']}\n"
            f"Bloqueadas: {metricas['bloqueadas']}\n"
            f"Taxa de sucesso: {metricas['taxa_sucesso']:.2f}%\n"
            f"Taxa de falha: {metricas['taxa_falha']:.2f}%\n"
            f"Tempo médio: {metricas['tempo_medio_resposta']:.4f} s\n\n"
            f"Resultado salvo em:\n{caminho}"
        )

        if self.simulacao_selecionada == "Força Bruta":
            self.adicionar_resultado(f"\n{texto}\n")
            tentativa_sucesso = next(
                (
                    tentativa
                    for tentativa in resultados
                    if tentativa.get("sucesso")
                ),
                None,
            )
            if tentativa_sucesso is not None:
                token = tentativa_sucesso.get("token_transferencia")
                if token:
                    url = (
                        f"{URL_SERVIDOR.rstrip('/')}"
                        f"/transferir-sessao/{token}"
                    )
                    try:
                        navegador_aberto = webbrowser.open(url)
                    except webbrowser.Error:
                        navegador_aberto = False

                    if not navegador_aberto:
                        self.adicionar_resultado(
                            "Autenticação bem-sucedida, mas não foi possível "
                            "abrir automaticamente a sessão no navegador.\n"
                        )
                else:
                    self.adicionar_resultado(
                        "Autenticação bem-sucedida, mas não foi possível "
                        "abrir automaticamente a sessão no navegador.\n"
                    )
                    erro_transferencia = tentativa_sucesso.get(
                        "erro_transferencia"
                    )
                    if erro_transferencia:
                        self.adicionar_resultado(
                            f"Falha na transferência: {erro_transferencia}\n"
                        )
        else:
            self.exibir_resultado(texto)

        self.registrar_evento(
            f"Simulação concluída: {self.simulacao_selecionada}."
        )

    def finalizar_cancelamento_simulacao(self, resultados, caminho):
        self.simulacao_em_andamento = False
        self.botao_iniciar.config(state="normal")
        self.botao_cancelar.config(state="disabled")
        self.atualizar_progresso(len(resultados), len(SENHAS_TESTE))
        self.status_execucao.config(
            text="Simulação cancelada.",
            fg=self.cor_azul,
        )
        mensagem = (
            f"\nSimulação cancelada pelo usuário. "
            f"Tentativas concluídas: {len(resultados)}."
        )
        if caminho:
            mensagem += f"\nResultado parcial salvo em:\n{caminho}"
        self.adicionar_resultado(f"{mensagem}\n")
        self.registrar_evento(
            "Simulação de Força Bruta cancelada pelo usuário."
        )

    def falha_simulacao(self, mensagem):
        self.simulacao_em_andamento = False
        self.botao_iniciar.config(state="normal")
        self.botao_cancelar.config(state="disabled")

        self.status_execucao.config(
            text="Não foi possível executar a simulação.",
            fg="#f87171",
        )

        if self.simulacao_selecionada == "Força Bruta":
            self.adicionar_resultado(f"Erro: {mensagem}\n")
        else:
            self.exibir_resultado(f"Erro: {mensagem}")
        self.registrar_evento(f"Falha na simulação: {mensagem}")

    def encerrar_processo_servidor(self, processo):
        if processo.poll() is not None:
            return

        try:
            resultado = subprocess.run(
                [
                    "taskkill",
                    "/PID",
                    str(processo.pid),
                    "/T",
                    "/F",
                ],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

            if resultado.returncode != 0 and processo.poll() is None:
                logging.error(
                    "Não foi possível encerrar a árvore do servidor: %s",
                    resultado.stderr.strip(),
                )

        except subprocess.TimeoutExpired:
            logging.exception(
                "Tempo esgotado ao encerrar a árvore de processos do servidor."
            )

        except OSError:
            logging.exception(
                "Falha ao executar o encerramento da árvore de processos."
            )

        finally:
            try:
                processo.wait(timeout=3)
            except subprocess.TimeoutExpired:
                logging.error(
                    "O processo principal do servidor continua ativo."
                )
            except OSError:
                logging.exception(
                    "Falha ao aguardar o encerramento do processo do servidor."
                )

    def fechar_aplicacao(self):
        with self.lock_processo_servidor:
            if self.encerrando:
                return

            self.encerrando = True
            processo = self.processo_servidor

        if (
            self.simulacao_em_andamento
            and self.simulacao_selecionada == "Força Bruta"
        ):
            self.cancelamento_forca_bruta.set()

        if processo is not None:
            threading.Thread(
                target=self.encerrar_processo_servidor,
                args=(processo,),
                daemon=False,
            ).start()

        self.janela.destroy()

    def criar_rodape(self):
        rodape = tk.Label(
            self.janela,
            text="SECURELAB | AMBIENTE DE TESTES LOCAL",
            font=("Arial", 8),
            bg=self.cor_painel,
            fg=self.cor_secundaria,
            pady=7,
        )
        rodape.pack(fill="x")

    def executar(self):
        self.janela.mainloop()


if __name__ == "__main__":
    aplicacao = JanelaPrincipal()
    aplicacao.executar()
