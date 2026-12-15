# SecureLab

**Laboratório acadêmico de Segurança da Informação para simulação controlada de ataques de força bruta e Credential Stuffing.**

> Projeto acadêmico em desenvolvimento. Esta versão tem finalidade exclusivamente educacional e utiliza um ambiente local com contas e credenciais sintéticas.

## 1. Sobre o projeto

O **SecureLab** é uma aplicação desenvolvida para apoiar o estudo prático de Segurança da Informação, permitindo simular tentativas automatizadas de autenticação e observar como diferentes mecanismos de proteção se comportam diante dessas tentativas.

O projeto utiliza uma aplicação web local, desenvolvida com Flask, e uma interface gráfica em Python com Tkinter, responsável por controlar as simulações e apresentar seus resultados.

A proposta é demonstrar, em ambiente controlado, como mecanismos de proteção podem reduzir os riscos associados a tentativas automatizadas de acesso indevido.

## 2. Objetivos

- Demonstrar o funcionamento de simulações de força bruta e Credential Stuffing.
- Comparar o comportamento de uma aplicação sob diferentes níveis de proteção.
- Observar respostas HTTP e resultados das tentativas de autenticação.
- Compreender a importância de mecanismos como limitação de tentativas e bloqueio temporário.
- Apoiar o aprendizado prático de conceitos de Segurança da Informação.

## 3. Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python | Linguagem principal |
| Flask | Aplicação web e autenticação |
| Tkinter | Interface gráfica |
| SQLite | Armazenamento local |
| Requests | Comunicação HTTP |
| Werkzeug | Geração e verificação de hashes de senhas |
| python-dotenv | Gerenciamento de variáveis de ambiente |

## 4. Funcionalidades

### 4.1. Simulação de força bruta

Executa tentativas sequenciais de autenticação utilizando uma lista limitada de senhas numéricas sintéticas.

Características:
- Limite de até 130 tentativas por execução.
- Intervalo de um segundo entre tentativas.
- Interrupção da execução quando uma autenticação é bem-sucedida.
- Exibição das tentativas e dos respectivos resultados na interface.

### 4.2. Simulação de Credential Stuffing

Permite simular tentativas de autenticação utilizando combinações de credenciais sintéticas previamente definidas para o laboratório.

A funcionalidade tem como finalidade demonstrar o comportamento de aplicações diante do uso de combinações de credenciais em tentativas automatizadas.

### 4.3. Níveis de segurança

O SecureLab disponibiliza três configurações de proteção para a aplicação web:

| Nível | Proteções |
|---|---|
| Nível 0 | Sem limitação de tentativas automatizadas |
| Nível 1 | Limitação de tentativas por endereço IP |
| Nível 2 | Limitação de tentativas e bloqueio temporário após falhas consecutivas |

**Importante:** o nível 0 não representa ausência total de segurança. Mecanismos como hash de senhas e gerenciamento de sessões continuam presentes.

### 4.4. Interface gráfica

A interface permite:
- Selecionar contas sintéticas.
- Escolher o tipo de simulação.
- Iniciar a aplicação web local.
- Selecionar o nível de segurança.
- Acompanhar o andamento das simulações.
- Visualizar os resultados das tentativas.

## 5. Arquitetura do projeto

O projeto está organizado em dois componentes principais:

- **Cliente:** interface gráfica, comunicação HTTP, execução das simulações e cálculo de métricas.
- **Servidor:** aplicação Flask, autenticação, gerenciamento das contas sintéticas, sessões e mecanismos de proteção.

Estrutura principal:

```text
SecureLab/
├── cliente/
│   ├── analise/
│   ├── interface/
│   ├── resultados/
│   └── simulacoes/
├── servidor/
│   ├── database/
│   ├── static/
│   └── templates/
├── tests/
├── .env.example
├── .gitignore
└── requirements.txt
```

## 6. Requisitos

- Python 3.12
- Git
- Windows ou outro sistema operacional compatível com as dependências do projeto.

## 7. Instalação e configuração

Clone o repositório:

```bash
git clone https://github.com/AninhaLeao-B/SecureLab.git
```

Entre na pasta:

```bash
cd SecureLab
```

Crie um ambiente virtual:

```bash
python -m venv .venv
```

Ative o ambiente virtual no Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Crie o arquivo `.env` a partir do modelo:

```powershell
Copy-Item .env.example .env
```

Edite o arquivo `.env` e substitua o valor ilustrativo por uma chave secreta própria.

**Não publique o arquivo `.env`.** Ele contém configurações locais e está protegido pelo `.gitignore`.

## 8. Como executar

Com o ambiente virtual ativado e as dependências instaladas, execute a interface gráfica:

```bash
python -m cliente.interface.janela_principal
```

Fluxo básico de utilização:

1. Inicie a interface gráfica.
2. Clique em **ABRIR SITE DE TESTE**.
3. Selecione o nível de segurança desejado.
4. Aguarde a inicialização do servidor local e a abertura do navegador.
5. Selecione uma conta sintética e o tipo de simulação.
6. Inicie a simulação e acompanhe os resultados na interface.

O servidor utiliza o endereço local:

```text
http://127.0.0.1:5000
```

O servidor é iniciado e gerenciado pela própria interface gráfica.

## 9. Segurança e limitações de uso

O SecureLab foi desenvolvido exclusivamente para experimentação acadêmica em ambiente local.

Regras de utilização:

- As simulações devem ser direcionadas exclusivamente ao servidor local do laboratório.
- São utilizadas apenas contas e credenciais sintéticas.
- Não devem ser utilizadas credenciais reais ou obtidas de vazamentos.
- Não é permitido direcionar as simulações a sistemas de terceiros.
- Os limites de tentativas e os intervalos de execução fazem parte das condições controladas do experimento.

O projeto não tem como finalidade disponibilizar uma ferramenta para ataques contra sistemas reais.

## 10. Estado atual do desenvolvimento

O projeto encontra-se em desenvolvimento.

A versão publicada contempla:
- Aplicação web local com Flask.
- Interface gráfica com Tkinter.
- Contas sintéticas para experimentação.
- Simulações de força bruta e Credential Stuffing.
- Três níveis de configuração de segurança.
- Mecanismos de limitação de tentativas e bloqueio temporário.
- Testes automatizados para componentes do sistema.

A validação comparativa dos três níveis de segurança e o aprimoramento da apresentação dos resultados experimentais fazem parte das próximas etapas.

## 11. Autoria

**Desenvolvimento:** AninhaLeao-B

**Projeto acadêmico:** Segurança da Informação  
**Instituição:** Instituto Federal de Educação, Ciência e Tecnologia de Pernambuco (IFPE)

---

*SecureLab: aprendizado prático de Segurança da Informação por meio de experimentação controlada.*
