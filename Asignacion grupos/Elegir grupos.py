import pandas as pd
import pulp
ruta='Excel.xlsx'
#Nombres-PuntajeA-PuntajeB-PuntajeC-PuntajeD
habilidades=["A","B","C","D"]
df= pd.read_excel(ruta)

df["dominante"] = df[habilidades].idxmax(axis=1)
df.loc[df[habilidades].sum(axis=1) == 0, "dominante"] = "NEUTRO"

personas= df.index.tolist()
grupos=range(5)

model= pulp.LpProblem("Balanceo Grupos",pulp.LpMinimize)

x=pulp.LpVariable.dicts(
    "x",
    ((p,g) for p in personas for g in grupos),
    cat="Binary"
)

for p in personas:
    model+= sum(x[p,g]for g in grupos)==1

for g in grupos:
    model += sum(x[p,g] for p in personas)==4

for g in grupos:
    for h in habilidades:
        personas_h = df[df["dominante"]== h].index
        model +=sum(x[p,g] for p in personas_h) <=1

promedios = df[habilidades].sum() / len (grupos)

desv=pulp.LpVariable.dicts(
    "desv",
    ((g,h) for g in grupos for h in habilidades),
    lowBound=0
)

for g in grupos:
    for h in habilidades:
        suma= sum(df.loc[p,h]* x[p,g] for p in personas)
        model += suma - promedios[h] <= desv[g,h]
        model +=promedios[h] - suma<= desv[g,h]

model += sum(desv[g,h] for g in grupos for h in habilidades)

model.solve()

grupos_finales= {g:[] for g in grupos}

for p in personas:
    for g in grupos:
        if pulp.value(x[p,g])==1:
            grupos_finales[g].append(df.loc[p,"Nombres"])


for g, miembros in grupos_finales.items():
    print(f"Grupo {g+1}: {miembros}")