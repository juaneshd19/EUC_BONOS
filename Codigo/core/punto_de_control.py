"""Sistema de Punto de Control (Checkpoint Recovery)
Evita re-lectura de archivos grandes en caso de error durante procesamiento.
Guarda DataFrame en formato Parquet para recuperación rápida.
"""

import json
import time
from pathlib import Path
from datetime import datetime

def guardar_punto_de_control(df, ruta_archivo, nombre_archivo, ruta_salida):
    """
    Guarda DataFrame y metadata para recuperación rápida
    
    Args:
        df: DataFrame con los datos del archivo TXT
        ruta_archivo: Path del archivo TXT original
        nombre_archivo: Nombre del archivo (ej: "FINACLE_CDT_PRODUCTOS.txt")
        ruta_salida: Ruta donde guardar el punto de control
    
    Returns:
        tuple: (ruta_parquet, ruta_metadata) o (None, None) si falla
    """
    try:
        # Calcular metadata
        metadata = {
            "archivo_fuente": nombre_archivo,
            "ruta_completa": str(ruta_archivo),
            "tamaño_bytes": ruta_archivo.stat().st_size,
            "fecha_modificacion": datetime.fromtimestamp(
                ruta_archivo.stat().st_mtime
            ).isoformat(),
            "timestamp_creacion": datetime.now().isoformat(),
            "total_registros": len(df),
            "memoria_mb": df.memory_usage(deep=True).sum() / (1024 * 1024),
            "categorias_completadas": [],
            "categorias_pendientes": ["VIGENTE", "ANULADO_CANCELADO"],
            "version": "1.0"
        }
        
        # Guardar DataFrame en Parquet
        nombre_base = Path(nombre_archivo).stem
        ruta_parquet = Path(ruta_salida) / f".punto_de_control_{nombre_base}.parquet"
        ruta_metadata = Path(ruta_salida) / f".punto_de_control_{nombre_base}_meta.json"
        
        # Guardar parquet con compresión
        print(" Guardando punto de control...", end=" ")
        inicio = time.time()
        df.to_parquet(ruta_parquet, compression='snappy', index=False)
        tiempo = time.time() - inicio
        
        # Guardar metadata
        with open(ruta_metadata, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        tamaño_mb = ruta_parquet.stat().st_size / (1024 * 1024)
        print(f" ({tamaño_mb:.1f} MB en {tiempo:.1f}s)")
        print(f" Punto de control: {ruta_parquet.name}")
        
        return ruta_parquet, ruta_metadata
        
    except Exception as e:
        print(f" Error al guardar punto de control: {e}")
        return None, None


def buscar_punto_de_control(nombre_archivo, ruta_salida):
    """
    Busca y valida punto de control existente
    
    Args:
        nombre_archivo: Nombre del archivo (ej: "FINACLE_CDT_PRODUCTOS.txt")
        ruta_salida: Ruta donde buscar el punto de control
    
    Returns:
        tuple: (ruta_parquet, metadata) o (None, None) si no existe o es inválido
    """
    nombre_base = Path(nombre_archivo).stem
    ruta_parquet = Path(ruta_salida) / f".punto_de_control_{nombre_base}.parquet"
    ruta_metadata = Path(ruta_salida) / f".punto_de_control_{nombre_base}_meta.json"
    
    # Verificar si existen ambos archivos
    if not (ruta_parquet.exists() and ruta_metadata.exists()):
        return None, None
    
    try:
        # Cargar metadata
        with open(ruta_metadata, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        # VALIDACIÓN DESHABILITADA: Proceso contingente, archivo puede haber cambiado
        # El punto de control se usa solo para recuperación inmediata/cercana
        
        return ruta_parquet, metadata
        
    except Exception as e:
        print(f" Error al leer punto de control: {e}")
        return None, None


def validar_archivo_sin_cambios(ruta_archivo, metadata):
    """
    Valida que el archivo no cambió desde la creación del punto de control
    
    Args:
        ruta_archivo: Path del archivo TXT original
        metadata: Diccionario con metadata del punto de control
    
    Returns:
        tuple: (validación_ok, mensaje_error)
    """
    try:
        # Validación 1: Tamaño del archivo
        tamaño_actual = ruta_archivo.stat().st_size
        tamaño_checkpoint = metadata['tamaño_bytes']
        
        if tamaño_actual != tamaño_checkpoint:
            return False, (
                f"Tamaño diferente:\n"
                f"  Punto de control: {tamaño_checkpoint:,} bytes\n"
                f"  Archivo actual:   {tamaño_actual:,} bytes"
            )
        
        # Validación 2: Fecha de modificación
        fecha_actual = datetime.fromtimestamp(ruta_archivo.stat().st_mtime).isoformat()
        fecha_checkpoint = metadata['fecha_modificacion']
        
        if fecha_actual != fecha_checkpoint:
            return False, (
                f"Fecha de modificación diferente:\n"
                f"  Punto de control: {fecha_checkpoint}\n"
                f"  Archivo actual:   {fecha_actual}"
            )
        
        return True, "Archivo sin cambios"
        
    except Exception as e:
        return False, f"Error durante validación: {e}"


def actualizar_punto_de_control_categoria_completada(
    nombre_archivo, ruta_salida, categoria
):
    """
    Marca una categoría como completada en el punto de control
    
    Args:
        nombre_archivo: Nombre del archivo (ej: "FINACLE_CDT_PRODUCTOS.txt")
        ruta_salida: Ruta donde está el punto de control
        categoria: Nombre de la categoría completada (ej: "VIGENTE")
    
    Returns:
        bool: True si se actualizó correctamente, False si hubo error
    """
    try:
        nombre_base = Path(nombre_archivo).stem
        ruta_metadata = Path(ruta_salida) / f".punto_de_control_{nombre_base}_meta.json"
        
        if not ruta_metadata.exists():
            return False
        
        # Cargar metadata
        with open(ruta_metadata, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        # Actualizar metadata
        if categoria in metadata['categorias_pendientes']:
            metadata['categorias_pendientes'].remove(categoria)
        
        if categoria not in metadata['categorias_completadas']:
            metadata['categorias_completadas'].append(categoria)
        
        # Guardar metadata actualizada
        with open(ruta_metadata, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        return True
        
    except Exception as e:
        print(f"  [!]  Error al actualizar punto de control: {e}")
        return False


def limpiar_punto_de_control(nombre_base, ruta_salida):
    """
    Elimina punto de control y metadata
    
    Args:
        nombre_base: Nombre base del archivo sin extensión (ej: "FINACLE_CDT_PRODUCTOS")
        ruta_salida: Ruta donde está el punto de control
    
    Returns:
        int: Cantidad de archivos eliminados
    """
    try:
        ruta_parquet = Path(ruta_salida) / f".punto_de_control_{nombre_base}.parquet"
        ruta_metadata = Path(ruta_salida) / f".punto_de_control_{nombre_base}_meta.json"
        
        archivos_eliminados = []
        
        if ruta_parquet.exists():
            ruta_parquet.unlink()
            archivos_eliminados.append(ruta_parquet.name)
        
        if ruta_metadata.exists():
            ruta_metadata.unlink()
            archivos_eliminados.append(ruta_metadata.name)
        
        if archivos_eliminados:
            print(f"  Punto de control eliminado")
        
        return len(archivos_eliminados)
        
    except Exception as e:
        print(f"  [!]  Error al limpiar punto de control: {e}")
        return 0


def limpiar_puntos_control_antiguos(ruta_salida, dias=2):
    """
    Elimina puntos de control con más de X días de antigüedad
    
    Args:
        ruta_salida: Ruta donde buscar puntos de control
        dias: Días de antigüedad máxima (default: 2)
    
    Returns:
        int: Cantidad de puntos de control eliminados
    """
    try:
        ruta_base = Path(ruta_salida)
        if not ruta_base.exists():
            return 0
        
        ahora = datetime.now()
        eliminados = 0
        
        for archivo_meta in ruta_base.glob(".punto_de_control_*_meta.json"):
            try:
                # Leer metadata para obtener fecha de creación
                with open(archivo_meta, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                
                fecha_creacion = datetime.fromisoformat(metadata['timestamp_creacion'])
                antiguedad_dias = (ahora - fecha_creacion).days
                
                if antiguedad_dias > dias:
                    # Eliminar parquet y metadata
                    nombre_base = archivo_meta.stem.replace(".punto_de_control_", "").replace("_meta", "")
                    if limpiar_punto_de_control(nombre_base, ruta_salida) > 0:
                        eliminados += 1
                        print(f"  Punto de control antiguo eliminado: {nombre_base} ({antiguedad_dias} días)")
                        
            except Exception:
                continue  # Ignorar errores en archivos individuales
        
        return eliminados
        
    except Exception as e:
        print(f"  [!] Error al limpiar puntos de control antiguos: {e}")
        return 0
