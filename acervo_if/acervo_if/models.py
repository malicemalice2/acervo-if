from datetime import date

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash


db = SQLAlchemy()


class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    matricula = db.Column(db.String(30))
    senha_hash = db.Column(db.String(255), nullable=False)
    tipo = db.Column(db.String(20), default="aluno", nullable=False)

    emprestimos = db.relationship("Emprestimo", back_populates="usuario")
    reservas = db.relationship("Reserva", back_populates="usuario")

    def fazer_login(self, senha):
        """Confere a senha informada com o hash armazenado."""
        return check_password_hash(self.senha_hash, senha)

    def consultar_historico(self):
        """Retorna os empréstimos do usuário, do mais recente ao mais antigo."""
        return sorted(
            self.emprestimos,
            key=lambda emprestimo: emprestimo.data_emprestimo,
            reverse=True,
        )


class Autor(db.Model):
    __tablename__ = "autores"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    biografia = db.Column(db.Text)

    livros = db.relationship("Livro", back_populates="autor")

    def listar_livros(self):
        return sorted(self.livros, key=lambda livro: livro.titulo.lower())


class Categoria(db.Model):
    __tablename__ = "categorias"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(80), unique=True, nullable=False)
    descricao = db.Column(db.Text)

    livros = db.relationship("Livro", back_populates="categoria")

    def listar_livros(self):
        return sorted(self.livros, key=lambda livro: livro.titulo.lower())


class Livro(db.Model):
    __tablename__ = "livros"

    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(180), nullable=False)
    isbn = db.Column(db.String(30))
    descricao = db.Column(db.Text)
    ano = db.Column(db.Integer)
    quantidade = db.Column(db.Integer, default=1, nullable=False)
    disponiveis = db.Column(db.Integer, default=1, nullable=False)
    autor_id = db.Column(db.Integer, db.ForeignKey("autores.id"), nullable=False)
    categoria_id = db.Column(db.Integer, db.ForeignKey("categorias.id"), nullable=False)

    autor = db.relationship("Autor", back_populates="livros")
    categoria = db.relationship("Categoria", back_populates="livros")
    emprestimos = db.relationship("Emprestimo", back_populates="livro")
    reservas = db.relationship("Reserva", back_populates="livro")

    def esta_disponivel(self):
        return self.disponiveis > 0

    def atualizar_estoque(self, quantidade):
        """Atualiza exemplares disponíveis sem ultrapassar o total cadastrado."""
        novo_total = self.disponiveis + quantidade
        if novo_total < 0 or novo_total > self.quantidade:
            return False
        self.disponiveis = novo_total
        return True


class Emprestimo(db.Model):
    __tablename__ = "emprestimos"

    id = db.Column(db.Integer, primary_key=True)
    data_emprestimo = db.Column(db.Date, default=date.today, nullable=False)
    data_devolucao_prevista = db.Column(db.Date, nullable=False)
    data_devolucao_real = db.Column(db.Date)
    status = db.Column(db.String(20), default="ativo", nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    livro_id = db.Column(db.Integer, db.ForeignKey("livros.id"), nullable=False)

    usuario = db.relationship("Usuario", back_populates="emprestimos")
    livro = db.relationship("Livro", back_populates="emprestimos")

    def registrar_devolucao(self):
        """Registra a devolução e devolve uma unidade ao estoque uma única vez."""
        if self.status != "ativo" or not self.livro:
            return False
        if not self.livro.atualizar_estoque(1):
            return False
        self.status = "devolvido"
        self.data_devolucao_real = date.today()
        return True

    def esta_atrasado(self):
        return self.status == "ativo" and date.today() > self.data_devolucao_prevista


class Reserva(db.Model):
    __tablename__ = "reservas"

    id = db.Column(db.Integer, primary_key=True)
    data_reserva = db.Column(db.Date, default=date.today, nullable=False)
    status = db.Column(db.String(20), default="ativa", nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    livro_id = db.Column(db.Integer, db.ForeignKey("livros.id"), nullable=False)

    usuario = db.relationship("Usuario", back_populates="reservas")
    livro = db.relationship("Livro", back_populates="reservas")

    def cancelar(self):
        if self.status != "ativa":
            return False
        self.status = "cancelada"
        return True
