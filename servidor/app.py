import os
import secrets
import time
from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    redirect,
    url_for,
    session,
)
from servidor.database import (
    inicializar_banco,
    buscar_conta,
    listar_contas_sinteticas,
)
from servidor.seguranca import (
    verificar_senha,
    verificar_limite_tentativas,
    verificar_bloqueio,
    registrar_falha,
    registrar_sucesso,
)
from dotenv import load_dotenv

load_dotenv()

NIVEL_SEGURANCA = int(
    os.environ.get("SECURELAB_NIVEL_SEGURANCA", "0")
)

if NIVEL_SEGURANCA not in (0, 1, 2):
    raise ValueError("Nível de segurança inválido.")

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
app.config["NIVEL_SEGURANCA"] = NIVEL_SEGURANCA

_DURACAO_TOKEN_TRANSFERENCIA = 60
_tokens_transferencia = {}


@app.route("/api/contas-sinteticas", methods=["GET"])
def contas_sinteticas():
    return jsonify(listar_contas_sinteticas())


@app.route("/api/token-transferencia", methods=["POST"])
def emitir_token_transferencia():
    usuario = session.get("usuario")
    if not usuario:
        return jsonify({"erro": "Autenticação necessária."}), 401

    agora = time.monotonic()
    for token_existente, dados in list(_tokens_transferencia.items()):
        if dados["expira_em"] <= agora:
            del _tokens_transferencia[token_existente]

    token = secrets.token_urlsafe(32)
    _tokens_transferencia[token] = {
        "usuario": usuario,
        "expira_em": agora + _DURACAO_TOKEN_TRANSFERENCIA,
    }
    return jsonify({"token": token})


@app.route("/transferir-sessao/<token>", methods=["GET"])
def consumir_token_transferencia(token):
    dados = _tokens_transferencia.pop(token, None)
    if dados is None:
        return jsonify({"erro": "Token inexistente ou já utilizado."}), 404

    if dados["expira_em"] <= time.monotonic():
        return jsonify({"erro": "Token de transferência expirado."}), 410

    session["usuario"] = dados["usuario"]
    return redirect(url_for("boas_vindas"))



@app.route("/", methods=["GET", "POST"])
def inicio():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        senha = request.form.get("password", "")
        ip = request.remote_addr or "desconhecido"

        nivel = app.config["NIVEL_SEGURANCA"]

        tempo_bloqueio = verificar_bloqueio(
            ip, username, nivel
        )

        if tempo_bloqueio > 0:
            return render_template(
                "index.html",
                erro=(
                    "Conta temporariamente bloqueada. "
                    f"Tente novamente em {int(tempo_bloqueio) + 1} segundos."
                )
            ), 423

        tempo_limite = verificar_limite_tentativas(ip, nivel)

        if tempo_limite > 0:
            return render_template(
                "index.html",
                erro=(
                    "Limite de tentativas atingido. "
                    f"Tente novamente em {int(tempo_limite) + 1} segundos."
                )
            ), 429

        conta = buscar_conta(username)

        if conta and conta["ativa"] and verificar_senha(
            senha, conta["password_hash"]
        ):
            registrar_sucesso(ip, username)
            session["usuario"] = conta["username"]
            return redirect(url_for("boas_vindas"))

        registrar_falha(ip, username, nivel)

        return render_template(
            "index.html",
            erro="Usuário ou senha inválidos."
        ), 401

    return render_template("index.html")



@app.route("/boas-vindas")
def boas_vindas():
    if "usuario" not in session:
        return redirect(url_for("inicio"))

    return render_template("boas_vindas.html")


@app.route("/sair", methods=["POST"])
def sair():
    session.clear()
    return redirect(url_for("inicio"))


if __name__ == "__main__":
    inicializar_banco()
    app.run(host="127.0.0.1", port=5000, debug=False)
