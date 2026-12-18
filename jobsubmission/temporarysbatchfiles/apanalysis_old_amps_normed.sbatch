#!/bin/bash
#SBATCH --job-name=old_amps_normed_apanalysis
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=5
#SBATCH --mem-per-cpu=4000
#SBATCH --mail-type=ALL
#SBATCH --time=2:00:00
#SBATCH --partition=build
#SBATCH --account=pi-lgrandi
#SBATCH --output=/project2/lgrandi/flehmke/ap_fuse/ap_rates/jobsubmission/out_apanalysis_old_amps_normed.log
#SBATCH --error=/project2/lgrandi/flehmke/ap_fuse/ap_rates/jobsubmission/err_apanalysis_old_amps_normed.log
#SBATCH --mail-user=torben.flehmke@fysik.su.se

echo "loading singularity module"
module load singularity

CONTAINER="/project2/lgrandi/xenonnt/singularity-images/xenonnt-development.simg"

COMMAND="python /project2/lgrandi/flehmke/ap_fuse/ap_rates/scripts/afterpulse_analysis.py -v old_amps_normed --overwrite"

echo "starting execution"
singularity exec --bind /project2 --bind /project/ --bind /scratch/midway2/$USER --bind /project2/lgrandi/xenonnt/dali:/dali $CONTAINER $COMMAND

echo "Done!"
