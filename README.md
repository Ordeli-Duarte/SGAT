# SGAT - Sistema de Gerenciamento de Assistência Técnica

Aplicação desktop em Python e Tkinter para gerenciar as ordens de serviço (OS) da Maintech Informática.

## Integrantes

- Ordeli Duarte Filho
- Arthur de Oliveira dos Santos
- Gabriel Moraes de Sousa

## Funcionalidades

**Acesso**
- Na primeira execução, é criada a senha de administrador.
- Nas execuções seguintes, é pedido somente o login.
- Após 5 senhas erradas, o programa fecha.

**Ordens de serviço**
- Cadastro com numeração automática e situação inicial "Pendente".
- Validação de campos obrigatórios e do valor (numérico e não negativo).
- Listagem, pesquisa por número ou nome do cliente, alteração de situação e remoção com confirmação.
- Indicadores de quantidade e de valores financeiros.

**Configurações** (botão no canto superior direito)
- **Aparência:** temas Claro, Escuro e Personalizado, com roda de cores que ajusta a interface em tempo real.
- **Segurança:** troca da senha de administrador, exigindo a senha atual.
- **Sistema:** versão, copyright, versões de Python e Tk e sistema operacional.
- **Dados:** exportação em Excel, texto, PDF ou .sgat, e importação de arquivos .sgat.

**Salvamento**
- Os dados são carregados automaticamente ao abrir o programa.
- Para salvar, use o botão **Salvar alterações** nas Configurações ou Ctrl+S.
- Ao fechar com alterações não salvas, o programa pergunta se deseja salvar.

## Estrutura do projeto

| Arquivo | Finalidade |
| --- | --- |
| `main.py` | Ponto de entrada e janela principal. |
| `tela_acesso.py` | Tela de criação da senha e de login. |
| `seguranca.py` | Hash da senha com PBKDF2 e salt, verificação e troca de senha. |
| `models.py` | Classe `OrdemServico`, situações e regras de valor. |
| `persistencia.py` | Salva e carrega os dados em `dados_sgat.json`. |
| `configuracoes.py` | Janela de configurações. |
| `temas.py` | Paletas de cores e aplicação do tema. |
| `roda_cores.py` | Roda de seleção de cor. |
| `exportacao.py` | Exportação (xlsx, txt, pdf, sgat) e importação de .sgat. |
| `requirements.txt` | Dependências externas (openpyxl e reportlab). |
| `.gitignore` | Arquivos que não devem ir para o repositório. |

## Como executar

Requisito: Python 3.10 ou superior.

```bash
python -m venv .venv                 # cria o ambiente virtual (Windows)
.venv\Scripts\activate               # ativa o ambiente (Windows)
source .venv/bin/activate            # ativa o ambiente (Linux/macOS)
pip install -r requirements.txt      # instala as dependências
python main.py                       # executa o sistema
```

No Linux, caso o Tkinter não esteja disponível, instale o pacote correspondente (por exemplo, `k`).

## Primeiro acesso e senha

1. Ao executar pela primeira vez, a tela pede para criar a senha de administrador (mínimo de 8 caracteres).
2. Essa senha é gravada em `acesso_sgat.json` apenas como hash, nunca em texto puro.
3. Para trocar a senha, use **Configurações > Segurança**, informando a senha atual.
4. Se a senha for esquecida, quem administra o código pode redefini-la apagando o arquivo `acesso_sgat.json`. Na próxima execução, a tela de criação da senha aparece de novo. Os dados das OS não são apagados nesse processo.

## Arquivos que não devem ser enviados ao Git

O `.gitignore` já impede o envio de:
- `acesso_sgat.json`: salt e hash da senha do administrador.
- `dados_sgat.json`: ordens de serviço e dados de clientes.
- `*.sgat`: cópias exportadas.
- `.venv/` e caches do Python.

## Observações

- Use vírgula ou ponto como separador decimal, sem separador de milhar: `150`, `150,00` ou `150.50`.
- O controle de acesso protege o programa contra uso casual, mas quem tem acesso aos arquivos da pasta pode apagar o arquivo de senha. Para proteção mais forte dos dados, seria necessário criptografar o arquivo de dados.
