"""
Módulo de exportación de datos
Responsabilidad: Guardar datos filtrados en archivos CSV
"""

import time
from pathlib import Path


def guardar_csv(df_filtrado, nombre_archivo_original, sufijo, ruta_salida, inicio_proceso, limite_excel=1_048_575):
    """
    Guarda un DataFrame filtrado en formato CSV.
    Si supera el límite de Excel (1,048,575 filas), divide automáticamente en múltiples archivos.
    
    Args:
        df_filtrado: DataFrame a guardar
        nombre_archivo_original: Nombre del archivo original
        sufijo: Sufijo para el nombre del archivo (ej: "VIGENTE")
        ruta_salida: Ruta donde guardar el archivo
        inicio_proceso: Tiempo de inicio del proceso para cálculo de duración
        limite_excel: Límite de registros por archivo (default: 1,048,575)
    """
    nombre_base = Path(nombre_archivo_original).stem
    total_registros = len(df_filtrado)
    
    # Crear directorio si no existe
    Path(ruta_salida).mkdir(parents=True, exist_ok=True)
    
    # Verificar si necesita dividirse
    if total_registros > limite_excel:
        print(f"\n ATENCIÓN: La cantidad de registros ({total_registros:,}) supera el límite de Excel ({limite_excel:,})")
        print(f"  Dividiendo en múltiples archivos...")
        _guardar_csv_dividido(df_filtrado, nombre_base, sufijo, ruta_salida, total_registros, limite_excel)
    else:
        _guardar_csv_simple(df_filtrado, nombre_base, sufijo, ruta_salida, total_registros)


def _guardar_csv_simple(df_filtrado, nombre_base, sufijo, ruta_salida, total_registros):
    """
    Guarda un DataFrame en un único archivo CSV
    """
    nombre_salida = f"{nombre_base}_{sufijo}.csv"
    ruta_archivo_salida = Path(ruta_salida) / nombre_salida
    
    print(f"\nGuardando en CSV: {nombre_salida}")
    
    while True:
        try:
            
            # Guardar en CSV 
            df_filtrado.to_csv(
                ruta_archivo_salida,
                index=False,
                encoding='utf-8-sig',  # UTF-8 con BOM para Excel
                sep=','
            )
            
            print(f"✓ Archivo CSV guardado exitosamente")
            print(f"  Registros: {total_registros:,}")
            break  # Salir del bucle si se guardó exitosamente
            
        except PermissionError:
            print(f"\n{'='*80}")
            print("✗ ERROR: No se puede guardar el archivo")
            print(f"{'='*80}")
            print(f"El archivo está abierto o bloqueado:")
            print(f"  {ruta_archivo_salida}")
            print("\nAcciones sugeridas:")
            print("  1. Cierre el archivo si está abierto en Excel u otro programa")
            print("  2. Verifique que tiene permisos de escritura en la carpeta")
            print(f"{'='*80}")
            
            respuesta = input("\n¿Desea reintentar? (S/N): ").strip().upper()
            if respuesta != 'S':
                print("\n✗ Guardado cancelado por el usuario")
                raise  # Re-lanzar la excepción para que se maneje en niveles superiores


def _guardar_csv_dividido(df_filtrado, nombre_base, sufijo, ruta_salida, total_registros, limite_excel):
    """
    Divide y guarda un DataFrame en múltiples archivos CSV
    """
    # Calcular número de partes necesarias
    num_partes = (total_registros + limite_excel - 1) // limite_excel  # Redondeo hacia arriba
    
    print(f"  Se crearán {num_partes} archivos")
    
    tamaño_total_mb = 0
    
    for i in range(num_partes):
        # Calcular índices de inicio y fin para esta parte
        inicio_idx = i * limite_excel
        fin_idx = min((i + 1) * limite_excel, total_registros)
        
        # Extraer el chunk correspondiente
        df_parte = df_filtrado.iloc[inicio_idx:fin_idx]
        registros_parte = len(df_parte)
        
        # Crear nombre del archivo con el número de parte
        nombre_salida = f"{nombre_base}_{sufijo}_parte{i + 1}.csv"
        ruta_archivo_salida = Path(ruta_salida) / nombre_salida
        
        print(f"\n  Guardando parte {i + 1}/{num_partes}: {nombre_salida}")
        print(f"    Registros: {registros_parte:,}")
        
        # Intentar guardar con manejo de errores
        while True:
            try:
                # Guardar esta parte
                df_parte.to_csv(
                    ruta_archivo_salida,
                    index=False,
                    encoding='utf-8-sig',
                    sep=','
                )
                
                tamaño_parte_mb = ruta_archivo_salida.stat().st_size / (1024 * 1024)
                tamaño_total_mb += tamaño_parte_mb
                
                print(f"    ✓ Guardado")
                break  # Salir del bucle si se guardó exitosamente
                
            except PermissionError:
                print(f"\n{'='*80}")
                print(f"✗ ERROR: No se puede guardar la parte {i + 1}")
                print(f"{'='*80}")
                print(f"El archivo está abierto o bloqueado:")
                print(f"  {ruta_archivo_salida}")
                print("\nAcciones sugeridas:")
                print("  1. Cierre el archivo si está abierto en Excel u otro programa")
                print("  2. Verifique que tiene permisos de escritura en la carpeta")
                print(f"{'='*80}")
                
                respuesta = input("\n¿Desea reintentar? (S/N): ").strip().upper()
                if respuesta != 'S':
                    print(f"\n✗ Guardado cancelado por el usuario en la parte {i + 1}")
                    raise  # Re-lanzar la excepción
    
    print(f"\n✓ Todos los archivos CSV guardados exitosamente")
    print(f"  Total de partes: {num_partes}")
    print(f"  Total de registros: {total_registros:,}")
