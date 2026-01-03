
# imports
import numpy as np
import duckdb as dd
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
#%%

# carga de archivos y tablas

# año completo
views_ano = pd.read_csv(
    r'C:\Users\Manuel\Desktop\auditoria_neon\tablas\views_2025.csv',
    encoding='utf-16', skiprows=2
)

historias= pd.read_csv(
    r'C:\Users\Manuel\Desktop\auditoria_neon\tablas\historias.csv')

reels= pd.read_csv(
    r'C:\Users\Manuel\Desktop\auditoria_neon\tablas\reels.csv')

labels = pd.read_csv(
    r"C:\Users\Manuel\Desktop\auditoria_neon\tablas\reels_labels.csv"
)

#%% 

# joins necesarios y creaciones de tablas nuevas

# limpieza de views anuales

views_query = """
                SELECT Date AS Fecha, "Primary" AS Cantidad
                FROM views_ano
                WHERE "Primary" >0

"""
views_semestre=  dd.query(views_query).df()

views_semestre['Fecha'] = pd.to_datetime(views_semestre['Fecha'])

views_semestre['Anio'] = views_semestre['Fecha'].dt.year
views_semestre['Mes']  = views_semestre['Fecha'].dt.month
views_semestre['Dia']  = views_semestre['Fecha'].dt.day


#%%


views_mensuales = (
    views_semestre
    .groupby(['Anio', 'Mes'], as_index=False)
    .agg(views_mes=('Cantidad', 'sum'))
)

#%%
historias_limpias_query= """ SELECT
    EXTRACT(year  FROM STRPTIME("Hora de publicación", '%m/%d/%Y %H:%M')) AS anio,
    EXTRACT(month FROM STRPTIME("Hora de publicación", '%m/%d/%Y %H:%M')) AS mes,
    EXTRACT(day   FROM STRPTIME("Hora de publicación", '%m/%d/%Y %H:%M')) AS dia,
    EXTRACT(hour  FROM STRPTIME("Hora de publicación", '%m/%d/%Y %H:%M')) AS hora,

    Descripción,
    "Duración (segundos)",
    Visualizaciones,
    Alcance,
    "Me gusta",
    "Veces que se compartió",
    Seguimientos,
    "Visitas al perfil",
    Respuestas,
    "Clics en el enlace",
    Navegación,
    "Toques en stickers"

FROM historias
WHERE mes>5
ORDER BY mes ASC, dia ASC;


"""
historias_limpias=dd.query(historias_limpias_query).df()
#%%

reels_limpios_query=""" SELECT
    EXTRACT(year  FROM STRPTIME("Hora de publicación", '%m/%d/%Y %H:%M')) AS anio,
    EXTRACT(month FROM STRPTIME("Hora de publicación", '%m/%d/%Y %H:%M')) AS mes,
    EXTRACT(day   FROM STRPTIME("Hora de publicación", '%m/%d/%Y %H:%M')) AS dia,
    EXTRACT(hour  FROM STRPTIME("Hora de publicación", '%m/%d/%Y %H:%M')) AS hora,

    Descripción,
    "Duración (segundos)",
    Visualizaciones,
    Alcance,
    "Me gusta",
    "Veces que se compartió",
    Seguimientos,
    Comentarios,
    "Veces que se guardó"

FROM reels
WHERE mes>5
ORDER BY mes ASC, dia ASC;
"""
reels_limpios=dd.query(reels_limpios_query).df()

#%% 
#criterios y cocientes


# columnas a agregar en reels_limpios 
"""
play_rate = visualizaciones / alcance
engagement_total = me_gusta + comentarios + compartidos + guardados
engagement_rate_reach = engagement_total / alcance
like_rate = me_gusta / alcance
comment_rate = comentarios / alcance
share_rate = compartidos / alcance
save_rate = guardados / alcance
follow_rate = seguimientos / alcance
"""
# métricas derivadas para reels

reels_limpios = reels_limpios.copy()

# para evitar divisiones por cero
reels_limpios["Alcance"] = reels_limpios["Alcance"].replace(0, np.nan)

# play rate
reels_limpios["play_rate"] = (
    reels_limpios["Visualizaciones"] / reels_limpios["Alcance"]
)

# engagement total
reels_limpios["engagement_total"] = (
    reels_limpios["Me gusta"] +
    reels_limpios["Comentarios"] +
    reels_limpios["Veces que se compartió"] +
    reels_limpios["Veces que se guardó"]
)

# engagement rate sobre alcance
reels_limpios["engagement_rate_reach"] = (
    reels_limpios["engagement_total"] / reels_limpios["Alcance"]
)

# rates individuales
reels_limpios["like_rate"] = (
    reels_limpios["Me gusta"] / reels_limpios["Alcance"]
)

reels_limpios["comment_rate"] = (
    reels_limpios["Comentarios"] / reels_limpios["Alcance"]
)

reels_limpios["share_rate"] = (
    reels_limpios["Veces que se compartió"] / reels_limpios["Alcance"]
)

reels_limpios["save_rate"] = (
    reels_limpios["Veces que se guardó"] / reels_limpios["Alcance"]
)

reels_limpios["follow_rate"] = (
    reels_limpios["Seguimientos"] / reels_limpios["Alcance"]
)


#%%



df_final = reels_limpios.merge(
    labels,
    on=["anio", "mes", "dia", "hora", "Descripción"],
    how="left"
)

# creación de bins de duración 

df_final = df_final.copy()

df_final["duracion_bin"] = np.where(
    df_final["Duración (segundos)"] == 0,
    "carrusel",
    pd.cut(
        df_final["Duración (segundos)"],
        bins=[0, 30, 60, 999],
        labels=["corto", "medio", "largo"]
    )
)
# ya esta completo el df con absolutamente todo lo necesario para el analisis de los posts


#%% SANITY CHECK REELS

df = df_final.copy()


print("SANITY CHECK DATASET REELS")

#  Valores negativos 

cols_numericas = [
    "Visualizaciones", "Alcance", "Me gusta", "Comentarios",
    "Veces que se compartió", "Veces que se guardó", "Seguimientos"
]

negativos = df[(df[cols_numericas] < 0).any(axis=1)]

print("1) Valores negativos")
print("Filas con valores negativos:", len(negativos), "\n")


#  Play rate SOLO para reels con duración > 0 (evito carruseles)

df_video = df[df["Duración (segundos)"] > 0]

playrate_alto = df_video[df_video["play_rate"] > 2.5]
playrate_bajo = df_video[df_video["play_rate"] < 0.2]

print("2) Play rate (solo duración > 0)")
print("Play rate > 2.5:", len(playrate_alto))
print("Play rate < 0.2:", len(playrate_bajo), "\n")


# Rates fuera de rangos razonables
rates_cols = [
    "like_rate",
    "comment_rate",
    "share_rate",
    "save_rate",
    "follow_rate",
    "engagement_rate_reach"
]

print("3) Máximos de rates")
for col in rates_cols:
    print(f"{col}: max = {df[col].max():.3f}")
print()

#Engagement total mayor al alcance 

engagement_mal = df[df["engagement_total"] > df["Alcance"]]

print("4) Engagement > Alcance")
print("Casos detectados:", len(engagement_mal), "\n")


# Chequeo de nulos e infinitos

print("5) Nulos e infinitos")

nulos = df.isna().sum()
infinitos = np.isinf(df.select_dtypes(include=[np.number])).sum()

print("Columnas con nulos:\n", nulos[nulos > 0])
print("\nColumnas con infinitos:\n", infinitos[infinitos > 0], "\n")


# Distribuciones clave

print("6) Estadísticos descriptivos (percentiles)")
print(
    df[[
        "play_rate",
        "engagement_rate_reach",
        "like_rate",
        "comment_rate",
        "share_rate",
        "save_rate"
    ]].describe(percentiles=[.05, .25, .5, .75, .9, .95])
)
print()

# Duración vs performance (solo video)

print("7) Duración vs métricas (solo duración > 0)")

duracion_bins = pd.cut(
    df_video["Duración (segundos)"],
    bins=[0, 15, 30, 45, 60, 90, 150]
)

print(
    df_video
    .groupby(duracion_bins)[
        ["play_rate", "engagement_rate_reach", "save_rate"]
    ]
    .mean()
)



#%%
# Comienzo de la seccion de analisis.

#BLOQUE A: ANALISIS DE ENTRADA (HOOK)

df_hook = df_final[df_final["duracion_bin"] != "carrusel"]

print("Cantidad de reels analizados:", len(df_hook))
print()

# --------------------------------------------------
# 1. Play rate promedio con / sin hook visual
# --------------------------------------------------
hook_play = (
    df_hook
    .groupby("hook_visual_3s")["play_rate"]
    .agg(["count", "mean", "median"])
)

print("Play rate según hook_visual_3s")
print(hook_play)
print()

# --------------------------------------------------
# 2. Play rate según mensaje claro en <3s
# --------------------------------------------------
mensaje_play = (
    df_hook
    .groupby("mensaje_claro_3s")["play_rate"]
    .agg(["count", "mean", "median"])
)

print("Play rate según mensaje_claro_3s")
print(mensaje_play)
print()

# --------------------------------------------------
# 3. Hook visual vs mensaje claro (combinados)
# --------------------------------------------------
combo_play = (
    df_hook
    .groupby(["hook_visual_3s", "mensaje_claro_3s"])["play_rate"]
    .agg(["count", "mean", "median"])
    .reset_index()
)

print("Play rate – combinaciones hook / mensaje")
print(combo_play)
print()

# --------------------------------------------------
# 4. Control por duración (clave)
# --------------------------------------------------
duracion_hook = (
    df_hook
    .groupby(["duracion_bin", "hook_visual_3s"])["play_rate"]
    .mean()
    .unstack()
)

print("Play rate por duración y hook visual")
print(duracion_hook)
print()

duracion_mensaje = (
    df_hook
    .groupby(["duracion_bin", "mensaje_claro_3s"])["play_rate"]
    .mean()
    .unstack()
)

print("Play rate por duración y mensaje claro")
print(duracion_mensaje)
print()

# --------------------------------------------------
# 5. Diferencias relativas (%)
# --------------------------------------------------
def diff_pct(df, col_0=0, col_1=1):
    return (df[col_1] / df[col_0] - 1) * 100

print("Lift porcentual del hook visual por duración")
print(diff_pct(duracion_hook).round(1))
print()

print("Lift porcentual del mensaje claro por duración")
print(diff_pct(duracion_mensaje).round(1))
print()


#%% 
# visualizaciones del bloque A

hook_plot = (
    df_hook
    .groupby("hook_visual_3s")["play_rate"]
    .mean()
)

hook_plot.index = ["Sin hook", "Con hook"]

fig, ax = plt.subplots(figsize=(8, 6))

# Crear el gráfico
bars = hook_plot.plot(kind="bar", ax=ax)

# **Ajustar límites del eje Y para enfocar en el rango de datos**
ymin, ymax = hook_plot.min(), hook_plot.max()
ax.set_ylim([ymin * 0.95, ymax * 1.05])  # Reducir margen superior/inferior

plt.ylabel("Play rate promedio")
plt.title("Impacto del hook visual (<3s)")
plt.xticks(rotation=0)
plt.tight_layout()
plt.show()
#%%

mensaje_plot = (
    df_hook
    .groupby("mensaje_claro_3s")["play_rate"]
    .mean()
)


plt.figure()
mensaje_plot.plot(kind="bar")
plt.ylabel("Play rate promedio")
plt.title("Impacto del mensaje claro (<3s)")
plt.tight_layout()
plt.show()
#%%
combo = (
    df_hook
    .groupby(["hook_visual_3s", "mensaje_claro_3s"])["play_rate"]
    .mean()
    .unstack()
)

combo.index = ["Sin hook", "Con hook"]
combo.columns = ["Sin mensaje", "Con mensaje"]

combo.plot(kind="bar")
plt.ylabel("Play rate promedio")
plt.title("Hook visual vs mensaje claro")
plt.xticks(rotation=0)

# Leyenda horizontal en la parte superior
plt.legend(title="Mensaje claro", loc='upper center', bbox_to_anchor=(0.5, 1.15), 
           ncol=2, fancybox=True, shadow=True)
plt.tight_layout()
plt.show()
#%%
ax = duracion_mensaje.plot(kind="bar")
ax.set_ylabel("Play rate promedio")
ax.legend_.remove()  
plt.xticks(rotation=0)
plt.tight_layout()
plt.show()



#%%


# promedio de play_rate por duración y hook visual
hook_duracion = (
    df_final[df_final["Duración (segundos)"] > 0]
    .groupby(["duracion_bin", "hook_visual_3s"])["play_rate"]
    .mean()
    .unstack()
)

# plot
hook_duracion.plot(kind="bar")
plt.ylabel("Play rate promedio")
plt.xlabel("Duración del reel")
plt.xticks(rotation=0)
plt.legend(title="Hook visual <3s", loc="best")
plt.tight_layout()
plt.show()
#%%
#BLOQUE B
sns.set(style="whitegrid")
plt.rcParams["figure.figsize"] = (10,6)

valor_categoria = (
    df
    .groupby("categoria_contenido")
    .agg(
        reels=("Visualizaciones", "count"),
        save_rate_mean=("save_rate", "mean"),
        save_rate_median=("save_rate", "median"),
        comment_rate_mean=("comment_rate", "mean"),
        comment_rate_median=("comment_rate", "median")
    )
    .sort_values("save_rate_mean", ascending=False)
)

valor_categoria

valor_categoria["save_rate_mean"].plot(kind="bar")
plt.title("Save rate promedio por categoría de contenido")
plt.ylabel("Save rate")
plt.xlabel("Categoría de contenido")
plt.tight_layout()
plt.show()
#%%

# Configurar el estilo
plt.figure(figsize=(10, 7))

# Crear el scatter con tamaño proporcional a otra métrica (ej: engagement_total)
if 'engagement_total_mean' in valor_categoria.columns:
    sizes = valor_categoria['engagement_total_mean'] / valor_categoria['engagement_total_mean'].max() * 300
else:
    sizes = 100  # Tamaño fijo si no hay métrica

# Crear scatter con colores por categoría
scatter = plt.scatter(
    valor_categoria["save_rate_mean"],
    valor_categoria["comment_rate_mean"],
    s=sizes,
    c=range(len(valor_categoria)),  # Colores diferentes
    cmap='tab20c',
    alpha=0.8,
    edgecolors='black',
    linewidth=0.5
)

# Agregar etiquetas con mejoras
for cat, row in valor_categoria.iterrows():
    # Posicionar etiquetas inteligentemente para evitar solapamiento
    offset_x = (valor_categoria["save_rate_mean"].max() - valor_categoria["save_rate_mean"].min()) * 0.02
    offset_y = (valor_categoria["comment_rate_mean"].max() - valor_categoria["comment_rate_mean"].min()) * 0.02
    
    plt.text(
        row["save_rate_mean"] + offset_x,
        row["comment_rate_mean"] + offset_y,
        cat,
        fontsize=9,
        fontweight='medium',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7, edgecolor='none')
    )

# Agregar líneas de referencia para la media
plt.axhline(y=valor_categoria["comment_rate_mean"].mean(), 
            color='gray', linestyle='--', alpha=0.5, linewidth=0.8)
plt.axvline(x=valor_categoria["save_rate_mean"].mean(), 
            color='gray', linestyle='--', alpha=0.5, linewidth=0.8)

# Cuadrante de alto valor (arriba-derecha)
max_save = valor_categoria["save_rate_mean"].max()
max_comment = valor_categoria["comment_rate_mean"].max()
min_save = valor_categoria["save_rate_mean"].min()
min_comment = valor_categoria["comment_rate_mean"].min()

# Sombrear cuadrantes
plt.fill_between([valor_categoria["save_rate_mean"].mean(), max_save * 1.05],
                 [valor_categoria["comment_rate_mean"].mean(), valor_categoria["comment_rate_mean"].mean()],
                 [max_comment * 1.05, max_comment * 1.05],
                 color='green', alpha=0.05, label='Alto valor')

plt.xlabel("Save rate promedio", fontsize=12, fontweight='bold')
plt.ylabel("Comment rate promedio", fontsize=12, fontweight='bold')
plt.title("Mapa de valor: Guardar vs Comentar por Categoría", fontsize=14, fontweight='bold', pad=20)

# Mejorar los ticks
plt.xticks(fontsize=10)
plt.yticks(fontsize=10)

# Agregar grid
plt.grid(True, alpha=0.3, linestyle='--')

# Agregar leyenda para tamaños si aplica
if 'engagement_total_mean' in valor_categoria.columns:
    # Crear una leyenda personalizada para tamaños
    handles = [plt.scatter([], [], s=100, alpha=0.6, edgecolors='black', color='gray'),
               plt.scatter([], [], s=200, alpha=0.6, edgecolors='black', color='gray'),
               plt.scatter([], [], s=300, alpha=0.6, edgecolors='black', color='gray')]
    labels = ['Bajo engagement', 'Medio engagement', 'Alto engagement']
    plt.legend(handles, labels, title='Tamaño = Engagement', loc='upper left', bbox_to_anchor=(1.02, 1))

plt.tight_layout()
plt.show()


#%%

mensaje_valor = (
    df
    .groupby("mensaje_claro_3s")
    .agg(
        reels=("Visualizaciones", "count"),
        save_rate_mean=("save_rate", "mean"),
        comment_rate_mean=("comment_rate", "mean"),
        play_rate_mean=("play_rate", "mean")
    )
)

mensaje_valor.index = ["Sin mensaje claro", "Con mensaje claro"]
mensaje_valor




mensaje_valor[["save_rate_mean", "comment_rate_mean"]].plot(kind="bar")
plt.title("Impacto del mensaje claro en métricas de valor")
plt.ylabel("Rate")
plt.xlabel("")
plt.xticks(rotation=0)
plt.tight_layout()
plt.show()


#%%
mensaje_duracion = (
    df
    .groupby(["duracion_bin", "mensaje_claro_3s"])
    .agg(
        save_rate=("save_rate", "mean"),
        comment_rate=("comment_rate", "mean"),
        play_rate=("play_rate", "mean")
    )
    .reset_index()
)

mensaje_duracion






#%%
#%%
# Filtrar para excluir "carrusel" si existe en duracion_bin
mensaje_duracion_filtrado = mensaje_duracion[~mensaje_duracion['duracion_bin'].astype(str).str.contains('carrusel', case=False, na=False)]

plt.figure(figsize=(14, 8))

# Crear tabla pivot
pivot_data = mensaje_duracion_filtrado.pivot_table(
    index='duracion_bin', 
    columns='mensaje_claro_3s', 
    values='save_rate',
    aggfunc='mean'
)

# Ordenar duraciones lógicamente (si son numéricas o tienen orden)
if pivot_data.index.dtype in ['int64', 'float64']:
    pivot_data = pivot_data.sort_index()
elif all(isinstance(x, str) and x.replace('.', '').isdigit() for x in pivot_data.index):
    # Si son strings que representan números
    pivot_data.index = pivot_data.index.astype(float)
    pivot_data = pivot_data.sort_index()
    pivot_data.index = pivot_data.index.astype(str)

# Renombrar columnas
pivot_data.columns = ['Sin mensaje', 'Con mensaje'] if len(pivot_data.columns) == 2 else pivot_data.columns

# Crear gráfico de barras agrupadas
x = np.arange(len(pivot_data))
width = 0.35

fig, ax = plt.subplots(figsize=(14, 8))

# Usar la misma paleta de colores que en el segundo código
# Paleta basada en seaborn/matplotlib estándar
color_sin = 'steelblue'  # Color para "Sin mensaje"
color_con = 'coral'      # Color para "Con mensaje"

bars1 = ax.bar(x - width/2, pivot_data.iloc[:, 0], width, 
               label=pivot_data.columns[0], 
               color=color_sin, 
               alpha=0.85, 
               edgecolor='white',
               linewidth=1.5)

bars2 = ax.bar(x + width/2, pivot_data.iloc[:, 1], width, 
               label=pivot_data.columns[1], 
               color=color_con, 
               alpha=0.85, 
               edgecolor='white',
               linewidth=1.5)

# Agregar valores en las barras con mejor formato
def autolabel(bars, color='black'):
    for bar in bars:
        height = bar.get_height()
        # Formato condicional basado en el valor
        if height > pivot_data.values.mean():
            weight = 'bold'
            fontsize = 10
        else:
            weight = 'normal'
            fontsize = 9
            
        ax.annotate(f'{height:.4f}',
                   xy=(bar.get_x() + bar.get_width() / 2, height),
                   xytext=(0, 8 if height > 0 else -8),  # offset dinámico
                   textcoords="offset points",
                   ha='center', 
                   va='bottom' if height > 0 else 'top', 
                   fontsize=fontsize, 
                   fontweight=weight,
                   color=color)

autolabel(bars1, 'darkblue')
autolabel(bars2, 'darkred')

# Calcular y mostrar diferencias con mejor visualización
for i, (idx, row) in enumerate(pivot_data.iterrows()):
    if len(row) >= 2 and not any(pd.isna(row)):
        diff = row.iloc[1] - row.iloc[0]
        diff_pct = (diff / row.iloc[0]) * 100 if row.iloc[0] > 0 else 0
        
        # Color basado en magnitud de diferencia (usando misma paleta)
        if abs(diff_pct) > 10:
            diff_color = 'lightgreen' if diff > 0 else 'lightcoral'
            diff_alpha = 0.3
        else:
            diff_color = 'gold' if diff > 0 else 'orange'
            diff_alpha = 0.2
        
        # Línea de diferencia con sombra
        ax.plot([i - width/2, i + width/2], 
                [row.iloc[0], row.iloc[1]], 
                color='black', linewidth=2, alpha=0.8, zorder=1)
        
        # Punto en el medio de la línea
        mid_x = i
        mid_y = (row.iloc[0] + row.iloc[1]) / 2
        ax.scatter(mid_x, mid_y, color='white', s=50, 
                  edgecolor='black', linewidth=1, zorder=2)
        
        # Texto de diferencia mejorado
        ax.text(mid_x, max(row) * 1.08, 
                f'Δ: {diff:+.4f}\n({diff_pct:+.1f}%)',
                ha='center', 
                fontsize=9, 
                fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.3', 
                         facecolor=diff_color, 
                         alpha=diff_alpha,
                         edgecolor='black'))

# Mejorar ejes y títulos
ax.set_xlabel('Duración del Reel', fontsize=13, fontweight='bold', labelpad=15)
ax.set_ylabel('Save Rate Promedio', fontsize=13, fontweight='bold', labelpad=15)
ax.set_title('Impacto del Mensaje Claro (<3s) en Save Rate por Duración', 
             fontsize=16, fontweight='bold', pad=25)

ax.set_xticks(x)
ax.set_xticklabels(pivot_data.index, fontsize=11, fontweight='medium')

# **ELIMINAR la leyenda de abajo a la izquierda (comentada)**
# legend = ax.legend(title='Mensaje Claro', 
#                    fontsize=11, 
#                    title_fontsize=12,
#                    loc='upper left',
#                    frameon=True,
#                    fancybox=True,
#                    shadow=True,
#                    borderpad=1)
# legend.get_frame().set_facecolor('#F8F9FA')
# legend.get_frame().set_edgecolor('gray')

# En su lugar, agregar una anotación simple en una esquina que no estorbe
ax.text(0.02, 0.98, '▬ Sin mensaje\n▬ Con mensaje',
        transform=ax.transAxes,
        fontsize=10,
        verticalalignment='top',
        bbox=dict(boxstyle='round', facecolor='white', alpha=0.8, edgecolor='gray'))

# Grid mejorado
ax.grid(True, alpha=0.2, linestyle='--', axis='y')
ax.set_axisbelow(True)

# Añadir línea de referencia para el promedio global
global_avg = mensaje_duracion_filtrado['save_rate'].mean()
ax.axhline(y=global_avg, color='gray', linestyle=':', alpha=0.7, linewidth=2)
ax.text(len(pivot_data)-0.3, global_avg * 1.01, 
        f' Promedio global: {global_avg:.4f}', 
        va='bottom', ha='right', 
        fontsize=10, fontweight='bold',
        color='gray',
        bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

# Añadir estadísticas en una esquina (pero no en la izquierda abajo)
if len(pivot_data) > 0:
    best_combo_idx = (pivot_data['Con mensaje'] - pivot_data['Sin mensaje']).idxmax()
    best_combo_value = (pivot_data['Con mensaje'] - pivot_data['Sin mensaje']).max()
    
    stats_text = f"""📊 Estadísticas:
• Categorías: {len(pivot_data)}
• Mejor impacto: {best_combo_idx} (+{best_combo_value:.4f})
• Prom. con mensaje: {pivot_data['Con mensaje'].mean():.4f}
• Prom. sin mensaje: {pivot_data['Sin mensaje'].mean():.4f}"""
    
    # Mover a la esquina derecha superior
    plt.figtext(0.78, 0.98, stats_text,
                fontsize=9,
                verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8, pad=0.5))

# Ajustar límites del eje Y para mejor visualización
ymin, ymax = ax.get_ylim()
ax.set_ylim([ymin * 0.95, ymax * 1.15])

plt.tight_layout()
plt.show()

# Mostrar tabla de datos para referencia
print("📋 Tabla de datos:")
print(pivot_data.round(4))

#%%


# Preparar datos
heatmap_data = (
    df
    .groupby(["categoria_contenido", "duracion_bin"])
    .agg(save_rate=("save_rate", "mean"))
    .reset_index()
    .pivot(
        index="categoria_contenido",
        columns="duracion_bin",
        values="save_rate"
    )
)
# Versión más minimalista pero profesional
plt.figure(figsize=(11, 7))

# Crear heatmap con estilo más limpio
ax = sns.heatmap(
    heatmap_data,
    annot=True,
    fmt=".3f",
    cmap="YlOrRd",  # Amarillo-naranja-rojo
    linewidths=0.5,
    linecolor='white',
    cbar_kws={
        'label': 'Save Rate',
        'shrink': 0.75,
        'extend': 'both'  # Para mostrar que hay valores fuera del rango
    },
    annot_kws={
        'fontsize': 9,
        'fontweight': 'normal'
    }
)

# Configuración de estilo
plt.title("Save Rate: Categoría × Duración", 
          fontsize=15, fontweight='bold', pad=20, color='#34495E')
plt.xlabel("Duración (bin)", fontsize=12, fontweight='medium')
plt.ylabel("Categoría", fontsize=12, fontweight='medium')

# Ajustar ticks
plt.xticks(rotation=0, fontsize=10)
plt.yticks(fontsize=10)

# Agregar grid sutil
ax.set_xticks(np.arange(len(heatmap_data.columns)) + 0.5, minor=True)
ax.set_yticks(np.arange(len(heatmap_data.index)) + 0.5, minor=True)
ax.grid(which="minor", color="white", linestyle='-', linewidth=2)

# Resaltar valores por encima del percentil 75
p75 = np.nanpercentile(heatmap_data.values, 75)
for i in range(len(heatmap_data)):
    for j in range(len(heatmap_data.columns)):
        val = heatmap_data.iloc[i, j]
        if not np.isnan(val) and val > p75:
            # Añadir estrella para valores altos
            ax.text(j + 0.5, i + 0.5, "★", 
                   ha='center', va='center', 
                   fontsize=12, color='gold', fontweight='bold',
                   transform=ax.transData)

plt.tight_layout()
plt.show()

#%%


def detectar_outliers_iqr(df, col):
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)
    IQR = Q3 - Q1

    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR

    return df[(df[col] < lower) | (df[col] > upper)]

outliers_save = detectar_outliers_iqr(df, "save_rate")

outliers_save.sort_values("save_rate", ascending=False)[[
    "categoria_contenido",
    "duracion_bin",
    "save_rate",
    "comment_rate",
    "play_rate",
    "mensaje_claro_3s",
    "tiene_cta"
]]
outliers_comment = detectar_outliers_iqr(df, "comment_rate")

outliers_comment.sort_values("comment_rate", ascending=False)[[
    "categoria_contenido",
    "duracion_bin",
    "save_rate",
    "comment_rate",
    "play_rate",
    "mensaje_claro_3s",
    "tiene_cta"
]]

plt.scatter(
    df["save_rate"],
    df["comment_rate"],
    alpha=0.3,
    label="Reels normales"
)

plt.scatter(
    outliers_save["save_rate"],
    outliers_save["comment_rate"],
    color="red",
    label="Outliers save rate"
)

plt.scatter(
    outliers_comment["save_rate"],
    outliers_comment["comment_rate"],
    color="green",
    label="Outliers comment rate"
)

plt.xlabel("Save rate")
plt.ylabel("Comment rate")
plt.title("Outliers de valor: guardar vs comentar")
plt.legend()
plt.tight_layout()
plt.show()

#%%
# BLOQUE C — CTA y CONVERSIÓN

# copiamos para no rompar nada
df = df_final.copy()

# ---------------------------------
# EXCLUSIÓN: comentar venta
# ---------------------------------
df = df[df["tipo_cta"] != "comentar venta"]

# -----------------------------
# 1) SANITY: valores válidos
# -----------------------------
metricas = [
    "follow_rate",
    "comment_rate",
    "save_rate",
    "engagement_rate_reach"
]

df = df.dropna(subset=metricas)
#%%
# -----------------------------
# C.1 — CTA vs NO CTA (MEJORADO - SOLO GRÁFICO 2)
# -----------------------------
cta_vs_no = (
    df.groupby("tiene_cta")
      .agg(
          count=("follow_rate", "count"),
          follow_mean=("follow_rate", "mean"),
          follow_median=("follow_rate", "median"),
          comment_mean=("comment_rate", "mean"),
          engagement_mean=("engagement_rate_reach", "mean")
      )
)

print("\nC.1 — CTA vs NO CTA")
print(cta_vs_no)

# SOLO GRÁFICO 2: Múltiples métricas
plt.figure(figsize=(10, 7))

x = range(len(cta_vs_no.index))
width = 0.25  # Barras un poco más anchas

# Colores BIEN DISTINTOS - especialmente comment vs engagement
metrics_to_plot = ['follow_mean', 'comment_mean', 'engagement_mean']
colors = ['#2E86AB',  # Azul para Follow Rate
          '#FF6B35',  # Naranja fuerte para Comment Rate (BIEN DISTINTO)
          '#A23B72']  # Púrpura para Engagement Rate (BIEN DISTINTO)
labels = ['Follow Rate', 'Comment Rate', 'Engagement Rate']

# Crear las barras
all_bars = []
for i, (metric, color, label) in enumerate(zip(metrics_to_plot, colors, labels)):
    offset = (i - 1) * width
    bars = plt.bar([pos + offset for pos in x], cta_vs_no[metric], 
                   width=width, color=color, label=label, alpha=0.85, 
                   edgecolor='black', linewidth=1)
    all_bars.append(bars)
    
    # Añadir valores encima de las barras
    for bar_idx, bar in enumerate(bars):
        height = bar.get_height()
        value_text = f'{height:.4f}' if metric != 'engagement_mean' else f'{height:.3f}'
        
        # Colocar etiqueta dependiendo de la altura
        va_position = 'bottom' if height >= 0 else 'top'
        y_offset = 3 if height >= 0 else -3
        
        plt.annotate(value_text,
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, y_offset), textcoords='offset points',
                    ha='center', va=va_position, fontsize=10, fontweight='bold',
                    color='black')

# Configurar ejes y títulos
plt.xticks(x, ['Sin CTA', 'Con CTA'], fontsize=12, fontweight='bold')
plt.ylabel('Tasa Promedio', fontsize=12, fontweight='bold')
plt.title('Comparativa CTA vs NO CTA: Follow, Comment y Engagement Rate', 
          fontsize=14, fontweight='bold', pad=20)

# Añadir leyenda
plt.legend(title='Métricas', title_fontsize=11, fontsize=10, 
           loc='upper left', framealpha=0.9)

# Añadir grid para mejor lectura
plt.grid(True, alpha=0.3, axis='y', linestyle='--')

# Añadir línea en y=0
plt.axhline(y=0, color='black', linewidth=0.8, alpha=0.5)


# Calcular y mostrar mejoras porcentuales
if 0 in cta_vs_no.index and 1 in cta_vs_no.index:
    improvements = {}
    for metric in ['follow_mean', 'comment_mean', 'engagement_mean']:
        without_cta = cta_vs_no.loc[0, metric]
        with_cta = cta_vs_no.loc[1, metric]
        if without_cta != 0:
            improvement_pct = ((with_cta - without_cta) / without_cta) * 100
            improvements[metric] = improvement_pct
    
    # Crear cuadro de mejoras
    improvement_text = "Mejora con CTA vs sin CTA:\n"
    improvement_text += f"• Follow Rate: {improvements.get('follow_mean', 0):+.1f}%\n"
    improvement_text += f"• Comment Rate: {improvements.get('comment_mean', 0):+.1f}%\n"
    improvement_text += f"• Engagement Rate: {improvements.get('engagement_mean', 0):+.1f}%"
    
    plt.figtext(0.98, 0.98, improvement_text, fontsize=8, fontweight='bold',
                ha='left', va='top',
                bbox=dict(boxstyle="round,pad=0.5", facecolor="white", alpha=0.8))

plt.tight_layout()
plt.show()
#%%
# -----------------------------
# C.2 — Follow rate por tipo de CTA (MEJORADO)
# -----------------------------
cta_tipo = (
    df[df["tiene_cta"] == 1]
    .groupby("tipo_cta")
    .agg(
        count=("follow_rate", "count"),
        follow_mean=("follow_rate", "mean"),
        follow_median=("follow_rate", "median"),
        comment_mean=("comment_rate", "mean"),
        save_mean=("save_rate", "mean")
    )
    .sort_values("follow_mean", ascending=False)
)

print("\nC.2 — Follow rate por tipo de CTA")
print(cta_tipo)

# Visualización mejorada
fig, axes = plt.subplots(1, 3, figsize=(18, 6))

# Gráfico 1: Follow rate por tipo de CTA (barras horizontales)
cta_tipo_sorted = cta_tipo.sort_values('follow_mean', ascending=True)
bars = axes[0].barh(range(len(cta_tipo_sorted)), cta_tipo_sorted['follow_mean'], 
                   color=plt.cm.viridis(np.linspace(0.3, 0.9, len(cta_tipo_sorted))))
axes[0].set_yticks(range(len(cta_tipo_sorted)))
axes[0].set_yticklabels(cta_tipo_sorted.index)
axes[0].set_xlabel('Follow Rate Promedio', fontsize=12)
axes[0].set_title('Follow Rate por Tipo de CTA', fontsize=14, fontweight='bold')
axes[0].grid(True, alpha=0.3, axis='x')

# Añadir valores
for i, bar in enumerate(bars):
    width = bar.get_width()
    axes[0].annotate(f'{width:.4f}',
                    xy=(width, bar.get_y() + bar.get_height()/2),
                    xytext=(5, 0), textcoords='offset points',
                    va='center', fontsize=10)

# Gráfico 2: Comparación de métricas (radar/spider no, mejor barras agrupadas)
x = np.arange(len(cta_tipo))
width = 0.25

metrics_comparison = ['follow_mean', 'comment_mean', 'save_mean']
colors_comparison = ['#4ECDC4', '#FFD166', '#EF476F']
labels_comparison = ['Follow', 'Comment', 'Save']

for i, (metric, color, label) in enumerate(zip(metrics_comparison, colors_comparison, labels_comparison)):
    offset = (i - 1) * width
    axes[1].bar(x + offset, cta_tipo[metric], width=width, 
               color=color, label=label, alpha=0.8)

axes[1].set_xticks(x)
axes[1].set_xticklabels(cta_tipo.index, rotation=45, ha='right')
axes[1].set_ylabel('Tasa Promedio', fontsize=12)
axes[1].set_title('Comparación de Métricas por Tipo de CTA', fontsize=14, fontweight='bold')
axes[1].legend()
axes[1].grid(True, alpha=0.3, axis='y')

# Gráfico 3: Distribución con puntos y barras de error
cta_tipo['follow_std'] = df[df["tiene_cta"] == 1].groupby("tipo_cta")["follow_rate"].std()
cta_tipo_sorted_err = cta_tipo.sort_values('follow_mean', ascending=True)

axes[2].errorbar(cta_tipo_sorted_err['follow_mean'], range(len(cta_tipo_sorted_err)),
                xerr=cta_tipo_sorted_err['follow_std']/2, fmt='o', 
                color='#118AB2', ecolor='#073B4C', alpha=0.7, capsize=5)
axes[2].set_yticks(range(len(cta_tipo_sorted_err)))
axes[2].set_yticklabels(cta_tipo_sorted_err.index)
axes[2].set_xlabel('Follow Rate Promedio (± SEM)', fontsize=12)
axes[2].set_title('Distribución Follow Rate por CTA', fontsize=14, fontweight='bold')
axes[2].grid(True, alpha=0.3, axis='x')

plt.tight_layout()
plt.show()

# -----------------------------
# C.3 — Trade-off interacción vs conversión (MEJORADO y CORREGIDO)
# -----------------------------
tradeoff = (
    df[df["tiene_cta"] == 1]
    .groupby("tipo_cta")
    .agg(
        follow_rate=("follow_rate", "mean"),
        comment_rate=("comment_rate", "mean"),
        save_rate=("save_rate", "mean")
    )
)

print("\nC.3 — Trade-off interacción vs conversión")
print(tradeoff)

# Visualización mejorada - VERSIÓN CORREGIDA
fig, axes = plt.subplots(1, 2, figsize=(16, 7))

# Gráfico 1: Scatter plot mejorado (MANTENIDO)
scatter = axes[0].scatter(tradeoff["comment_rate"], tradeoff["follow_rate"],
                         c=tradeoff["save_rate"], s=200, alpha=0.7,
                         cmap='viridis', edgecolors='black', linewidth=1)

# Añadir etiquetas mejoradas
for cta in tradeoff.index:
    offset_x = 0.0002  # Ajuste para evitar superposición
    offset_y = 0.0002
    axes[0].annotate(
        cta,
        (tradeoff.loc[cta, "comment_rate"] + offset_x, 
         tradeoff.loc[cta, "follow_rate"] + offset_y),
        fontsize=10,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.7, edgecolor='gray')
    )

axes[0].set_xlabel("Comment Rate Promedio", fontsize=12)
axes[0].set_ylabel("Follow Rate Promedio", fontsize=12)
axes[0].set_title("Trade-off: Comment Rate vs Follow Rate\n(Tamaño y color = Save Rate)", 
                 fontsize=14, fontweight='bold')
axes[0].grid(True, alpha=0.3)

# Añadir línea de tendencia
z = np.polyfit(tradeoff["comment_rate"], tradeoff["follow_rate"], 1)
p = np.poly1d(z)
axes[0].plot(tradeoff["comment_rate"], p(tradeoff["comment_rate"]), 
            "r--", alpha=0.5, linewidth=2, label=f'Tendencia: y={z[0]:.3f}x+{z[1]:.3f}')
axes[0].legend()

# Barra de color para save_rate
cbar = plt.colorbar(scatter, ax=axes[0])
cbar.set_label('Save Rate Promedio', fontsize=11)

# Gráfico 2: Gráfico de barras tridimensional (REEMPLAZA EL RADAR CHART CON ERROR)
# En lugar de radar chart, usemos un gráfico de barras apiladas o agrupadas

# Seleccionar los 5 CTAs principales para claridad
top_ctas = tradeoff['follow_rate'].nlargest(5).index
tradeoff_top = tradeoff.loc[top_ctas]

# Normalizar los valores para comparación justa
tradeoff_normalized = tradeoff_top.copy()
for col in ['follow_rate', 'comment_rate', 'save_rate']:
    tradeoff_normalized[f'{col}_norm'] = tradeoff_top[col] / tradeoff_top[col].max()

# Gráfico de barras agrupadas
x = np.arange(len(tradeoff_top))
width = 0.25

metrics_to_plot = ['follow_rate', 'comment_rate', 'save_rate']
colors_metrics = ['#4ECDC4', '#FFD166', '#EF476F']
labels_metrics = ['Follow Rate', 'Comment Rate', 'Save Rate']

for i, (metric, color, label) in enumerate(zip(metrics_to_plot, colors_metrics, labels_metrics)):
    offset = (i - 1) * width
    bars = axes[1].bar(x + offset, tradeoff_top[metric], width=width, 
                      color=color, label=label, alpha=0.8)
    
    # Añadir valores
    for bar in bars:
        height = bar.get_height()
        axes[1].annotate(f'{height:.4f}',
                        xy=(bar.get_x() + bar.get_width()/2, height),
                        xytext=(0, 3), textcoords='offset points',
                        ha='center', va='bottom', fontsize=8)

axes[1].set_xticks(x)
axes[1].set_xticklabels(tradeoff_top.index, rotation=30, ha='right')
axes[1].set_ylabel('Tasa Promedio', fontsize=12)
axes[1].set_title('Top 5 CTAs: Comparación de Métricas', fontsize=14, fontweight='bold')
axes[1].legend()
axes[1].grid(True, alpha=0.3, axis='y')

plt.tight_layout()
plt.show()

# OPCIÓN ALTERNATIVA: Si realmente quieres un radar chart, aquí está la versión corregida
# Descomenta esto si prefieres el radar chart
"""
# Gráfico 2: Gráfico de radar CORREGIDO
fig_radar, ax_radar = plt.subplots(figsize=(10, 8), subplot_kw=dict(projection='polar'))

# Configurar ángulos
categories = ['Follow Rate', 'Comment Rate', 'Save Rate']
N = len(categories)
angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
angles += angles[:1]  # Cerrar el círculo

# Seleccionar los 3 CTAs principales
top_ctas_radar = tradeoff['follow_rate'].nlargest(3).index

for cta in top_ctas_radar:
    values = [
        tradeoff.loc[cta, 'follow_rate'] / tradeoff['follow_rate'].max(),
        tradeoff.loc[cta, 'comment_rate'] / tradeoff['comment_rate'].max(),
        tradeoff.loc[cta, 'save_rate'] / tradeoff['save_rate'].max()
    ]
    values += values[:1]  # Repetir el primer valor para cerrar el polígono
    
    ax_radar.plot(angles, values, 'o-', linewidth=2, label=cta, markersize=8)
    ax_radar.fill(angles, values, alpha=0.1)

# Configurar el gráfico
ax_radar.set_xticks(angles[:-1])
ax_radar.set_xticklabels(categories, fontsize=11)
ax_radar.set_ylim(0, 1)
ax_radar.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
ax_radar.set_yticklabels(['20%', '40%', '60%', '80%', '100%'], fontsize=9)
ax_radar.set_title('Comparación Normalizada de Top 3 CTAs', fontsize=14, fontweight='bold', pad=20)
ax_radar.legend(loc='upper right', bbox_to_anchor=(1.3, 1.0))
ax_radar.grid(True)

plt.tight_layout()
plt.show()
"""
# -----------------------------
# C.4 — CTA por categoría de contenido (MEJORADO)
# -----------------------------
cta_categoria = (
    df[df["tiene_cta"] == 1]
    .groupby(["categoria_contenido", "tipo_cta"])
    .agg(
        count=("follow_rate", "count"),
        follow_mean=("follow_rate", "mean"),
        comment_mean=("comment_rate", "mean")
    )
    .reset_index()
)

print("\nC.4 — CTA × Categoría")
print(cta_categoria.sort_values("follow_mean", ascending=False))

# Crear pivot table
pivot = cta_categoria.pivot(
    index="categoria_contenido",
    columns="tipo_cta",
    values="follow_mean"
)

# Visualización mejorada
fig, axes = plt.subplots(1, 2, figsize=(18, 8))

# Gráfico 1: Heatmap mejorado con anotaciones
im = axes[0].imshow(pivot, aspect='auto', cmap='YlOrRd')

# Añadir anotaciones
for i in range(len(pivot.index)):
    for j in range(len(pivot.columns)):
        if not pd.isna(pivot.iloc[i, j]):
            text_color = 'black' if pivot.iloc[i, j] < pivot.values.mean() else 'white'
            axes[0].text(j, i, f'{pivot.iloc[i, j]:.4f}',
                        ha='center', va='center',
                        color=text_color, fontsize=9, fontweight='bold')

# Configurar ejes
axes[0].set_xticks(range(len(pivot.columns)))
axes[0].set_xticklabels(pivot.columns, rotation=45, ha='right')
axes[0].set_yticks(range(len(pivot.index)))
axes[0].set_yticklabels(pivot.index)
axes[0].set_xlabel('Tipo de CTA', fontsize=12)
axes[0].set_ylabel('Categoría de Contenido', fontsize=12)
axes[0].set_title('Follow Rate por Categoría y CTA\n(Heatmap)', 
                 fontsize=14, fontweight='bold')

# Añadir líneas de grid
for i in range(len(pivot.index)+1):
    axes[0].axhline(i-0.5, color='gray', linewidth=0.5, alpha=0.5)
for j in range(len(pivot.columns)+1):
    axes[0].axvline(j-0.5, color='gray', linewidth=0.5, alpha=0.5)

cbar = plt.colorbar(im, ax=axes[0])
cbar.set_label('Follow Rate Promedio', fontsize=11)

# Gráfico 2: Gráfico de líneas agrupadas por categoría
categories = pivot.index.unique()
cta_types = pivot.columns.unique()

# Para cada tipo de CTA, trazar línea por categoría
for cta_type in cta_types:
    if cta_type in pivot.columns:
        axes[1].plot(range(len(categories)), pivot[cta_type], 
                    marker='o', linewidth=2, markersize=8, label=cta_type)

axes[1].set_xticks(range(len(categories)))
axes[1].set_xticklabels(categories, rotation=45, ha='right')
axes[1].set_xlabel('Categoría de Contenido', fontsize=12)
axes[1].set_ylabel('Follow Rate Promedio', fontsize=12)
axes[1].set_title('Evolución del Follow Rate por Categoría\n(Comparación entre CTAs)', 
                 fontsize=14, fontweight='bold')
axes[1].legend(title='Tipo de CTA', bbox_to_anchor=(1.05, 1), loc='upper left')
axes[1].grid(True, alpha=0.3)

# Añadir gráfico adicional: Mejor CTA por categoría
fig2, ax2 = plt.subplots(figsize=(12, 6))

# Encontrar mejor CTA para cada categoría
best_cta_per_category = pivot.idxmax(axis=1)
best_value_per_category = pivot.max(axis=1)

colors_best = plt.cm.Set3(np.linspace(0, 1, len(best_cta_per_category.unique())))
color_map = {cta: colors_best[i] for i, cta in enumerate(best_cta_per_category.unique())}

bars = ax2.bar(range(len(best_cta_per_category)), best_value_per_category,
              color=[color_map[cta] for cta in best_cta_per_category])

ax2.set_xticks(range(len(best_cta_per_category)))
ax2.set_xticklabels(best_cta_per_category.index, rotation=45, ha='right')
ax2.set_ylabel('Mejor Follow Rate', fontsize=12)
ax2.set_title('Mejor CTA por Categoría de Contenido', fontsize=14, fontweight='bold')
ax2.grid(True, alpha=0.3, axis='y')

# Añadir etiquetas con el tipo de CTA
for i, (bar, cta) in enumerate(zip(bars, best_cta_per_category)):
    height = bar.get_height()
    ax2.annotate(cta,
                xy=(bar.get_x() + bar.get_width()/2, height),
                xytext=(0, 3), textcoords='offset points',
                ha='center', va='bottom', fontsize=9, fontweight='bold')

# Crear leyenda personalizada
from matplotlib.patches import Patch
legend_elements = [Patch(facecolor=color_map[cta], label=cta) 
                  for cta in best_cta_per_category.unique()]
ax2.legend(handles=legend_elements, title='CTA Óptimo', 
          bbox_to_anchor=(1.05, 1), loc='upper left')

plt.tight_layout()
plt.show()

# -----------------------------
# RESUMEN EJECUTIVO VISUAL
# -----------------------------
print("\n" + "="*60)
print("CONCLUSIONES CLAVE VISUALES")
print("="*60)

# Resumen estadístico rápido
print("\n1. IMPACTO GENERAL DEL CTA:")
print(f"   • Follow Rate con CTA: {cta_vs_no.loc[1, 'follow_mean']:.4f}")
print(f"   • Follow Rate sin CTA: {cta_vs_no.loc[0, 'follow_mean']:.4f}")
print(f"   • Mejora relativa: {(cta_vs_no.loc[1, 'follow_mean']/cta_vs_no.loc[0, 'follow_mean'] - 1)*100:.1f}%")

print("\n2. TOP 3 CTAS POR FOLLOW RATE:")
top_3_ctas = cta_tipo.nlargest(3, 'follow_mean')
for i, (cta, row) in enumerate(top_3_ctas.iterrows(), 1):
    print(f"   {i}. {cta}: {row['follow_mean']:.4f} (n={row['count']})")

print("\n3. CATEGORÍAS CON MAYOR POTENCIAL:")
if 'best_value_per_category' in locals():
    top_3_cats = best_value_per_category.nlargest(3)
    for i, (cat, val) in enumerate(top_3_cats.items(), 1):
        best_cta = best_cta_per_category[cat]
        print(f"   {i}. {cat}: {val:.4f} (CTA óptimo: {best_cta})")
#%%
# Preparar datos
cta_categoria['tipo_categoria'] = cta_categoria['categoria_contenido'] + " - " + cta_categoria['tipo_cta']

# Crear figura
fig, ax = plt.subplots(figsize=(12, 7))

# Configurar posiciones
categorias = cta_categoria['categoria_contenido'].unique()
tipos_cta = cta_categoria['tipo_cta'].unique()
x = np.arange(len(categorias))
ancho = 0.8 / len(tipos_cta)

# Crear barras para cada tipo de CTA
for i, tipo in enumerate(tipos_cta):
    valores = []
    for categoria in categorias:
        valor = cta_categoria[(cta_categoria['categoria_contenido'] == categoria) & 
                             (cta_categoria['tipo_cta'] == tipo)]['follow_mean']
        valores.append(valor.values[0] if not valor.empty else 0)
    
    ax.bar(x + i*ancho - (len(tipos_cta)-1)*ancho/2, 
           valores, 
           width=ancho, 
           label=tipo)

# Personalizar
ax.set_xlabel('Categoría de Contenido', fontsize=12)
ax.set_ylabel('Follow Rate Promedio', fontsize=12)
ax.set_title('Follow Rate por Categoría y Tipo de CTA', fontsize=14, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(categorias, rotation=30, ha='right')
ax.legend(title='Tipo de CTA')
ax.grid(True, alpha=0.3, axis='y')

# Añadir valores en las barras
for bars in ax.containers:
    ax.bar_label(bars, fmt='%.3f', padding=3, fontsize=8)

plt.tight_layout()
plt.show()
#%%

#outliers





def detectar_outliers_por_categoria(
    df,
    categoria_col,
    valor_col,
    k=1.5
):
    df_out = df.copy()
    df_out['outlier'] = False
    df_out['umbral_outlier'] = np.nan

    for cat, grupo in df.groupby(categoria_col):
        q1 = grupo[valor_col].quantile(0.25)
        q3 = grupo[valor_col].quantile(0.75)
        iqr = q3 - q1
        umbral = q3 + k * iqr

        idx_outliers = grupo[grupo[valor_col] > umbral].index
        df_out.loc[idx_outliers, 'outlier'] = True
        df_out.loc[idx_outliers, 'umbral_outlier'] = umbral

    return df_out

#%% 
#comment rate
out_comment = detectar_outliers_por_categoria(
    df_final,
    categoria_col='categoria_contenido',
    valor_col='comment_rate'
)

top_comment = out_comment[out_comment['outlier']].sort_values(
    'comment_rate',
    ascending=False
)

#%% 
#save rate
out_save = detectar_outliers_por_categoria(
    df_final,
    categoria_col='categoria_contenido',
    valor_col='save_rate'
)

top_save = out_save[out_save['outlier']].sort_values(
    'save_rate',
    ascending=False
)




#%%
#tabla resumen
def mejor_por_categoria(df, categoria_col, valor_col):
    return (
        df
        .sort_values(valor_col, ascending=False)
        .groupby(categoria_col)
        .head(1)
        [[categoria_col, valor_col, 'Descripción']]
        .reset_index(drop=True)
    )




mejor_vis = mejor_por_categoria(df_final, 'categoria_contenido', 'Visualizaciones')
mejor_comment = mejor_por_categoria(df_final, 'categoria_contenido', 'comment_rate')
mejor_save = mejor_por_categoria(df_final, 'categoria_contenido', 'save_rate')


#%%
# ============================================
# VISUALIZACIÓN 1: Visualizaciones vs Alcance
# ============================================

fig, axes = plt.subplots(1, 2, figsize=(16, 6))

# Gráfico 1: Scatter plot mejorado con regresión
scatter1 = axes[0].scatter(
    historias_limpias['Alcance'],
    historias_limpias['Visualizaciones'],
    c=historias_limpias['Visualizaciones']/historias_limpias['Alcance'],
    cmap='viridis',
    alpha=0.7,
    s=80,
    edgecolors='black',
    linewidth=0.5
)

# Añadir línea de regresión
if len(historias_limpias) > 1:
    x_reg = historias_limpias['Alcance'].dropna()
    y_reg = historias_limpias['Visualizaciones'].dropna()
    if len(x_reg) > 1 and len(y_reg) > 1:
        z = np.polyfit(x_reg, y_reg, 1)
        p = np.poly1d(z)
        x_line = np.linspace(x_reg.min(), x_reg.max(), 100)
        axes[0].plot(x_line, p(x_line), 'r--', linewidth=2, 
                    label=f'y = {z[0]:.3f}x + {z[1]:.1f}', alpha=0.8)

axes[0].set_xlabel('Alcance', fontsize=12, fontweight='bold')
axes[0].set_ylabel('Visualizaciones', fontsize=12, fontweight='bold')
axes[0].set_title('Historias: Relación entre Visualizaciones y Alcance\n(Tasa de Visualización)', 
                 fontsize=14, fontweight='bold')
axes[0].grid(True, alpha=0.3)

# Añadir barra de color para tasa de visualización
cbar1 = plt.colorbar(scatter1, ax=axes[0])
cbar1.set_label('Tasa Visualización/Alcance', fontsize=10)

# Gráfico 2: Distribución de tasa
bins = np.histogram_bin_edges(historias_limpias['Visualizaciones']/historias_limpias['Alcance'], bins=20)
hist, bin_edges = np.histogram(historias_limpias['Visualizaciones']/historias_limpias['Alcance'], bins=bins)

# Crear gráfico de barras para distribución de tasa
axes[1].bar(bin_edges[:-1], hist, width=np.diff(bin_edges), 
           align='edge', alpha=0.7, color='skyblue', edgecolor='navy')

# Añadir línea vertical en la mediana
median_rate = (historias_limpias['Visualizaciones']/historias_limpias['Alcance']).median()
axes[1].axvline(x=median_rate, color='red', linestyle='--', linewidth=2, 
               label=f'Mediana: {median_rate:.1%}')

# Añadir línea vertical en la media
mean_rate = (historias_limpias['Visualizaciones']/historias_limpias['Alcance']).mean()
axes[1].axvline(x=mean_rate, color='green', linestyle='--', linewidth=2,
               label=f'Media: {mean_rate:.1%}')

axes[1].set_xlabel('Tasa Visualización/Alcance', fontsize=12, fontweight='bold')
axes[1].set_ylabel('Frecuencia', fontsize=12, fontweight='bold')
axes[1].set_title('Distribución de la Tasa de Visualización', 
                 fontsize=14, fontweight='bold')
axes[1].legend(loc='upper right')
axes[1].grid(True, alpha=0.3)

# Añadir información estadística ACOTADA arriba a la izquierda en el primer gráfico
if len(historias_limpias) > 1:
    # Estadísticas clave más acotadas
    stats_text = f"Estadísticas Clave:\n"
    stats_text += f"• N° historias: {len(historias_limpias)}\n"
    stats_text += f"• Tasa media: {mean_rate:.1%}\n"
    stats_text += f"• Tasa mediana: {median_rate:.1%}\n"
    
    # Calcular correlación si hay suficientes datos
    if len(x_reg) > 1 and len(y_reg) > 1:
        correlation = np.corrcoef(x_reg, y_reg)[0, 1]
        stats_text += f"• Correlación: {correlation:.2f}"
    
    # Ubicar arriba a la izquierda en el primer gráfico
    axes[0].text(0.02, 0.98, stats_text, 
                transform=axes[0].transAxes,
                fontsize=10,
                fontweight='bold',
                verticalalignment='top',
                bbox=dict(boxstyle="round,pad=0.4", 
                         facecolor="white", 
                         alpha=0.9,
                         edgecolor='gray',
                         linewidth=1))

plt.tight_layout()
plt.show()

# Mostrar estadísticas adicionales en consola
print("\n" + "="*60)
print("ESTADÍSTICAS DETALLADAS - VISUALIZACIONES vs ALCANCE")
print("="*60)
print(f"Total historias analizadas: {len(historias_limpias)}")
print(f"Tasa de visualización promedio: {mean_rate:.2%}")
print(f"Tasa de visualización mediana: {median_rate:.2%}")
print(f"Desviación estándar: {(historias_limpias['Visualizaciones']/historias_limpias['Alcance']).std():.3f}")
print(f"Mínimo: {(historias_limpias['Visualizaciones']/historias_limpias['Alcance']).min():.2%}")
print(f"Máximo: {(historias_limpias['Visualizaciones']/historias_limpias['Alcance']).max():.2%}")

# Calcular percentiles
if len(historias_limpias) > 1:
    tasa = historias_limpias['Visualizaciones']/historias_limpias['Alcance']
    percentiles = [25, 50, 75, 90]
    print("\nPercentiles de tasa de visualización:")
    for p in percentiles:
        valor = np.percentile(tasa, p)
        print(f"  P{p}: {valor:.2%}")
#%%
# ============================================
# VISUALIZACIÓN 2: Distribución de Navegación
# ============================================

fig, axes = plt.subplots(1, 3, figsize=(18, 5))

# Gráfico 1: Histograma con KDE
hist_data = historias_limpias['Navegación'].dropna()
if len(hist_data) > 0:
    axes[0].hist(hist_data, bins=min(30, len(hist_data)//10), 
                alpha=0.7, color='lightcoral', edgecolor='darkred', 
                density=True, label='Distribución')
    
    # Añadir KDE
    from scipy import stats
    kde = stats.gaussian_kde(hist_data)
    x_kde = np.linspace(hist_data.min(), hist_data.max(), 1000)
    axes[0].plot(x_kde, kde(x_kde), 'b-', linewidth=2, label='KDE')
    
    axes[0].set_xlabel('Cantidad de Navegaciones', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Densidad', fontsize=12, fontweight='bold')
    axes[0].set_title('Distribución de Navegaciones en Historias\n(Con KDE)', 
                     fontsize=14, fontweight='bold')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

# Gráfico 2: Box plot
bp = axes[1].boxplot(hist_data, vert=True, patch_artist=True,
                     boxprops=dict(facecolor='lightblue', color='navy'),
                     medianprops=dict(color='red', linewidth=2),
                     whiskerprops=dict(color='navy'),
                     capprops=dict(color='navy'),
                     flierprops=dict(marker='o', color='red', alpha=0.5))
axes[1].set_ylabel('Navegaciones', fontsize=12, fontweight='bold')
axes[1].set_title('Box Plot: Distribución de Navegaciones', 
                 fontsize=14, fontweight='bold')
axes[1].grid(True, alpha=0.3, axis='y')
axes[1].set_xticklabels([''])

# Añadir estadísticas en el box plot
q1, q3 = np.percentile(hist_data, [25, 75])
iqr = q3 - q1
axes[1].text(1.1, np.median(hist_data), f'Mediana: {np.median(hist_data):.0f}',
            va='center', fontweight='bold', color='red')
axes[1].text(1.1, q1, f'Q1: {q1:.0f}', va='center', fontsize=9)
axes[1].text(1.1, q3, f'Q3: {q3:.0f}', va='center', fontsize=9)

# Gráfico 3: Gráfico de densidad acumulativa
sorted_data = np.sort(hist_data)
yvals = np.arange(len(sorted_data)) / float(len(sorted_data))
axes[2].plot(sorted_data, yvals, linewidth=3, color='darkgreen', alpha=0.8)
axes[2].fill_between(sorted_data, yvals, alpha=0.3, color='lightgreen')

# Añadir percentiles
for percentile in [25, 50, 75, 90]:
    value = np.percentile(hist_data, percentile)
    axes[2].axvline(x=value, color='red', linestyle='--', alpha=0.5)
    axes[2].text(value, 0.5, f'{percentile}% = {value:.0f}', 
                rotation=90, va='center', fontsize=8)

axes[2].set_xlabel('Navegaciones', fontsize=12, fontweight='bold')
axes[2].set_ylabel('Proporción Acumulada', fontsize=12, fontweight='bold')
axes[2].set_title('Función de Distribución Acumulativa (CDF)', 
                 fontsize=14, fontweight='bold')
axes[2].grid(True, alpha=0.3)

plt.tight_layout()


plt.show()
#%%
# ============================================
# VISUALIZACIÓN 3: Respuestas vs Visualizaciones
# ============================================

fig, axes = plt.subplots(1, 2, figsize=(16, 6))

# Gráfico 1: Scatter plot con tamaño proporcional
respuestas_no_zero = historias_limpias[historias_limpias['Respuestas'] > 0]

if len(respuestas_no_zero) > 0:
    sizes = 50 + (respuestas_no_zero['Respuestas'] / respuestas_no_zero['Respuestas'].max() * 200)
    
    scatter2 = axes[0].scatter(
        respuestas_no_zero['Visualizaciones'],
        respuestas_no_zero['Respuestas'],
        c=respuestas_no_zero['Respuestas']/respuestas_no_zero['Visualizaciones'],
        cmap='plasma',
        s=sizes,
        alpha=0.7,
        edgecolors='black',
        linewidth=0.5
    )
    
    # Línea de regresión para historias con respuestas
    x_resp = respuestas_no_zero['Visualizaciones']
    y_resp = respuestas_no_zero['Respuestas']
    if len(x_resp) > 1:
        z_resp = np.polyfit(x_resp, y_resp, 1)
        p_resp = np.poly1d(z_resp)
        x_line_resp = np.linspace(x_resp.min(), x_resp.max(), 100)
        axes[0].plot(x_line_resp, p_resp(x_line_resp), 'r--', linewidth=2,
                    label=f'y = {z_resp[0]:.5f}x + {z_resp[1]:.1f}')

else:
    axes[0].scatter([], [])  # Gráfico vacío si no hay datos

axes[0].set_xlabel('Visualizaciones', fontsize=12, fontweight='bold')
axes[0].set_ylabel('Respuestas', fontsize=12, fontweight='bold')
axes[0].set_title('Relación entre Respuestas y Visualizaciones\n(Tamaño proporcional a respuestas, color = tasa respuesta)', 
                 fontsize=14, fontweight='bold')
axes[0].grid(True, alpha=0.3)
axes[0].legend()

# Barra de color para tasa de respuesta
if len(respuestas_no_zero) > 0:
    cbar2 = plt.colorbar(scatter2, ax=axes[0])
    cbar2.set_label('Tasa Respuesta/Visualización', fontsize=10)

# Gráfico 2: Histograma de tasas de respuesta
if len(respuestas_no_zero) > 0:
    tasa_respuesta = respuestas_no_zero['Respuestas'] / respuestas_no_zero['Visualizaciones']
    
    axes[1].hist(tasa_respuesta, bins=20, alpha=0.7, color='orange', 
                edgecolor='darkorange', density=True)
    
    # KDE para tasa de respuesta
    kde_resp = stats.gaussian_kde(tasa_respuesta)
    x_resp_kde = np.linspace(tasa_respuesta.min(), tasa_respuesta.max(), 1000)
    axes[1].plot(x_resp_kde, kde_resp(x_resp_kde), 'b-', linewidth=2, label='KDE')
    
    # Líneas para percentiles
    for pct in [50, 75, 90]:
        value = np.percentile(tasa_respuesta, pct)
        axes[1].axvline(x=value, color='red', linestyle='--', alpha=0.6,
                       label=f'{pct}% = {value:.4f}')
    
    axes[1].set_xlabel('Tasa Respuesta/Visualización', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Densidad', fontsize=12, fontweight='bold')
    axes[1].set_title('Distribución de la Tasa de Respuesta', 
                     fontsize=14, fontweight='bold')
    axes[1].legend()
else:
    axes[1].text(0.5, 0.5, 'No hay datos de respuestas', 
                ha='center', va='center', fontsize=12, fontweight='bold')

axes[1].grid(True, alpha=0.3)

plt.tight_layout()
#%%

# ============================================
# VISUALIZACIÓN EXTRA: Matriz de correlación
# ============================================
if len(historias_limpias) > 1:
    numeric_cols = ['Alcance', 'Visualizaciones', 'Navegación', 'Respuestas']
    available_cols = [col for col in numeric_cols if col in historias_limpias.columns]
    
    if len(available_cols) >= 2:
        fig, ax = plt.subplots(figsize=(10, 8))
        
        # Calcular matriz de correlación
        corr_matrix = historias_limpias[available_cols].corr()
        
        # Crear heatmap
        im = ax.imshow(corr_matrix, cmap='coolwarm', vmin=-1, vmax=1)
        
        # Añadir anotaciones
        for i in range(len(available_cols)):
            for j in range(len(available_cols)):
                text = ax.text(j, i, f'{corr_matrix.iloc[i, j]:.2f}',
                             ha="center", va="center",
                             color="white" if abs(corr_matrix.iloc[i, j]) > 0.5 else "black",
                             fontweight='bold')
        
        # Configurar ejes
        ax.set_xticks(range(len(available_cols)))
        ax.set_yticks(range(len(available_cols)))
        ax.set_xticklabels(available_cols, rotation=45, ha='right')
        ax.set_yticklabels(available_cols)
        ax.set_title('Matriz de Correlación entre Métricas de Historias', 
                    fontsize=14, fontweight='bold', pad=20)
        
        # Barra de color
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Coeficiente de Correlación', fontsize=11)
        
        plt.tight_layout()
        plt.show()


