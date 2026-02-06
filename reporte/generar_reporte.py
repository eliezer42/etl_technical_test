import pandas as pd
import matplotlib.pyplot as plt
import argparse
import logging
from pathlib import Path
import base64
from io import BytesIO

# Configuración de logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def fig_to_base64(fig):
    """Convierte una figura de matplotlib a una cadena base64 para incrustarla en el HTML."""
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    return base64.b64encode(buf.getvalue()).decode('utf-8')

def generar_reporte():
    parser = argparse.ArgumentParser(description="Generador de reportes visuales de KPIs.")
    parser.add_argument("--input", type=str, default="out/kpi_por_endpoint_dia.csv", help="CSV de KPIs.")
    parser.add_argument("--output", type=str, default="out/report/kpi_diario.html", help="Ruta de salida HTML.")
    parser.add_argument("--umbral_p90", type=float, default=300.0, help="Umbral de latencia para alertas.")
    args = parser.parse_args()

    try:
        # Carga y preparacion de datos
        df = pd.read_csv(args.input)
        
        # Métricas Globales
        total_requests = df['requests_total'].sum()
        total_success = df['success_2xx'].sum()
        total_errors = df['client_4xx'].sum() + df['server_5xx'].sum()
        global_p90 = df['p90_elapsed_ms'].quantile(0.9) # Interpretación del P90 global

        # Generacion de Gráficos
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        # Barra horizontal: Solicitudes por endpoint
        df_grouped = df.groupby('endpoint_base')['requests_total'].sum().sort_values()
        df_grouped.plot(kind='barh', ax=ax1, color='skyblue', title='Volumen Total por Endpoint')
        ax1.set_xlabel('Cantidad de Requests')

        # Línea: P90 por endpoint
        # Agrupamos por endpoint y calculamos el promedio del P90 registrado por día
        df_p90 = df.groupby('endpoint_base')['p90_elapsed_ms'].mean().sort_values()
        df_p90.plot(kind='line', ax=ax2, marker='o', color='coral', title='Latencia Promedio P90 (ms)')
        
        # Dibujamos la línea de umbral configurada
        ax2.axhline(y=args.umbral_p90, color='r', linestyle='--', label=f'Umbral Alerta ({args.umbral_p90}ms)')
        
        # Forzamos que el eje Y (latencia) empiece estrictamente en 0
        ax2.set_ylim(bottom=0)
        
        # Añadimos un margen superior del 10% sobre el valor máximo para que el gráfico no "choque" con el techo
        max_val = max(df_p90.max(), args.umbral_p90)
        ax2.set_ylim(top=max_val * 1.1)
        
        ax2.set_ylabel('Milisegundos (ms)')
        ax2.legend()
        ax2.grid(axis='y', linestyle='--', alpha=0.7) # Grid para facilitar la lectura

        graph_base64 = fig_to_base64(fig)
        plt.close(fig)

        # Construccion del HTML 
        # Usamos f-strings para una construccion de HTML limpia sin dependencias pesadas
        html_content = f"""
        <html>
        <head>
            <title>Reporte Diario de KPIs</title>
            <style>
                body {{ font-family: sans-serif; margin: 40px; background-color: #f4f4f9; }}
                .metric-card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); display: inline-block; margin-right: 20px; }}
                table {{ border-collapse: collapse; width: 100%; margin-top: 30px; background: white; }}
                th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                th {{ background-color: #2c3e50; color: white; }}
                .alerta {{ color: white; background-color: #e74c3c; font-weight: bold; padding: 4px; border-radius: 4px; }}
                .graficos {{ margin-top: 40px; text-align: center; }}
            </style>
        </head>
        <body>
            <h1>Resumen Ejecutivo de Operaciones</h1>
            <div>
                <div class="metric-card"><h3>Total Requests</h3><p>{total_requests}</p></div>
                <div class="metric-card"><h3>Exito (2xx)</h3><p>{(total_success/total_requests*100):.1f}%</p></div>
                <div class="metric-card"><h3>P90 Global</h3><p>{global_p90:.2f} ms</p></div>
            </div>

            <div class="graficos">
                <img src="data:image/png;base64,{graph_base64}" />
            </div>

            <h2>Desglose por Endpoint</h2>
            <table>
                <tr>
                    <th>Endpoint</th><th>Total</th><th>% Success</th><th>Avg Latency</th><th>P90 Latency</th>
                </tr>
        """

        for _, row in df.iterrows():
            # Lógica de alerta para el umbral P90 
            p90_display = f'<span class="alerta">{row["p90_elapsed_ms"]}</span>' if row['p90_elapsed_ms'] > args.umbral_p90 else row['p90_elapsed_ms']
            
            success_pct = (row['success_2xx'] / row['requests_total'] * 100)
            
            html_content += f"""
                <tr>
                    <td>{row['endpoint_base']}</td>
                    <td>{row['requests_total']}</td>
                    <td>{success_pct:.1f}%</td>
                    <td>{row['avg_elapsed_ms']} ms</td>
                    <td>{p90_display} ms</td>
                </tr>
            """

        html_content += "</table></body></html>"

        # Guardado final
        output_file = Path(args.output)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(html_content)

        logger.info(f"Reporte HTML generado exitosamente en: {args.output}")

    except Exception as e:
        logger.error(f"Error generando el reporte: {e}")

if __name__ == "__main__":
    generar_reporte()