#!/usr/bin/env python3
"""
procesar_mseed.py
Pipeline de procesamiento del dashboard sismico:

    data.mseed  ->  datos_sismicos.csv  ->  datos_sismicos_web.json

1) Lee el archivo miniSEED (formato estandar de sismologia) con ObsPy.
2) Exporta TODAS las muestras a CSV (epoch, iso8601_utc, amplitud).
3) Aplica downsampling por maximo y minimo por segundo (se conserva el pico,
   que es lo que dispara la alerta; un promedio lo suavizaria).
4) Calcula la linea base (mediana), la desviacion maxima y la alerta por umbral.
5) Escribe el JSON ligero que consume el frontend.

Uso:
    pip install obspy numpy
    python procesar_mseed.py datos.mseed
    python procesar_mseed.py datos.mseed --umbral 500 --salida-json dashboard_sismico/datos_sismicos_web.json
"""
import argparse
import csv
import json
from datetime import datetime, timezone

import numpy as np
from obspy import read


def iso(epoch: float, micro: bool = False) -> str:
    """Epoch (s) -> ISO 8601 UTC. Con micro=True incluye microsegundos."""
    dt = datetime.fromtimestamp(epoch, tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ") if micro else dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    ap = argparse.ArgumentParser(description="miniSEED -> CSV -> JSON reducido")
    ap.add_argument("mseed", help="Archivo .mseed de entrada")
    ap.add_argument("--umbral", type=float, default=500, help="Umbral de alerta en cuentas (default 500)")
    ap.add_argument("--salida-csv", default="datos_sismicos.csv")
    ap.add_argument("--salida-json", default="datos_sismicos_web.json")
    args = ap.parse_args()

    # 1) Lectura del miniSEED
    st = read(args.mseed)
    st.merge(method=1, fill_value="interpolate")  # une trazas si el archivo viene fragmentado
    tr = st[0]
    amp = tr.data.astype(np.int64)
    fs = tr.stats.sampling_rate
    t0 = tr.stats.starttime.timestamp
    epochs = t0 + np.arange(len(amp)) / fs
    print(f"{tr.id} | {fs:g} Hz | {len(amp):,} muestras | {tr.stats.starttime} -> {tr.stats.endtime}")

    # 2) CSV con todas las muestras originales
    with open(args.salida_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["epoch", "iso8601_utc", "amplitud"])
        for e, a in zip(epochs, amp):
            w.writerow([f"{e:.6f}", iso(e, micro=True), int(a)])
    print(f"CSV escrito: {args.salida_csv}")

    # 3) Downsampling: maximo y minimo por segundo
    seg = np.floor(epochs).astype(np.int64)
    segs_unicos, inicio = np.unique(seg, return_index=True)
    maximo = np.maximum.reduceat(amp, inicio)
    minimo = np.minimum.reduceat(amp, inicio)

    # 4) Linea base (mediana), pico absoluto y alerta
    base = float(np.median(amp))
    desv = amp - base
    i = int(np.abs(desv).argmax())
    pico = {
        "amplitud_cruda": int(amp[i]),
        "desviacion_respecto_a_base": float(desv[i]),
        "tiempo_utc": iso(float(epochs[i]), micro=True),
        "epoch": round(float(epochs[i]), 6),
    }
    alerta = abs(desv[i]) > args.umbral

    # 5) JSON para el frontend
    salida = {
        "metadatos": {
            "red": tr.stats.network,
            "estacion": tr.stats.station,
            "canal": tr.stats.channel,
            "inicio_utc": iso(float(segs_unicos[0])),
            "fin_utc": iso(float(segs_unicos[-1])),
            "reduccion": "maximo y minimo por segundo",
            "muestras_originales": int(len(amp)),
            "puntos_resultantes": int(len(segs_unicos)),
        },
        "alerta": {"umbral": args.umbral if args.umbral % 1 else int(args.umbral),
                   "activada": bool(alerta), "pico_absoluto": pico},
        "datos": {
            "epoch": [int(s) for s in segs_unicos],
            "iso8601": [iso(float(s)) for s in segs_unicos],
            "maximo": [int(v) for v in maximo],
            "minimo": [int(v) for v in minimo],
        },
    }
    with open(args.salida_json, "w", encoding="utf-8") as f:
        json.dump(salida, f, separators=(",", ":"))

    print(f"JSON escrito: {args.salida_json} "
          f"({len(amp):,} -> {len(segs_unicos):,} puntos, {100 * (1 - len(segs_unicos) / len(amp)):.1f}% menos)")
    print(f"Base (mediana): {base:g} | pico: {pico['desviacion_respecto_a_base']:g} cuentas "
          f"a las {pico['tiempo_utc']} | alerta: {'ACTIVADA' if alerta else 'sin alerta'}")


if __name__ == "__main__":
    main()
