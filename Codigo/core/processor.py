"""
Módulo de procesamiento de datos
Responsabilidad: Filtrar datos según el estado
"""

import time


def procesar_vigentes(df, nombre_archivo_original, columna_estado, ruta_salida, guardar_csv_func):
    """
    Filtra los registros con estado diferente a ANULADO o CANCELADO
    
    Args:
        df: DataFrame con todos los datos
        nombre_archivo_original: Nombre del archivo original
        columna_estado: Nombre de la columna de estado
        ruta_salida: Ruta donde guardar el archivo
        guardar_csv_func: Función para guardar CSV
        
    Returns:
        Número de registros filtrados
    """
    print(f"\n{'='*80}")
    print("FILTRANDO REGISTROS VIGENTES")
    print(f"{'='*80}")
    
    inicio = time.time()
    
    print("Normalizando y filtrando...")
    estados = df[columna_estado].str.upper().str.strip()
    mascara_vigentes = ~estados.isin(['ANULADO', 'CANCELADO'])
    
    df_vigentes = df[mascara_vigentes]
    total_vigentes = len(df_vigentes)
    
    print(f"✓ Registros VIGENTES encontrados: {total_vigentes:,}")
    
    if total_vigentes > 0:
        guardar_csv_func(df_vigentes, nombre_archivo_original, "VIGENTE", ruta_salida, inicio)
    else:
        print("[!] No se encontraron registros VIGENTES")
    
    print(f"\nTiempo total procesamiento VIGENTES: {time.time() - inicio:.1f} segundos")
    return total_vigentes


def procesar_anulados_cancelados(df, nombre_archivo_original, columna_estado, ruta_salida, guardar_csv_func):
    """
    Filtra los registros con estado ANULADO o CANCELADO
    
    Args:
        df: DataFrame con todos los datos
        nombre_archivo_original: Nombre del archivo original
        columna_estado: Nombre de la columna de estado
        ruta_salida: Ruta donde guardar el archivo
        guardar_csv_func: Función para guardar CSV
        
    Returns:
        Número de registros filtrados
    """
    print(f"\n{'='*80}")
    print("FILTRANDO REGISTROS ANULADOS Y CANCELADOS")
    print(f"{'='*80}")
    
    inicio = time.time()
    
    print("Normalizando y filtrando...")
    estados = df[columna_estado].str.upper().str.strip()
    mascara_anulados = estados.isin(['ANULADO', 'CANCELADO'])
    
    df_anulados = df[mascara_anulados]
    total_anulados = len(df_anulados)
    
    print(f"✓ Registros ANULADOS/CANCELADOS encontrados: {total_anulados:,}")
    
    if total_anulados > 0:
        guardar_csv_func(df_anulados, nombre_archivo_original, "ANULADO_CANCELADO", ruta_salida, inicio)
    else:
        print("[!] No se encontraron registros ANULADOS o CANCELADOS")
    
    print(f"\nTiempo total procesamiento ANULADOS/CANCELADOS: {time.time() - inicio:.1f} segundos")
    return total_anulados

