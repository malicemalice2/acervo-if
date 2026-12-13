import os
from datetime import date, timedelta
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

from models import db, Usuario, Autor, Categoria, Livro, Emprestimo, Reserva


app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "ACERVO_SECRET_KEY", "chave-de-desenvolvimento-acervo-if"
)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///acervo_if.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Entre na sua conta para continuar.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "usuario_id" not in session:
            return redirect(url_for("login"))
        user = db.session.get(Usuario, session["usuario_id"])
        if not user or user.tipo != "admin":
            flash("Acesso restrito à equipe da biblioteca.", "danger")
            return redirect(url_for("index"))
        return fn(*args, **kwargs)

    return wrapper


@app.context_processor
def inject_user():
    user = db.session.get(Usuario, session["usuario_id"]) if session.get("usuario_id") else None
    return {"usuario_logado": user}


@app.route("/")
def index():
    termo = request.args.get("q", "").strip()
    categoria_id = request.args.get("categoria", type=int)
    query = Livro.query

    if termo:
        query = query.join(Autor).filter(
            db.or_(
                Livro.titulo.ilike(f"%{termo}%"),
                Autor.nome.ilike(f"%{termo}%"),
                Livro.isbn.ilike(f"%{termo}%"),
            )
        )
    if categoria_id:
        query = query.filter(Livro.categoria_id == categoria_id)

    livros = query.order_by(Livro.titulo).all()
    categorias = Categoria.query.order_by(Categoria.nome).all()
    return render_template(
        "index.html",
        livros=livros,
        categorias=categorias,
        termo=termo,
        categoria_selecionada=categoria_id,
    )


@app.route("/livro/<int:livro_id>")
def detalhe_livro(livro_id):
    livro = db.get_or_404(Livro, livro_id)
    return render_template("livro.html", livro=livro)


@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        matricula = request.form.get("matricula", "").strip()
        senha = request.form.get("senha", "")

        if not nome or not email or len(senha) < 6:
            flash("Preencha os campos corretamente. A senha deve ter pelo menos 6 caracteres.", "danger")
        elif Usuario.query.filter_by(email=email).first():
            flash("Este e-mail já está cadastrado.", "danger")
        else:
            user = Usuario(
                nome=nome,
                email=email,
                matricula=matricula,
                senha_hash=generate_password_hash(senha),
                tipo="aluno",
            )
            db.session.add(user)
            db.session.commit()
            flash("Cadastro realizado! Agora entre na sua conta.", "success")
            return redirect(url_for("login"))
    return render_template("cadastro.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        user = Usuario.query.filter_by(email=email).first()
        if user and user.fazer_login(senha):
            session["usuario_id"] = user.id
            flash(f"Bem-vindo(a), {user.nome}!", "success")
            return redirect(url_for("admin" if user.tipo == "admin" else "index"))
        flash("E-mail ou senha incorretos.", "danger")
    return render_template("login.html")


@app.route("/sair")
def sair():
    session.clear()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("index"))


@app.route("/reservar/<int:livro_id>", methods=["POST"])
@login_required
def reservar(livro_id):
    livro = db.get_or_404(Livro, livro_id)
    user_id = session["usuario_id"]

    if livro.esta_disponivel():
        flash("Este livro está disponível para empréstimo. Procure a biblioteca para retirar.", "info")
    elif Reserva.query.filter_by(usuario_id=user_id, livro_id=livro_id, status="ativa").first():
        flash("Você já possui uma reserva ativa deste livro.", "warning")
    else:
        db.session.add(Reserva(usuario_id=user_id, livro_id=livro_id))
        db.session.commit()
        flash("Reserva registrada!", "success")
    return redirect(url_for("detalhe_livro", livro_id=livro_id))


@app.route("/reserva/cancelar/<int:reserva_id>", methods=["POST"])
@login_required
def cancelar_reserva(reserva_id):
    reserva = db.get_or_404(Reserva, reserva_id)
    if reserva.usuario_id != session["usuario_id"]:
        flash("Você não tem permissão para cancelar esta reserva.", "danger")
    elif reserva.cancelar():
        db.session.commit()
        flash("Reserva cancelada.", "success")
    else:
        flash("Esta reserva não está mais ativa.", "info")
    return redirect(url_for("meus_registros"))


@app.route("/meus-registros")
@login_required
def meus_registros():
    user = db.session.get(Usuario, session["usuario_id"])
    emprestimos = user.consultar_historico()
    reservas = Reserva.query.filter_by(usuario_id=user.id).order_by(Reserva.data_reserva.desc()).all()
    return render_template("meus_registros.html", emprestimos=emprestimos, reservas=reservas)


@app.route("/admin")
@admin_required
def admin():
    return render_template(
        "admin.html",
        total_livros=Livro.query.count(),
        total_usuarios=Usuario.query.count(),
        emprestimos_ativos=Emprestimo.query.filter_by(status="ativo").count(),
        reservas=Reserva.query.filter_by(status="ativa").count(),
        livros=Livro.query.order_by(Livro.id.desc()).limit(8).all(),
        emprestimos=Emprestimo.query.filter_by(status="ativo").order_by(Emprestimo.data_emprestimo.desc()).limit(8).all(),
    )


@app.route("/admin/livros", methods=["GET", "POST"])
@admin_required
def admin_livros():
    if request.method == "POST":
        titulo = request.form.get("titulo", "").strip()
        autor_nome = request.form.get("autor", "").strip()
        categoria_nome = request.form.get("categoria", "").strip()

        try:
            quantidade = int(request.form.get("quantidade", 1))
            ano_texto = request.form.get("ano", "").strip()
            ano = int(ano_texto) if ano_texto else None
        except ValueError:
            flash("Informe valores numéricos válidos para quantidade e ano.", "danger")
            return redirect(url_for("admin_livros"))

        if not titulo or not autor_nome or not categoria_nome or quantidade < 1:
            flash("Preencha título, autor, categoria e uma quantidade válida.", "danger")
            return redirect(url_for("admin_livros"))

        autor = Autor.query.filter_by(nome=autor_nome).first()
        if not autor:
            autor = Autor(nome=autor_nome)
            db.session.add(autor)

        categoria = Categoria.query.filter_by(nome=categoria_nome).first()
        if not categoria:
            categoria = Categoria(nome=categoria_nome)
            db.session.add(categoria)

        db.session.flush()
        livro = Livro(
            titulo=titulo,
            isbn=request.form.get("isbn", "").strip(),
            descricao=request.form.get("descricao", "").strip(),
            ano=ano,
            quantidade=quantidade,
            disponiveis=quantidade,
            autor_id=autor.id,
            categoria_id=categoria.id,
        )
        db.session.add(livro)
        db.session.commit()
        flash("Livro cadastrado com sucesso!", "success")
        return redirect(url_for("admin_livros"))

    return render_template("admin_livros.html", livros=Livro.query.order_by(Livro.titulo).all())


@app.route("/admin/livros/editar/<int:livro_id>", methods=["GET", "POST"])
@admin_required
def editar_livro(livro_id):
    livro = db.get_or_404(Livro, livro_id)

    if request.method == "POST":
        titulo = request.form.get("titulo", "").strip()
        autor_nome = request.form.get("autor", "").strip()
        categoria_nome = request.form.get("categoria", "").strip()
        isbn = request.form.get("isbn", "").strip()
        descricao = request.form.get("descricao", "").strip()

        try:
            quantidade = int(request.form.get("quantidade", livro.quantidade))
            ano_texto = request.form.get("ano", "").strip()
            ano = int(ano_texto) if ano_texto else None
        except ValueError:
            flash("Informe valores numéricos válidos para quantidade e ano.", "danger")
            return redirect(url_for("editar_livro", livro_id=livro.id))

        exemplares_emprestados = livro.quantidade - livro.disponiveis
        if not titulo or not autor_nome or not categoria_nome or quantidade < 1:
            flash("Preencha título, autor, categoria e uma quantidade válida.", "danger")
        elif quantidade < exemplares_emprestados:
            flash(
                f"Não é possível definir menos de {exemplares_emprestados} exemplares: "
                "essa quantidade está emprestada no momento.",
                "danger",
            )
        else:
            autor = Autor.query.filter_by(nome=autor_nome).first()
            if not autor:
                autor = Autor(nome=autor_nome)
                db.session.add(autor)

            categoria = Categoria.query.filter_by(nome=categoria_nome).first()
            if not categoria:
                categoria = Categoria(nome=categoria_nome)
                db.session.add(categoria)

            db.session.flush()
            livro.titulo = titulo
            livro.isbn = isbn
            livro.descricao = descricao
            livro.ano = ano
            livro.quantidade = quantidade
            livro.disponiveis = quantidade - exemplares_emprestados
            livro.autor_id = autor.id
            livro.categoria_id = categoria.id
            db.session.commit()
            flash("Livro atualizado com sucesso!", "success")
            return redirect(url_for("admin_livros"))

    return render_template("editar_livro.html", livro=livro)


@app.route("/admin/livros/remover/<int:livro_id>", methods=["POST"])
@admin_required
def remover_livro(livro_id):
    livro = db.get_or_404(Livro, livro_id)

    # Mantém a integridade do histórico e das reservas vinculadas ao livro.
    if livro.emprestimos or livro.reservas:
        flash(
            "Este livro não pode ser removido porque possui empréstimos ou reservas "
            "registrados. Edite os dados ou mantenha o registro no acervo.",
            "warning",
        )
        return redirect(url_for("admin_livros"))

    db.session.delete(livro)
    db.session.commit()
    flash("Livro removido do acervo com sucesso.", "success")
    return redirect(url_for("admin_livros"))



@app.route("/admin/emprestimo", methods=["GET", "POST"])
@admin_required
def admin_emprestimo():
    if request.method == "POST":
        try:
            usuario_id = int(request.form["usuario_id"])
            livro_id = int(request.form["livro_id"])
        except (KeyError, ValueError):
            flash("Selecione um usuário e um livro válidos.", "danger")
            return redirect(url_for("admin_emprestimo"))

        user = db.session.get(Usuario, usuario_id)
        livro = db.session.get(Livro, livro_id)
        if not user or user.tipo != "aluno" or not livro:
            flash("Selecione um aluno e um livro válidos.", "danger")
        elif not livro.atualizar_estoque(-1):
            flash("Não há exemplares disponíveis.", "warning")
        else:
            emprestimo = Emprestimo(
                usuario_id=user.id,
                livro_id=livro.id,
                data_emprestimo=date.today(),
                data_devolucao_prevista=date.today() + timedelta(days=14),
            )
            db.session.add(emprestimo)
            db.session.commit()
            flash("Empréstimo registrado por 14 dias.", "success")
            return redirect(url_for("admin"))

    return render_template(
        "admin_emprestimo.html",
        usuarios=Usuario.query.filter_by(tipo="aluno").order_by(Usuario.nome).all(),
        livros=Livro.query.filter(Livro.disponiveis > 0).order_by(Livro.titulo).all(),
    )


@app.route("/admin/devolver/<int:emprestimo_id>", methods=["POST"])
@admin_required
def devolver(emprestimo_id):
    emprestimo = db.get_or_404(Emprestimo, emprestimo_id)
    if emprestimo.registrar_devolucao():
        db.session.commit()
        flash("Devolução registrada!", "success")
    else:
        flash("Este empréstimo já foi devolvido ou não pode ser atualizado.", "info")
    return redirect(url_for("admin"))


def criar_dados_iniciais():
    if not Usuario.query.filter_by(email="biblioteca@ifbaiano.edu.br").first():
        admin_user = Usuario(
            nome="Bibliotecário(a)",
            email="biblioteca@ifbaiano.edu.br",
            matricula="",
            senha_hash=generate_password_hash("biblioteca123"),
            tipo="admin",
        )
        db.session.add(admin_user)

    if Livro.query.count() == 0:
        cat1 = Categoria(nome="Literatura")
        cat2 = Categoria(nome="Tecnologia")
        aut1 = Autor(nome="Machado de Assis")
        aut2 = Autor(nome="Introdução à Computação")
        db.session.add_all([cat1, cat2, aut1, aut2])
        db.session.flush()
        db.session.add_all(
            [
                Livro(
                    titulo="Dom Casmurro",
                    isbn="9788535902818",
                    descricao="Romance clássico da literatura brasileira.",
                    ano=1899,
                    quantidade=3,
                    disponiveis=3,
                    autor_id=aut1.id,
                    categoria_id=cat1.id,
                ),
                Livro(
                    titulo="Fundamentos de Computação",
                    isbn="9780000000001",
                    descricao="Obra introdutória sobre conceitos de computação.",
                    ano=2022,
                    quantidade=2,
                    disponiveis=2,
                    autor_id=aut2.id,
                    categoria_id=cat2.id,
                ),
            ]
        )
    db.session.commit()


with app.app_context():
    db.create_all()
    criar_dados_iniciais()


if __name__ == "__main__":
    app.run(debug=True)
