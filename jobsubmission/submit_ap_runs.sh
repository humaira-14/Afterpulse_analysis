#!/bin/bash
# Submit one afterpulse-analysis job per run ID.
# Usage: bash submit_ap_runs.sh VERSION RUN_ID [RUN_ID ...]
#   e.g. bash submit_ap_runs.sh v18 091979 091320 090939 090840 090729 090539
# Optional: DEPEND=<jobid> bash submit_ap_runs.sh ...  -> jobs wait until that job
#   (e.g. the fetch_HV job) has ended; the HV-file check then happens inside the job.
# Optional: OVERWRITE=1 bash submit_ap_runs.sh ...  -> replace existing data/results folders
# Each run uses its own HV file: /home/hnazneen/copy/minimal/HV_files/hv_values_<run>.npy

VERSION=$1; shift
DIR=/home/hnazneen/copy/minimal/jobsubmission
HV_DIR=/home/hnazneen/copy/minimal/HV_files
cd /home/hnazneen/copy/minimal   # the analysis reads info.yaml from here

for RUN in "$@"; do
  if [ -z "$DEPEND" ] && [ ! -f "$HV_DIR/hv_values_${RUN}.npy" ]; then
    echo "Skipping $RUN: no HV file $HV_DIR/hv_values_${RUN}.npy"
    continue
  fi
  BATCH=$DIR/temporarysbatchfiles/apanalysis_${RUN}.sbatch
  cat > $BATCH <<EOT
#!/bin/bash
#SBATCH --job-name=${RUN}_apanalysis_${VERSION}
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=5
#SBATCH --mem-per-cpu=8000
#SBATCH --time=4:00:00
#SBATCH --partition=caslake
#SBATCH --account=pi-lgrandi
#SBATCH --output=$DIR/log/out_apanalysis_${VERSION}_${RUN}.log
#SBATCH --error=$DIR/log/err_apanalysis_${VERSION}_${RUN}.log

cd /home/hnazneen/copy/minimal   # info.yaml lives here
module load singularity
CONTAINER="/project2/lgrandi/xenonnt/singularity-images/xenonnt-el7.2025.07.2.simg"
COMMAND="python /home/hnazneen/copy/minimal/scripts/afterpulse_analysis.py -i ${RUN} -v ${VERSION} --hv_dir ${HV_DIR}${OVERWRITE:+ --overwrite}"

echo "starting execution"
singularity exec   --env PYTHONPATH=/project2/lgrandi/xenonnt/software/cutax/v2.3.1   --bind /project2/lgrandi/xenonnt/software/cutax/v2.3.1   --bind /project   --bind /project2   --bind /home   --bind /scratch/midway2/\$USER   --bind /project/lgrandi/xenonnt/dali:/dali   \$CONTAINER \$COMMAND
echo "Finished with exit code \$?"
EOT
  echo -n "$RUN: "; sbatch ${DEPEND:+--dependency=afterany:$DEPEND} $BATCH | tail -1
done
