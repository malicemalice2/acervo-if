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


## Acesso de demonstração
- Administrador: `biblioteca@ifbaiano.edu.br`
- Senha inicial: `biblioteca123`

## Estrutura
- `app.py`: rotas e regras de aplicação.
- `models.py`: seis classes e relacionamentos do banco.
- `templates/`: páginas HTML.
- `static/css/style.css`: identidade visual.
- `static/js/main.js`: interações da interface.
- `instance/acervo_if.db`: banco SQLite criado na primeira execução.
