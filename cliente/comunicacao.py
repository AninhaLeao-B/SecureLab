
import time

import requests

from cliente.configuracao import (
    INTERVALO_ENTRE_TENTATIVAS,
    ROTA_LOGIN,
    TEMPO_LIMITE_REQUISICAO,
    URL_SERVIDOR,
)


class ClienteHTTP:
    def __init__(self):
        self.sessao = requests.Session()

    def autenticar(self, usuario, senha):
        url = f"{URL_SERVIDOR}{ROTA_LOGIN}"

        dados = {
            "username": usuario,
            "password": senha,
        }

        inicio = time.perf_counter()

        try:
            resposta = self.sessao.post(
                url,
                data=dados,
                timeout=TEMPO_LIMITE_REQUISICAO,
                allow_redirects=False,
            )

            tempo_resposta = time.perf_counter() - inicio

            return {
                "status_code": resposta.status_code,
                "tempo_resposta": tempo_resposta,
                "sucesso": resposta.status_code == 302,
                "erro": None,
            }

        except requests.RequestException as erro:
            tempo_resposta = time.perf_counter() - inicio

            return {
                "status_code": None,
                "tempo_resposta": tempo_resposta,
                "sucesso": False,
                "erro": str(erro),
            }

    def solicitar_token_transferencia(self):
        url = f"{URL_SERVIDOR.rstrip('/')}/api/token-transferencia"
        resposta = self.sessao.post(
            url,
            timeout=TEMPO_LIMITE_REQUISICAO,
            allow_redirects=False,
        )
        resposta.raise_for_status()

        dados = resposta.json()
        if not isinstance(dados, dict):
            raise ValueError("Resposta inválida ao solicitar token de transferência.")

        token = dados.get("token")
        if not isinstance(token, str) or not token:
            raise ValueError("Resposta sem token de transferência válido.")

        return token

    def aguardar_intervalo(self):
        time.sleep(INTERVALO_ENTRE_TENTATIVAS)

    def encerrar(self):
        self.sessao.close()
