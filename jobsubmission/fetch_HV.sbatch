#!/bin/bash
#SBATCH --job-name=fetch_HV_PMTs
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=8000
#SBATCH --time=6:00:00
#SBATCH --partition=build
#SBATCH --account=pi-lgrandi
#SBATCH --output=/home/hnazneen/copy/minimal/jobsubmission/log/out_fetch_HV_%j.log
#SBATCH --error=/home/hnazneen/copy/minimal/jobsubmission/log/err_fetch_HV_%j.log

# Usage: sbatch fetch_HV.sbatch RUN_ID [RUN_ID ...]
module load singularity

CONTAINER="/project2/lgrandi/xenonnt/singularity-images/xenonnt-development.simg"

echo "Run IDs: $@"
singularity exec --bind /project --bind /project2 --bind /home \
    $CONTAINER python3 /home/hnazneen/copy/minimal/scripts/fetch_HV_PMTs.py "$@"
status=$?
echo "Finished with exit code $status"
exit $status
