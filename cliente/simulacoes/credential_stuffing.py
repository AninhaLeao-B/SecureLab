
from cliente.configuracao import LIMITE_CREDENCIAIS_STUFFING
from cliente.comunicacao import ClienteHTTP


def executar_credential_stuffing(credenciais, ao_concluir=None):
    cliente = ClienteHTTP()
    resultados = []

    try:
        lista_credenciais = list(credenciais)[:LIMITE_CREDENCIAIS_STUFFING]

        for indice, credencial in enumerate(lista_credenciais):
            usuario = credencial["usuario"]
            senha = credencial["senha"]

            resultado = cliente.autenticar(usuario, senha)

            tentativa = {
                "numero": indice + 1,
                "usuario": usuario,
                "sucesso": resultado["sucesso"],
                "status_code": resultado["status_code"],
                "tempo_resposta": resultado["tempo_resposta"],
                "erro": resultado["erro"],
                "bloqueada": resultado["status_code"] == 429,
            }

            resultados.append(tentativa)

            if ao_concluir is not None:
                ao_concluir(indice + 1, len(lista_credenciais))

            if indice < len(lista_credenciais) - 1:
                cliente.aguardar_intervalo()

    finally:
        cliente.encerrar()

    return resultados
