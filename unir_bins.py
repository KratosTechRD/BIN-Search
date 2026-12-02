#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
unir_bins.py
------------
Une uno o varios archivos CSV de BINs en uno solo, sin repetir ningún BIN.

Uso:
    python unir_bins.py                      # usa los archivos de ARCHIVOS_POR_DEFECTO
    python unir_bins.py a.csv b.csv c.csv    # usa los archivos que tú indiques
    python unir_bins.py --sin-json           # no genera el .json

Resultado:
    bins_unificados.csv   (para Excel u otros programas)
    bins_unificados.json  (para la página index.html)
"""

import csv
import json
import os
import sys

# ---------------------------------------------------------------------------
# 1) CONFIGURACIÓN: aquí puedes cambiar nombres de archivos y columnas
# ---------------------------------------------------------------------------

# Archivos que se leen si no escribes ninguno en la terminal.
# Los que no existan se saltan con un aviso (no se rompe el programa).
ARCHIVOS_POR_DEFECTO = ["bins.csv", "bins2.csv", "bins3.csv"]

# Columnas principales + complementarias. El orden de esta lista es el orden
# de las columnas en el resultado. "sources" se añade al final automáticamente.
CAMPOS = [
    "bin", "bin_length", "scheme", "type", "level", "issuer",
    "country", "country_code", "country_code3", "prepaid",
    "issuer_phone", "issuer_url", "bank_phone", "bank_url",
    "latitude", "longitude", "updated_at",
]

SALIDA_CSV = "bins_unificados.csv"
SALIDA_JSON = "bins_unificados.json"


# ---------------------------------------------------------------------------
# 2) FUNCIONES AUXILIARES
# ---------------------------------------------------------------------------

def limpiar(valor):
    """Quita espacios sobrantes y convierte vacío / NAN / None en ''."""
    if valor is None:
        return ""
    texto = str(valor).strip()
    if texto.upper() in ("", "NAN"):
        return ""
    return texto


def leer_csv(ruta):
    """
    Lee un CSV de forma segura y devuelve sus filas, una por una, como
    diccionarios {columna: valor} ya limpios.
    - encoding utf-8 + errors="replace": un carácter raro no detiene el programa.
    - newline="": forma correcta de abrir CSV con el módulo csv.
    """
    with open(ruta, "r", encoding="utf-8", errors="replace", newline="") as f:
        lector = csv.DictReader(f)
        for fila in lector:
            # Normalizamos nombres de columna (quita BOM, espacios, mayúsculas)
            # y limpiamos cada valor.
            yield {
                limpiar(k).lstrip("\ufeff").lower(): limpiar(v)
                for k, v in fila.items()
                if k is not None
            }


def normalizar_bin(texto):
    """Deja solo los dígitos del BIN (los ceros iniciales se conservan)."""
    return "".join(c for c in texto if c.isdigit())


# ---------------------------------------------------------------------------
# 3) PROGRAMA PRINCIPAL
# ---------------------------------------------------------------------------

def main():
    args = sys.argv[1:]
    generar_json = "--sin-json" not in args
    archivos = [a for a in args if not a.startswith("--")] or ARCHIVOS_POR_DEFECTO

    vistos = set()       # conjunto de control: BINs que ya registramos
    resultado = {}       # bin -> fila consolidada (una sola por BIN)
    leidas = 0
    repetidas = 0
    usados = 0

    for ruta in archivos:
        if not os.path.isfile(ruta):
            print(f"  [aviso] No existe '{ruta}', se omite.")
            continue
        usados += 1
        nombre = os.path.basename(ruta)
        print(f"Leyendo {nombre} ...")

        for fila in leer_csv(ruta):
            codigo = normalizar_bin(fila.get("bin", ""))
            if not codigo:
                continue  # fila sin BIN: no sirve
            leidas += 1

            if codigo not in vistos:
                # BIN nuevo: creamos su fila.
                vistos.add(codigo)
                nueva = {campo: fila.get(campo, "") for campo in CAMPOS}
                nueva["bin"] = codigo
                nueva["_fuentes"] = [nombre]
                resultado[codigo] = nueva
            else:
                # BIN repetido: NO añadimos otra fila. Solo rellenamos los
                # campos que seguían vacíos (gana siempre el primer dato válido).
                repetidas += 1
                existente = resultado[codigo]
                for campo in CAMPOS:
                    if not existente[campo] and fila.get(campo, ""):
                        existente[campo] = fila[campo]
                if nombre not in existente["_fuentes"]:
                    existente["_fuentes"].append(nombre)

    if not resultado:
        print("No se encontró ningún dato. Revisa los nombres de los archivos.")
        sys.exit(1)

    # bin_length: si quedó vacío, lo calculamos con el largo real del BIN.
    for codigo, fila in resultado.items():
        if not fila["bin_length"]:
            fila["bin_length"] = str(len(codigo))
        fila["sources"] = ";".join(fila.pop("_fuentes"))

    # Ordenamos por BIN (como texto, así "002102" va antes que "400000").
    filas = [resultado[c] for c in sorted(resultado)]

    # --- Guardar CSV ---
    columnas = CAMPOS + ["sources"]
    with open(SALIDA_CSV, "w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)

    # --- Guardar JSON (opcional): omite campos vacíos para pesar menos ---
    if generar_json:
        compactas = [{k: v for k, v in fila.items() if v != ""} for fila in filas]
        with open(SALIDA_JSON, "w", encoding="utf-8") as f:
            json.dump(compactas, f, ensure_ascii=False, separators=(",", ":"))

    print()
    print(f"Archivos usados:      {usados}")
    print(f"Filas leídas:         {leidas}")
    print(f"Repetidas fusionadas: {repetidas}")
    print(f"BINs únicos:          {len(filas)}")
    print(f"Creado: {SALIDA_CSV}" + (f" y {SALIDA_JSON}" if generar_json else ""))


if __name__ == "__main__":
    main()
