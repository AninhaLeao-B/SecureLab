
from cliente.simulacoes.forca_bruta import (
    executar_forca_bruta,
    gerar_senhas_numericas,
)
from cliente.simulacoes.credential_stuffing import (
    executar_credential_stuffing,
)
from cliente.resultados.armazenamento import salvar_resultado
from cliente.analise.metricas import calcular_metricas


SENHAS_TESTE = tuple(gerar_senhas_numericas())

CREDENCIAIS_TESTE = [
    {"usuario": "usuario_inexistente_01", "senha": "SenhaTeste01!"},
    {"usuario": "usuario_inexistente_02", "senha": "SenhaTeste02!"},
    {"usuario": "usuario_teste_01", "senha": "SenhaLab123!"},
]


def exibir_menu():
    print("\n" + "=" * 45)
    print("              SECURELAB")
    print("       SIMULADOR DE SEGURANÇA")
    print("=" * 45)
    print("1. Simulação de Força Bruta")
    print("2. Simulação de Credential Stuffing")
    print("3. Sair")
    print("=" * 45)


def atualizar_progresso(concluidas, total):
    percentual = concluidas / total if total else 0
    tamanho_barra = 30
    preenchidos = int(tamanho_barra * percentual)

    barra = "#" * preenchidos + "-" * (
        tamanho_barra - preenchidos
    )

    print(
        f"\rProgresso: [{barra}] "
        f"{concluidas}/{total} "
        f"({percentual:.0%})",
        end="",
        flush=True,
    )

    if concluidas == total:
        print()


def executar_forca_bruta_menu():
    print("\nIniciando Força Bruta...")
    resultados = executar_forca_bruta(
        "usuario_teste_01",
        SENHAS_TESTE,
        ao_concluir=atualizar_progresso,
    )

    exibir_resultado("forca_bruta", resultados)


def executar_credential_stuffing_menu():
    print("\nIniciando Credential Stuffing...")
    resultados = executar_credential_stuffing(
        CREDENCIAIS_TESTE,
        ao_concluir=atualizar_progresso,
    )

    exibir_resultado("credential_stuffing", resultados)


def exibir_resultado(tipo, resultados):
    metricas = calcular_metricas(resultados)

    caminho = salvar_resultado(
        tipo,
        {
            "tentativas": resultados,
            "metricas": metricas,
        },
    )

    print("\n===== RESULTADO =====")

    for indicador, valor in metricas.items():
        print(f"{indicador}: {valor}")

    print(f"\nArquivo salvo em: {caminho}")


def executar_menu():
    while True:
        exibir_menu()
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            executar_forca_bruta_menu()

        elif opcao == "2":
            executar_credential_stuffing_menu()

        elif opcao == "3":
            print("\nEncerrando SecureLab. Até a próxima!")
            break

        else:
            print("\nOpção inválida. Tente novamente.")


if __name__ == "__main__":
    executar_menu()
