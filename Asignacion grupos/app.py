from flask import Flask, render_template, request
import pandas as pd
import pulp

app = Flask(__name__)

HABILIDADES = ["A", "B", "C", "D"]
GRUPOS = range(5)
TAM_GRUPO = 4


def calcular_grupos(df):
    df["dominante"] = df[HABILIDADES].idxmax(axis=1)
    df.loc[df[HABILIDADES].sum(axis=1) == 0, "dominante"] = "NEUTRO"

    personas = df.index.tolist()

    model = pulp.LpProblem("Balanceo_Grupos", pulp.LpMinimize)

    x = pulp.LpVariable.dicts(
        "x",
        ((p, g) for p in personas for g in GRUPOS),
        cat="Binary"
    )

    # Cada persona en un grupo
    for p in personas:
        model += sum(x[p, g] for g in GRUPOS) == 1

    # Tamaño de grupo
    for g in GRUPOS:
        model += sum(x[p, g] for p in personas) == TAM_GRUPO

    # Dominantes distintas
    for g in GRUPOS:
        for h in HABILIDADES:
            personas_h = df[df["dominante"] == h].index
            model += sum(x[p, g] for p in personas_h) <= 1

    # Balance de habilidades
    promedios = df[HABILIDADES].sum() / len(GRUPOS)

    desv = pulp.LpVariable.dicts(
        "desv",
        ((g, h) for g in GRUPOS for h in HABILIDADES),
        lowBound=0
    )

    for g in GRUPOS:
        for h in HABILIDADES:
            suma = sum(df.loc[p, h] * x[p, g] for p in personas)
            model += suma - promedios[h] <= desv[g, h]
            model += promedios[h] - suma <= desv[g, h]

    model += sum(desv[g, h] for g in GRUPOS for h in HABILIDADES)

    model.solve()

    grupos = {g: [] for g in GRUPOS}
    puntajes = {g: {h: 0 for h in HABILIDADES} for g in GRUPOS}

    for p in personas:
        for g in GRUPOS:
            if pulp.value(x[p, g]) == 1:
                grupos[g].append(df.loc[p, "Nombres"])
                for h in HABILIDADES:
                    puntajes[g][h] += df.loc[p, h]

    return grupos, puntajes


@app.route("/", methods=["GET", "POST"])
def index():
    grupos = None
    puntajes = None

    if request.method == "POST":

        # ---- CARGA POR EXCEL ----
        if "excel" in request.files and request.files["excel"].filename != "":
            file = request.files["excel"]
            df = pd.read_excel(file)

        # ---- INGRESO MANUAL ----
        else:
            nombres = request.form.getlist("nombre[]")
            if len(nombres) == 0:
                return render_template("index.html", grupos=None)

            data = {
                "Nombres": nombres,
                "A": request.form.getlist("A[]"),
                "B": request.form.getlist("B[]"),
                "C": request.form.getlist("C[]"),
                "D": request.form.getlist("D[]"),
            }

            df = pd.DataFrame(data)
            for h in HABILIDADES:
                df[h] = df[h].astype(int)

        grupos, puntajes = calcular_grupos(df)

    return render_template("index.html", grupos=grupos, puntajes=puntajes)


if __name__ == "__main__":
    app.run(debug=True)

