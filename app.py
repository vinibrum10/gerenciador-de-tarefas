from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'chave-segura-trocar-em-producao')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///tarefas.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ──────────────────────────────────────────
#  MODEL
# ──────────────────────────────────────────
class Tarefa(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    titulo       = db.Column(db.String(200), nullable=False)
    descricao    = db.Column(db.Text)
    status       = db.Column(db.String(20),  default='pendente')   # pendente | em_andamento | concluida
    prioridade   = db.Column(db.String(10),  default='media')      # baixa | media | alta
    responsavel  = db.Column(db.String(100))
    prazo        = db.Column(db.Date)
    criado_em    = db.Column(db.DateTime, default=datetime.utcnow)
    atualizado_em= db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def atrasada(self):
        return bool(self.prazo and self.status != 'concluida' and self.prazo < date.today())

    @property
    def prazo_formatado(self):
        return self.prazo.strftime('%d/%m/%Y') if self.prazo else '—'

    @property
    def dias_restantes(self):
        if not self.prazo or self.status == 'concluida':
            return None
        delta = (self.prazo - date.today()).days
        return delta


# ──────────────────────────────────────────
#  ROTAS
# ──────────────────────────────────────────
@app.route('/')
def dashboard():
    tarefas      = Tarefa.query.all()
    total        = len(tarefas)
    pendentes    = sum(1 for t in tarefas if t.status == 'pendente')
    em_andamento = sum(1 for t in tarefas if t.status == 'em_andamento')
    concluidas   = sum(1 for t in tarefas if t.status == 'concluida')
    atrasadas    = sum(1 for t in tarefas if t.atrasada)
    pct          = round(concluidas / total * 100) if total else 0
    recentes     = Tarefa.query.order_by(Tarefa.criado_em.desc()).limit(6).all()
    urgentes     = Tarefa.query.filter(
                       Tarefa.status != 'concluida',
                       Tarefa.prioridade == 'alta'
                   ).order_by(Tarefa.prazo).limit(5).all()
    return render_template('dashboard.html',
        total=total, pendentes=pendentes, em_andamento=em_andamento,
        concluidas=concluidas, atrasadas=atrasadas, pct=pct,
        recentes=recentes, urgentes=urgentes)


@app.route('/tarefas')
def tarefas():
    status_f      = request.args.get('status', '')
    prioridade_f  = request.args.get('prioridade', '')
    responsavel_f = request.args.get('responsavel', '')
    busca         = request.args.get('busca', '')

    q = Tarefa.query
    if status_f:      q = q.filter_by(status=status_f)
    if prioridade_f:  q = q.filter_by(prioridade=prioridade_f)
    if responsavel_f: q = q.filter(Tarefa.responsavel.ilike(f'%{responsavel_f}%'))
    if busca:         q = q.filter(Tarefa.titulo.ilike(f'%{busca}%'))

    lista        = q.order_by(Tarefa.criado_em.desc()).all()
    responsaveis = [r[0] for r in db.session.query(Tarefa.responsavel).distinct() if r[0]]

    return render_template('tasks.html', tarefas=lista,
        status_f=status_f, prioridade_f=prioridade_f,
        responsavel_f=responsavel_f, busca=busca,
        responsaveis=responsaveis)


@app.route('/kanban')
def kanban():
    pendentes    = Tarefa.query.filter_by(status='pendente').order_by(Tarefa.prazo).all()
    em_andamento = Tarefa.query.filter_by(status='em_andamento').order_by(Tarefa.prazo).all()
    concluidas   = Tarefa.query.filter_by(status='concluida').order_by(Tarefa.atualizado_em.desc()).all()
    return render_template('kanban.html',
        pendentes=pendentes, em_andamento=em_andamento, concluidas=concluidas)


@app.route('/nova', methods=['GET', 'POST'])
def nova_tarefa():
    if request.method == 'POST':
        prazo_str = request.form.get('prazo')
        prazo     = datetime.strptime(prazo_str, '%Y-%m-%d').date() if prazo_str else None
        tarefa = Tarefa(
            titulo      = request.form['titulo'],
            descricao   = request.form.get('descricao'),
            status      = request.form.get('status', 'pendente'),
            prioridade  = request.form.get('prioridade', 'media'),
            responsavel = request.form.get('responsavel'),
            prazo       = prazo,
        )
        db.session.add(tarefa)
        db.session.commit()
        flash('Tarefa criada com sucesso!', 'success')
        return redirect(url_for('tarefas'))
    return render_template('form.html', tarefa=None, titulo_pagina='Nova Tarefa')


@app.route('/editar/<int:id>', methods=['GET', 'POST'])
def editar_tarefa(id):
    tarefa = db.get_or_404(Tarefa, id)
    if request.method == 'POST':
        prazo_str         = request.form.get('prazo')
        tarefa.titulo     = request.form['titulo']
        tarefa.descricao  = request.form.get('descricao')
        tarefa.status     = request.form.get('status', 'pendente')
        tarefa.prioridade = request.form.get('prioridade', 'media')
        tarefa.responsavel= request.form.get('responsavel')
        tarefa.prazo      = datetime.strptime(prazo_str, '%Y-%m-%d').date() if prazo_str else None
        tarefa.atualizado_em = datetime.utcnow()
        db.session.commit()
        flash('Tarefa atualizada!', 'success')
        return redirect(url_for('tarefas'))
    return render_template('form.html', tarefa=tarefa, titulo_pagina='Editar Tarefa')


@app.route('/excluir/<int:id>')
def excluir_tarefa(id):
    tarefa = db.get_or_404(Tarefa, id)
    db.session.delete(tarefa)
    db.session.commit()
    flash('Tarefa excluída.', 'info')
    return redirect(url_for('tarefas'))


@app.route('/status/<int:id>/<novo_status>')
def mudar_status(id, novo_status):
    tarefa = db.get_or_404(Tarefa, id)
    if novo_status in ['pendente', 'em_andamento', 'concluida']:
        tarefa.status        = novo_status
        tarefa.atualizado_em = datetime.utcnow()
        db.session.commit()
    return redirect(request.referrer or url_for('tarefas'))


# ──────────────────────────────────────────
#  INIT
# ──────────────────────────────────────────
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
