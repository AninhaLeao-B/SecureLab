
def calcular_metricas(tentativas):
    total = len(tentativas)

    sucessos = sum(
        1 for tentativa in tentativas
        if tentativa.get("sucesso") is True
    )

    falhas = sum(
        1 for tentativa in tentativas
        if tentativa.get("sucesso") is False
    )

    bloqueadas = sum(
        1 for tentativa in tentativas
        if tentativa.get("bloqueada") is True
    )

    tempos = [
        tentativa["tempo_resposta"]
        for tentativa in tentativas
        if isinstance(tentativa.get("tempo_resposta"), (int, float))
        and tentativa["tempo_resposta"] >= 0
    ]

    tempo_medio = (
        sum(tempos) / len(tempos)
        if tempos
        else 0.0
    )

    return {
        "total_tentativas": total,
        "sucessos": sucessos,
        "falhas": falhas,
        "bloqueadas": bloqueadas,
        "taxa_sucesso": (
            sucessos / total * 100
            if total
            else 0.0
        ),
        "taxa_falha": (
            falhas / total * 100
            if total
            else 0.0
        ),
        "tempo_medio_resposta": tempo_medio,
    }
