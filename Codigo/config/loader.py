"""
Módulo de carga y gestión de configuración
Responsabilidad: Leer y validar el archivo config.json
"""

import json
import sys
from pathlib import Path


def cargar_configuracion():
    """
    Carga la configuración desde el archivo config.json
    Busca el archivo en el mismo directorio que el ejecutable o script
    """
    # Determinar la ruta base 
    if getattr(sys, 'frozen', False):
        # Si es un ejecutable creado con PyInstaller
        ruta_base = Path(sys.executable).parent
    else:
        # Si es un script Python
        # __file__ = .../depurador_sabana/config/loader.py
        # parent = .../depurador_sabana/config/
        # parent.parent = .../depurador_sabana/
        # parent.parent.parent = .../ (raíz del proyecto donde está config.json)
        ruta_base = Path(__file__).parent.parent.parent
    
    archivo_config = ruta_base / 'config.json'
    
    # Validar existencia del archivo
    if not archivo_config.exists():
        print(f"\n{'='*80}")
        print("✗ ERROR: Archivo de configuración no encontrado")
        print(f"{'='*80}")
        print(f"No se encontró: {archivo_config}")
        print(f"Ubicación esperada: {ruta_base}")
        print("\nAsegúrese de que config.json existe en la raíz del proyecto.")
        print(f"{'='*80}")
        input("\nPresione Enter para salir...")
        sys.exit(1)
    
    # Leer y validar JSON válido
    try:
        with open(archivo_config, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        print(f"\n✗ ERROR: El archivo 'config.json' tiene un formato inválido")
        print(f"  Detalles: {str(e)}")
        input("\nPresione Enter para salir...")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ ERROR al leer config.json: {str(e)}")
        input("\nPresione Enter para salir...")
        sys.exit(1)
    
    # Validar claves requeridas
    claves_requeridas = ['rutas', 'encabezados', 'columna_estado', 'limite_excel','punto_de_control']
    claves_faltantes = [k for k in claves_requeridas if k not in config]
    
    if claves_faltantes:
        print(f"\n{'='*80}")
        print("✗ ERROR: config.json incompleto")
        print(f"{'='*80}")
        print(f"Claves faltantes: {', '.join(claves_faltantes)}")
        print(f"Claves requeridas: {', '.join(claves_requeridas)}")
        print(f"{'='*80}")
        input("\nPresione Enter para salir...")
        sys.exit(1)
    
    # Validar sub-claves de rutas
    if 'entrada' not in config['rutas'] or 'salida' not in config['rutas']:
        print(f"\n{'='*80}")
        print("✗ ERROR: Configuración de rutas incompleta")
        print(f"{'='*80}")
        print("Se requieren 'entrada' y 'salida' en config['rutas']")
        print(f"{'='*80}")
        input("\nPresione Enter para salir...")
        sys.exit(1)
    
    return config
