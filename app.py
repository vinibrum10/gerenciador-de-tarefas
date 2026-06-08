from flask import Flask, render_template, request, redirect, url_for
import json
import os

app = Flask(__name__)

ARQUIVO = "tarefas.json"

def carregar_tarefas():
    if not os.path.exists(ARQUIVO):
        return []
    with open(ARQUIVO, "r", encoding="utf-8") as f:
        return json.load(f)

def salvar_tarefas(tarefas):
    with open(ARQUIVO, "w", encoding="utf-8") as f:
        json.dump(tarefas, f, ensure_ascii=False, indent=2)

@app.route("/")
def index():
    tarefas = carregar_tarefas()
    return render_template("index.html", tarefas=tarefas)

@app.route("/adicionar", methods=["POST"])
def adicionar():
    texto = request.form.get("tarefa", "").strip()
    if texto:
        tarefas = carregar_tarefas()
        tarefas.append({"id": len(tarefas) + 1, "texto": texto, "feita": False})
        salvar_tarefas(tarefas)
    return redirect(url_for("index"))

@app.route("/concluir/<int:id>")
def concluir(id):
    tarefas = carregar_tarefas()
    for t in tarefas:
        if t["id"] == id:
            t["feita"] = not t["feita"]
    salvar_tarefas(tarefas)
    return redirect(url_for("index"))

@app.route("/excluir/<int:id>")
def excluir(id):
    tarefas = carregar_tarefas()
    tarefas = [t for t in tarefas if t["id"] != id]
    salvar_tarefas(tarefas)
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
