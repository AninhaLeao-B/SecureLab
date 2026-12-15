
import time
from collections import defaultdict, deque

from werkzeug.security import generate_password_hash, check_password_hash


LIMITE_TENTATIVAS = 5
JANELA_TENTATIVAS = 10
FALHAS_PARA_BLOQUEIO = 5
DURACAO_BLOQUEIO = 15

_tentativas_por_ip = defaultdict(deque)
_falhas_por_conta = defaultdict(int)
_bloqueios_por_conta = {}


def gerar_hash(senha):
    return generate_password_hash(senha)


def verificar_senha(senha, senha_hash):
    return check_password_hash(senha_hash, senha)


def verificar_limite_tentativas(ip, nivel):
    if nivel == 0:
        return 0

    agora = time.monotonic()
    tentativas = _tentativas_por_ip[ip]

    while tentativas and agora - tentativas[0] >= JANELA_TENTATIVAS:
        tentativas.popleft()

    if len(tentativas) >= LIMITE_TENTATIVAS:
        return max(
            1,
            JANELA_TENTATIVAS - (agora - tentativas[0])
        )

    tentativas.append(agora)
    return 0


def verificar_bloqueio(ip, username, nivel):
    if nivel != 2:
        return 0

    chave = (ip, username)
    expira_em = _bloqueios_por_conta.get(chave)

    if expira_em is None:
        return 0

    restante = expira_em - time.monotonic()

    if restante <= 0:
        _bloqueios_por_conta.pop(chave, None)
        _falhas_por_conta[chave] = 0
        return 0

    return restante


def registrar_falha(ip, username, nivel):
    if nivel != 2:
        return 0

    chave = (ip, username)
    _falhas_por_conta[chave] += 1

    if _falhas_por_conta[chave] >= FALHAS_PARA_BLOQUEIO:
        _bloqueios_por_conta[chave] = (
            time.monotonic() + DURACAO_BLOQUEIO
        )
        _falhas_por_conta[chave] = 0
        return DURACAO_BLOQUEIO

    return 0


def registrar_sucesso(ip, username):
    chave = (ip, username)
    _falhas_por_conta.pop(chave, None)
    _bloqueios_por_conta.pop(chave, None)
