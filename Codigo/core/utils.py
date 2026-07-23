"""
Módulo de utilidades
Responsabilidad: Funciones de interfaz de usuario, validaciones y helpers
"""

import os


def limpiar_pantalla():
    """Limpia la pantalla de la consola"""
    os.system('cls' if os.name == 'nt' else 'clear')


def mostrar_banner():
    """Muestra el banner del programa"""
    print("=" * 80)
    print(" " * 20 + "DEPURADOR DE ARCHIVOS CDT - FINACLE")
    print("=" * 80)
    print()


def solicitar_nombre_archivo():
    """Solicita al usuario el nombre del archivo a procesar"""
    print("Por favor, ingrese el nombre del archivo TXT a procesar")
    print("(puede incluir o no la extensión .txt):")
    nombre = input("> ").strip()
    
    # Agregar extensión .txt si no la tiene
    if not nombre.lower().endswith('.txt'):
        nombre += '.txt'
    
    return nombre


def mostrar_resumen(total_registros, vigentes, anulados, tiempo_total):
    """Muestra un resumen completo del procesamiento"""
    print(f"\n{'='*80}")
    print(f"{' '*28}RESUMEN DEL PROCESO")
    print(f"{'='*80}")
    print(f"Total de registros procesados:     {total_registros:>12,}")
    print(f"Registros VIGENTES:                 {vigentes:>12,}  ({vigentes/total_registros*100:>5.2f}%)")
    print(f"Registros ANULADOS/CANCELADOS:      {anulados:>12,}  ({anulados/total_registros*100:>5.2f}%)")
    print(f"{'-'*80}")
    print(f"Verificación:      {vigentes+anulados:>12,}")
    print(f"{'-'*80}")
    print(f"Tiempo total de procesamiento:      {tiempo_total/60:>12.2f} minutos")
    print(f"Registros procesados por segundo:   {total_registros/tiempo_total:>12,.0f} reg/s")
    print(f"{'='*80}")
