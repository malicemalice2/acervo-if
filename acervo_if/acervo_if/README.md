# Acervo IF

Sistema web acadêmico de gerenciamento de acervo bibliotecário, desenvolvido com Python, Flask, SQLite, HTML, CSS e JavaScript.

## Funcionalidades
- Catálogo com pesquisa por título, autor ou ISBN e filtro por categoria.
- Cadastro e login de usuários.
- Cadastro de livros, autores e categorias.
- Registro de empréstimos e devoluções pela administração.
- Reservas de livros indisponíveis.
- Área do usuário com histórico de empréstimos e reservas.
- Cancelamento de reservas ativas pelo próprio usuário.

## Como executar
1. Instale Python 3.10 ou superior.
2. Abra esta pasta no VS Code.
3. Crie um ambiente virtual:
   - Windows: `py -m venv .venv`
   - Linux/macOS: `python3 -m venv .venv`
4. Ative o ambiente:
   - Windows PowerShell: `.venv\Scripts\Activate.ps1`
   - Windows CMD: `.venv\Scripts\activate`
   - Linux/macOS: `source .venv/bin/activate`
5. Instale dependências: `pip install -r requirements.txt`
6. Execute: `python app.py`
7. Abra `http://127.0.0.1:5000`.

## Acesso de demonstração
- Administrador: `biblioteca@ifbaiano.edu.br`
- Senha inicial: `biblioteca123`

A senha é apenas para demonstração acadêmica. Para executar fora do ambiente local, configure a variável de ambiente `ACERVO_SECRET_KEY` com uma chave própria e altere a senha inicial. O usuário administrador inicial é criado automaticamente apenas no primeiro banco vazio.

## Estrutura
- `app.py`: rotas e regras de aplicação.
- `models.py`: seis classes e relacionamentos do banco.
- `templates/`: páginas HTML.
- `static/css/style.css`: identidade visual.
- `static/js/main.js`: interações da interface.
- `instance/acervo_if.db`: banco SQLite criado na primeira execução.

## Observações acadêmicas
Este é um protótipo funcional para fins didáticos. Antes de usar em uma biblioteca real, é necessário validar regras de empréstimo com a instituição, fortalecer segurança, implementar recuperação de senha, controle de permissões mais completo, auditoria e testes.
