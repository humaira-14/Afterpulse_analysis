import strax
import straxen
import cutax
import sys
import os
import subprocess
import numpy as np
import yaml
import pandas as pd

CMT_VERSION = 'ONLINE'
CONTAINER = 'xenonnt-2024.01.1.simg'

with open('info.yaml', 'r') as file:
    info = yaml.safe_load(file)
    data_outpath = info['out_paths']['data'].format('ONLINE')
    result_outpath = info['out_paths']['results'].format('ONLINE')

st = cutax.contexts.xenonnt_online(include_rucio_remote=True, _rucio_path=None)
st.storage.append(strax.DataDirectory('/project/lgrandi/xenonnt/processed/', readonly=True))
st.storage.append(strax.DataDirectory('/project/lgrandi/xenonnt/processed/', readonly=True))

runs = st.select_runs(run_mode='tpc*pmtap')

run = runs.head(1)['name'].values.astype('str')[0]
date = pd.to_datetime(runs.head(1)['start'].values[0]).strftime('%Y%m%d')

print(f'Run {run} found. Checking if it has already been analysed...')

runpath = f'{data_outpath}{date}_run{run}/'
resultpath = f'{result_outpath}{date}_run{run}/' 

for path in [runpath, resultpath]:
    if os.path.isdir(path):
        print(f'Outpath {path} already exists! Stopping to avoid overwriting')
        sys.exit(1)

#try:
#    ap = st.get_df(run, 'afterpulses', selection_str='channel == 296')

#except DataNotAvailable:
#    print(f'Data for run {run} not found. Exiting.')
#    sys.exit(1)

sbatch_string = f'''#!/bin/bash
#SBATCH --job-name={run}_apanalysis_{CMT_VERSION}
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=5
#SBATCH --mem-per-cpu=4000
#SBATCH --mail-type=ALL
#SBATCH --time=12:00:00
#SBATCH --partition=build
#SBATCH --account=pi-lgrandi
#SBATCH --output=/project/lgrandi/flehmke/afterpulses/jobsubmission/log/out_apanalysis_{CMT_VERSION}_{run}.log
#SBATCH --error=/project/lgrandi/flehmke/afterpulses/jobsubmission/log/err_apanalysis_{CMT_VERSION}_{run}.log
#SBATCH --mail-user=torben.flehmke@fysik.su.se

echo "loading singularity module"
module load singularity

CONTAINER="/project2/lgrandi/xenonnt/singularity-images/{CONTAINER}"

COMMAND="python /project/lgrandi/flehmke/afterpulses/scripts/afterpulse_analysis.py -i {run} -v {CMT_VERSION}"

echo "starting execution"
singularity exec --bind /project --bind /project/ --bind /scratch/midway2/$USER --bind /project/lgrandi/xenonnt/dali:/dali $CONTAINER $COMMAND

echo "Done!"
'''

batchfile = f'/project/lgrandi/flehmke/afterpulses/jobsubmission/temporarysbatchfiles/apanalysis_{run}.sbatch'
with open(batchfile, mode='w') as f:
    f.write(sbatch_string)

os.system(f'chmod +x {batchfile}')

cmd = 'sbatch {}'.format(batchfile)
os.system(cmd)
