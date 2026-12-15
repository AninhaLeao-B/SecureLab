
import json
from datetime import datetime
from pathlib import Path


DIRETORIO_RESULTADOS = Path(__file__).parent

TIPOS_SIMULACAO = {
    "forca_bruta",
    "credential_stuffing",
}


def salvar_resultado(tipo_simulacao, dados):
    if tipo_simulacao not in TIPOS_SIMULACAO:
        raise ValueError("Tipo de simulação inválido.")

    agora = datetime.now()

    horario_arquivo = agora.strftime("%Y%m%d_%H%M%S_%f")
    nome_arquivo = f"{tipo_simulacao}_{horario_arquivo}.json"

    caminho = DIRETORIO_RESULTADOS / nome_arquivo

    resultado = {
        "tipo_simulacao": tipo_simulacao,
        "data_hora": agora.isoformat(timespec="microseconds"),
        "dados": dados,
    }

    with caminho.open("x", encoding="utf-8") as arquivo:
        json.dump(
            resultado,
            arquivo,
            ensure_ascii=False,
            indent=4,
        )

    return caminho
