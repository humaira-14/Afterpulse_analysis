#!/usr/bin/env python3
import argparse
import os
import re
import numpy as np
import pandas as pd
import strax
import straxen
from tqdm.auto import tqdm

# HV_files folder inside the "minimal" directory (one level above scripts/)
DEFAULT_OUTPUT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "HV_files"
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Fetch XENONnT PMT HV values from SCADA for one or more run IDs."
    )
    parser.add_argument(
        "run_ids",
        type=str,
        nargs="+",
        help="One or more 6-digit run IDs formatted as 0##### (e.g., 090939 090940 ...)",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=str,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory where the output .npy files will be saved (default: %(default)s)",
    )
    args = parser.parse_args()

    for run_id in args.run_ids:
        if not re.fullmatch(r"0\d{5}", run_id):
            parser.error(f"Invalid run_id '{run_id}'. Expected format: 0##### (e.g., 090939).")

    return args


def fetch_hv(st, sc, run_id, output_dir):
    print(f"Starting run_metadata for {run_id}", flush=True)
    meta = st.run_metadata(run_id)
    print("Finished run_metadata", flush=True)
    tt = meta["start"].strftime("%Y%m%d")
    print(f"Run start date: {tt}", flush=True)

    records = []
    for ch in tqdm(range(494), desc=f"Fetching PMT HV ({run_id})"):
        df_hv = sc.get_scada_values(
            sc.find_pmt_names(ch),
            run_id=run_id,
            fill_gaps="interpolation",
            down_sampling=True,
            every_nth_value=2000,
        )
        hv = int(np.round(df_hv.iloc[0, 0]))
        records.append({"pmt_channel": ch, "HV": hv})

    df_result = pd.DataFrame(records)
    df_new = df_result.assign(HV=df_result["HV"].where(df_result["HV"] > 100, 0))

    output_path = os.path.join(output_dir, f"hv_values_{run_id}.npy")
    np.save(output_path, df_new["HV"].to_numpy())
    print(f"Saved HV array to {output_path}", flush=True)


def main():
    args = parse_args()

    st = straxen.contexts.xenonnt_online(
        _rucio_local_path="/project/lgrandi/rucio",
        include_rucio_local=True,
        output_folder="/project2/lgrandi/giovo/strax_data",
    )
    sc = straxen.SCADAInterface(st, use_progress_bar=False)

    os.makedirs(args.output_dir, exist_ok=True)

    failed = []
    for run_id in args.run_ids:
        try:
            fetch_hv(st, sc, run_id, args.output_dir)
        except Exception as e:
            print(f"ERROR for run {run_id}: {e}", flush=True)
            failed.append(run_id)

    if failed:
        print(f"Failed runs: {' '.join(failed)}", flush=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()