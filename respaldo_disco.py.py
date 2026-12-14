import os
import shutil
from datetime import datetime

# --- CONFIGURACIÓN ---
ORIGEN = "D:\\"                 # Unidad de CD/DVD (ej. "D:\\" en Windows o "/media/cdrom" en Linux)
DESTINO = "C:\\Respaldo_Disco"   # Carpeta destino en el disco duro
TAMANO_BLOQUE = 65536           # 64 KB por bloque de lectura
REINTENTOS_BLOQUE = 2           # Reintentos por bloque dañado
# ---------------------

def asegurar_carpeta(ruta):
    os.makedirs(ruta, exist_ok=True)

def copiar_con_rescate(src_file, dst_file, log_entries):
    asegurar_carpeta(os.path.dirname(dst_file))

    # Primer intento: copia directa y rápida
    try:
        shutil.copy2(src_file, dst_file)
        log_entries.append(f"[OK] {src_file} -> {dst_file}")
        return
    except Exception as e:
        log_entries.append(f"[AVISO] Error en copia directa de {src_file}: {e}. Iniciando lectura por bloques...")

    # Segundo intento: lectura por bloques con relleno en sectores dañados
    bloques_danados = 0
    bloques_totales = 0

    try:
        tamano_total = os.path.getsize(src_file)
    except Exception:
        tamano_total = None

    try:
        with open(src_file, "rb") as f_in, open(dst_file, "wb") as f_out:
            while True:
                bloques_totales += 1
                data = None
                leido = False

                for _ in range(REINTENTOS_BLOQUE):
                    try:
                        data = f_in.read(TAMANO_BLOQUE)
                        leido = True
                        break
                    except Exception:
                        pass

                if not leido:
                    # Si el bloque completo no se puede leer, escribimos ceros y avanzamos
                    bloques_danados += 1
                    f_out.write(b"\x00" * TAMANO_BLOQUE)
                    try:
                        pos_actual = f_in.tell()
                        f_in.seek(pos_actual + TAMANO_BLOQUE)
                    except Exception:
                        break
                    continue

                if not data:
                    break

                f_out.write(data)

        if bloques_danados == 0:
            log_entries.append(f"[RESCATADO SIN HUECOS] {src_file} -> {dst_file}")
        else:
            log_entries.append(
                f"[PARCIAL - {bloques_danados}/{bloques_totales} BLOQUES CON CEROS] {src_file} -> {dst_file}"
            )
    except Exception as e:
        log_entries.append(f"[FALLO TOTAL] {src_file}: {e}")

def ejecutar_respaldo(origen, destino):
    asegurar_carpeta(destino)
    log_entries = []
    inicio = datetime.now()
    log_entries.append(f"=== Inicio de respaldo: {inicio} | Origen: {origen} | Destino: {destino} ===")

    if not os.path.exists(origen):
        print(f"La ruta de origen no existe: {origen}")
        return

    for raiz, _, archivos in os.walk(origen):
        for nombre in archivos:
            src_file = os.path.join(raiz, nombre)
            rel_path = os.path.relpath(src_file, origen)
            dst_file = os.path.join(destino, rel_path)

            print(f"Procesando: {rel_path}")
            copiar_con_rescate(src_file, dst_file, log_entries)

    fin = datetime.now()
    log_entries.append(f"=== Fin de respaldo: {fin} | Duración: {fin - inicio} ===")

    log_path = os.path.join(destino, "respaldo_log.txt")
    with open(log_path, "w", encoding="utf-8") as f_log:
        f_log.write("\n".join(log_entries) + "\n")

    print(f"\nProceso terminado. Revisa el registro en: {log_path}")

if __name__ == "__main__":
    ejecutar_respaldo(ORIGEN, DESTINO)