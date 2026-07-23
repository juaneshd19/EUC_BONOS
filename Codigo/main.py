"""Depurador de archivos TXT para CDT - Finacle
Este programa procesa archivos TXT grandes (430-600 MB, 1M+ registros) con información de CDT,
filtra por estado y genera archivos CSV para máximo rendimiento.
Orquesta todos los módulos: configuración, lectura, procesamiento, exportación y UI.
"""

import sys
import time
import shutil
import pandas as pd
from pathlib import Path
from datetime import datetime

# Ajustar el path para que funcione tanto al ejecutar directamente como con PyInstaller
if __name__ == "__main__":
    # Cuando se ejecuta directamente, agregar el directorio padre al path
    sys.path.insert(0, str(Path(__file__).parent.parent))

# Importaciones usando el nombre del paquete (funciona para ejecución directa y PyInstaller)
from depurador_sabana.config.loader import cargar_configuracion
from depurador_sabana.core.reader import buscar_archivo, leer_archivo_txt
from depurador_sabana.core.processor import procesar_vigentes, procesar_anulados_cancelados
from depurador_sabana.core.exporter import guardar_csv
from depurador_sabana.core.punto_de_control import (
    guardar_punto_de_control,
    buscar_punto_de_control,
    actualizar_punto_de_control_categoria_completada,
    limpiar_punto_de_control,
    limpiar_puntos_control_antiguos
)
from depurador_sabana.core.utils import (
    limpiar_pantalla, 
    mostrar_banner, 
    solicitar_nombre_archivo, 
    mostrar_resumen
)


def main():
    """Función principal del programa - Orquesta todos los módulos"""
    tiempo_inicio_total = time.time()
    ruta_temporal = None
    categorias_completadas = []  # Para rollback selectivo
    
    try:
        # Cargar configuración
        config = cargar_configuracion()
        
        # Extraer valores de configuración
        ruta_entrada = config['rutas']['entrada']
        ruta_salida = config['rutas']['salida']
        encabezados = config['encabezados']
        columna_estado = config['columna_estado']
        limite_excel = config.get('limite_excel', 1_048_575)
        
        # Configuración del punto de control (con valores por defecto)
        config_punto_control = config.get('punto_de_control', {})
        punto_control_habilitado = config_punto_control.get('habilitado', True)
        auto_limpiar_dias = config_punto_control.get('auto_limpiar_antiguos_dias', 2)
        
        # Crear función guardar_csv con límite configurado
        def guardar_csv_configurado(df_filtrado, nombre_archivo_original, sufijo, ruta_salida, inicio_proceso):
            return guardar_csv(df_filtrado, nombre_archivo_original, sufijo, ruta_salida, inicio_proceso, limite_excel)
        
        # UI: Banner y solicitud de archivo
        limpiar_pantalla()
        mostrar_banner()
        
        # Paso 1: Solicitar nombre del archivo
        nombre_archivo = solicitar_nombre_archivo()
        print(f"\nBuscando archivo: {nombre_archivo}")
        
        # Paso 2: Buscar el archivo
        ruta_archivo = buscar_archivo(nombre_archivo, ruta_entrada)
        
        if ruta_archivo is None:
            print(f"\n✗ ERROR: El archivo '{nombre_archivo}' no se encuentra en la ruta:")
            print(f"  {ruta_entrada}")
            input("\nPresione Enter para salir...")
            return
        
        print(f"✓ Archivo encontrado")
        
        # Paso 3: Verificar si existe punto de control
        punto_de_control = None
        metadata = None
        categorias_a_procesar = ["VIGENTE", "ANULADO_CANCELADO"]
        
        if punto_control_habilitado:
            # Limpiar puntos de control antiguos (si está configurado)
            if auto_limpiar_dias > 0:
                limpiar_puntos_control_antiguos(ruta_salida, auto_limpiar_dias)
            
            punto_de_control, metadata = buscar_punto_de_control(
                nombre_archivo, ruta_salida
            )
        
        if punto_de_control and metadata:
            # PUNTO DE CONTROL ENCONTRADO
            print(f"\n{'='*80}")
            print("PUNTO DE CONTROL DETECTADO")
            print(f"{'='*80}")
            print(f"Archivo:          {metadata['archivo_fuente']}")
            print(f"Última lectura:   {metadata['timestamp_creacion'][:19].replace('T', ' ')}")
            print(f"Registros:        {metadata['total_registros']:,}")
            
            if metadata['categorias_completadas']:
                print(f"✓ Completadas:    {', '.join(metadata['categorias_completadas'])}")
            if metadata['categorias_pendientes']:
                print(f"[!] Pendientes:     {', '.join(metadata['categorias_pendientes'])}")
            
            print(f"{'='*80}")
            
            respuesta = input("\n¿Desea continuar desde el punto de control? (S/N): ").strip().upper()
            
            if respuesta == 'S':
                print("✓ Cargando datos desde punto de control...")
                
                df = pd.read_parquet(punto_de_control)
                
                # Configurar categorías a procesar y completadas
                categorias_a_procesar = metadata['categorias_pendientes']
                categorias_completadas = metadata['categorias_completadas']
                
                # Detectar si existe carpeta temporal con archivos preservados
                carpetas_temp = list(Path(ruta_salida).glob(".temp_*"))
                if carpetas_temp:
                    ruta_temporal = carpetas_temp[0]  # Usar la primera encontrada
                    print(f"Carpeta temporal detectada: {ruta_temporal.name}")
                    archivos_preservados = list(ruta_temporal.glob("*.csv"))
                    if archivos_preservados:
                        print(f"  {len(archivos_preservados)} archivo(s) preservado(s) de ejecución anterior")
                else:
                    # Crear nueva carpeta temporal
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    ruta_temporal = Path(ruta_salida) / f".temp_{timestamp}"
                    ruta_temporal.mkdir(parents=True, exist_ok=True)
            else:
                print("\nProcesando desde cero...")
                limpiar_punto_de_control(Path(nombre_archivo).stem, ruta_salida)
                df = leer_archivo_txt(ruta_archivo, encabezados)
                guardar_punto_de_control(df, ruta_archivo, nombre_archivo, ruta_salida)
        else:
            # NO HAY PUNTO DE CONTROL o está deshabilitado
            print("\nLeyendo archivo TXT...")
            df = leer_archivo_txt(ruta_archivo, encabezados)
            
            # Guardar punto de control si está habilitado
            if punto_control_habilitado:
                guardar_punto_de_control(df, ruta_archivo, nombre_archivo, ruta_salida)
        
        total_registros = len(df)
        
        # Validar que el archivo contiene registros
        if total_registros == 0:
            print(f"\n{'='*80}")
            print("[!]  ADVERTENCIA: El archivo no contiene registros")
            print(f"{'='*80}")
            print(f"El archivo {nombre_archivo} está vacío o solo contiene encabezados")
            print("No hay datos para procesar.")
            print(f"{'='*80}")
            input("\nPresione Enter para salir...")
            return
        
        # Validar que la columna de estado existe
        if columna_estado not in df.columns:
            print(f"\n{'='*80}")
            print("✗ ERROR: Columna de estado no encontrada")
            print(f"{'='*80}")
            print(f"Se esperaba la columna: '{columna_estado}'")
            print(f"\nColumnas disponibles en el archivo:")
            for i, col in enumerate(df.columns, 1):
                print(f"  {i}. {col}")
            print(f"{'='*80}")
            print("\nVerifique:")
            print("  1. La estructura del archivo TXT coincide con config.json")
            print("  2. El valor de 'columna_estado' en config.json es correcto")
            print(f"{'='*80}")
            input("\nPresione Enter para salir...")
            return
        
        # Crear carpeta temporal si no existe (puede existir de ejecución anterior)
        if not ruta_temporal or not ruta_temporal.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            ruta_temporal = Path(ruta_salida) / f".temp_{timestamp}"
            ruta_temporal.mkdir(parents=True, exist_ok=True)
            print(f"\n Usando carpeta temporal")
            print(f"  {ruta_temporal}")
        
        # Paso 4: Procesar categorías (solo las pendientes)
        vigentes = 0
        anulados = 0
        
        if "VIGENTE" in categorias_a_procesar:
            vigentes = procesar_vigentes(df, nombre_archivo, columna_estado, str(ruta_temporal), guardar_csv_configurado)
            if punto_control_habilitado:
                actualizar_punto_de_control_categoria_completada(nombre_archivo, ruta_salida, "VIGENTE")
                categorias_completadas.append("VIGENTE")
        else:
            print("\n⏭ Saltando VIGENTE (ya completada)")
        
        if "ANULADO_CANCELADO" in categorias_a_procesar:
            anulados = procesar_anulados_cancelados(df, nombre_archivo, columna_estado, str(ruta_temporal), guardar_csv_configurado)
            if punto_control_habilitado:
                actualizar_punto_de_control_categoria_completada(nombre_archivo, ruta_salida, "ANULADO_CANCELADO")
                categorias_completadas.append("ANULADO_CANCELADO")
        else:
            print("\n⏭ Saltando ANULADO_CANCELADO (ya completada)")
        
        # Si llegamos aquí, TODO salió bien - Mover archivos a destino final
        print(f"\n{'='*80}")
        print("✓ Todos los archivos procesados exitosamente")
        print(" Moviendo archivos a carpeta de resultados...")
        print(f"{'='*80}")
        
        archivos_movidos = 0
        for archivo_temp in ruta_temporal.glob("*.csv"):
            destino = Path(ruta_salida) / archivo_temp.name
            shutil.move(str(archivo_temp), str(destino))
            archivos_movidos += 1
            print(f"  ✓ {archivo_temp.name}")
        
        # Eliminar carpeta temporal vacía
        ruta_temporal.rmdir()
        ruta_temporal = None  # Ya no existe
        
        # Limpiar punto de control (ya no se necesita)
        if punto_control_habilitado:
            limpiar_punto_de_control(Path(nombre_archivo).stem, ruta_salida)
        
        print(f"\n✓ {archivos_movidos} archivo(s) movido(s) a {ruta_salida}")
        
        # Mostrar resumen
        tiempo_total = time.time() - tiempo_inicio_total
        mostrar_resumen(total_registros, vigentes, anulados, tiempo_total)
        
        print("\n✓ Proceso completado exitosamente!")
        
    except KeyboardInterrupt:
        print("\n\n✗ Proceso cancelado por el usuario")
        _limpiar_temporales(ruta_salida, ruta_temporal, categorias_completadas=categorias_completadas)
        
    except Exception as e:
        print(f"\n{'='*80}")
        print("✗ ERROR CRÍTICO")
        print(f"{'='*80}")
        print(f"Mensaje: {str(e)}")
        import traceback
        print("\nDetalles técnicos:")
        traceback.print_exc()
        
        # ROLLBACK: Eliminar archivos temporales (preservando completados)
        print(f"\n{'='*80}")
        print("ROLLBACK SELECTIVO: Procesando archivos temporales...")
        print(f"{'='*80}")
        _limpiar_temporales(ruta_salida, ruta_temporal, categorias_completadas=categorias_completadas)
        print("✓ Rollback completado")
        print(" Archivos no finalizados eliminados - Puede reintentar de forma segura")
        
    finally:
        input("\nPresione Enter para salir...")


def _limpiar_temporales(ruta_salida, ruta_temporal_actual=None, categorias_completadas=None):
    """
    Elimina carpetas temporales en caso de error (ROLLBACK SELECTIVO)
    Preserva archivos de categorías completadas para optimizar re-ejecuciones
    
    Args:
        ruta_salida: Ruta base donde buscar carpetas temporales
        ruta_temporal_actual: Ruta de la carpeta temporal actual (si existe)
        categorias_completadas: Lista de categorías que ya se completaron (ej: ["VIGENTE"])
    """
    if categorias_completadas is None:
        categorias_completadas = []
    
    if ruta_temporal_actual and Path(ruta_temporal_actual).exists():
        try:
            # ROLLBACK SELECTIVO: Eliminar solo archivos no completados
            archivos_eliminados = 0
            archivos_preservados = 0
            
            for archivo in Path(ruta_temporal_actual).glob("*.csv"):
                categoria = _identificar_categoria_archivo(archivo.name)
                
                if categoria in categorias_completadas:
                    # Preservar archivo de categoría completada
                    archivos_preservados += 1
                    print(f" Preservado: {archivo.name} (categoría: {categoria})")
                else:
                    # Eliminar archivo de categoría fallida/pendiente
                    archivo.unlink()
                    archivos_eliminados += 1
                    print(f"   Eliminado: {archivo.name}")
            
            # Si la carpeta quedó vacía, eliminarla
            archivos_restantes = list(Path(ruta_temporal_actual).glob("*"))
            if not archivos_restantes:
                Path(ruta_temporal_actual).rmdir()
                print(f" Carpeta temporal vacía eliminada: {Path(ruta_temporal_actual).name}")
            else:
                print(f" Carpeta temporal preservada con {len(archivos_restantes)} archivo(s)")
            
            if categorias_completadas:
                print(f"\n  Categorías preservadas: {', '.join(categorias_completadas)}")
                print(f"  En la próxima ejecución solo procesará categorías pendientes")
                
        except Exception as e:
            print(f" No se pudo procesar {Path(ruta_temporal_actual).name}: {e}")
    
    # Limpiar cualquier otra carpeta temporal antigua (sin preservación)
    ruta_base = Path(ruta_salida)
    if ruta_base.exists():
        for temp_dir in ruta_base.glob(".temp_*"):
            if temp_dir.is_dir() and temp_dir != Path(ruta_temporal_actual):
                try:
                    shutil.rmtree(temp_dir)
                    print(f" Carpeta temporal antigua eliminada: {temp_dir.name}")
                except Exception as e:
                    print(f" No se pudo eliminar {temp_dir.name}: {e}")


def _identificar_categoria_archivo(nombre_archivo):
    """
    Identifica a qué categoría pertenece un archivo CSV basándose en su nombre
    
    Args:
        nombre_archivo: Nombre del archivo (ej: "FINACLE_CDT_2026-01-26_VIGENTE.csv")
        
    Returns:
        str: Categoría del archivo ("VIGENTE", "ANULADO_CANCELADO", "OTROS_ESTADOS") o None
    """
    nombre_upper = nombre_archivo.upper()
    
    # Patrón: el nombre del archivo termina con _CATEGORIA.csv o _CATEGORIA_parteN.csv
    if "_VIGENTE" in nombre_upper:
        return "VIGENTE"
    elif "_ANULADO_CANCELADO" in nombre_upper:
        return "ANULADO_CANCELADO"    
    return None


# ==================== PUNTO DE ENTRADA ====================

if __name__ == "__main__":
    main()
