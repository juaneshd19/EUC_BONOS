"""
Módulo de lectura de archivos
Responsabilidad: Buscar y leer archivos TXT de forma optimizada
"""

import pandas as pd
import time
from pathlib import Path


def buscar_archivo(nombre_archivo, ruta_entrada):
    """
    Busca el archivo en la ruta de entrada definida
    
    Args:
        nombre_archivo: Nombre del archivo a buscar
        ruta_entrada: Ruta donde buscar el archivo
        
    Returns:
        Path completo del archivo si existe, None si no se encuentra
    """
    ruta_completa = Path(ruta_entrada) / nombre_archivo
    
    try:
        if ruta_completa.exists():
            return ruta_completa
        else:
            return None
    except OSError as e:
        # Error de red (VPN caída, servidor inaccesible, timeout, etc.)
        print(f"\n{'='*80}")
        print("✗ ERROR DE CONEXIÓN DE RED")
        print(f"{'='*80}")
        print(f"No se puede acceder a la ruta de red: {ruta_entrada}")
        print(f"\nDetalles del error: {str(e)}")
        print("\nPosibles causas:")
        print("  1. La VPN está desconectada")
        print("  2. El servidor de red no está disponible")
        print("  3. No tiene permisos para acceder a la carpeta")
        print("  4. Timeout de conexión de red")
        print(f"{'='*80}")
        return None


def leer_archivo_txt(ruta_archivo, encabezados):
    """
    Lee el archivo TXT de forma optimizada para máximo rendimiento
    
    Args:
        ruta_archivo: Path del archivo a leer
        encabezados: Lista de nombres de columnas
        
    Returns:
        DataFrame de pandas con los datos y encabezados
    """
    print(f"\n{'='*80}")
    print(f"LECTURA DE ARCHIVO: {ruta_archivo.name}")
    print(f"{'='*80}")
    
    # Obtener tamaño del archivo
    tamaño_mb = ruta_archivo.stat().st_size / (1024 * 1024)
    print(f"Tamaño del archivo: {tamaño_mb:,.1f} MB")
    print("\nIniciando lectura...")
    
    inicio = time.time()
    
    try:
        df = pd.read_csv(
            ruta_archivo,
            sep='|',
            header=None,
            names=encabezados,
            encoding='latin-1',
            dtype=str,  
            na_filter=False,  
            on_bad_lines='skip',
            engine='c'  # Motor C para mejor rendimiento
        )
        
        tiempo_lectura = time.time() - inicio
        print(f"\n✓ Archivo leído exitosamente")
        print(f"  Registros totales: {len(df):,}")
        print(f"  Columnas: {len(df.columns)}")
        print(f"  Tiempo de lectura: {tiempo_lectura:.1f} segundos")
        
        return df
        
    except OSError as e:
        # Error de red durante la lectura (VPN se cayó mientras leía)
        print(f"\n{'='*80}")
        print("✗ ERROR DE CONEXIÓN DE RED DURANTE LA LECTURA")
        print(f"{'='*80}")
        print(f"Se perdió la conexión mientras se leía el archivo: {ruta_archivo}")
        print(f"\nDetalles del error: {str(e)}")
        print("\nPosibles causas:")
        print("  1. La VPN se desconectó durante la lectura")
        print("  2. Se perdió la conexión con el servidor de red")
        print("  3. Timeout de conexión de red")
        print(f"{'='*80}")
        raise
    except Exception as e:
        print(f"\n✗ ERROR al leer el archivo:")
        print(f"  {str(e)}")
        raise
