#!/bin/bash
#SBATCH --job-name=067680_apanalysis_ONLINE
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=5
#SBATCH --mem-per-cpu=4000
#SBATCH --mail-type=ALL
#SBATCH --time=4:00:00
#SBATCH --partition=build
#SBATCH --account=pi-lgrandi
#SBATCH --output=/project/lgrandi/flehmke/afterpulses/jobsubmission/log/out_apanalysis_ONLINE_067680.log
#SBATCH --error=/project/lgrandi/flehmke/afterpulses/jobsubmission/log/err_apanalysis_ONLINE_067680.log
#SBATCH --mail-user=torben.flehmke@fysik.su.se

echo "loading singularity module"
module load singularity

CONTAINER="/project2/lgrandi/xenonnt/singularity-images/xenonnt-development.simg"

COMMAND="python /project/lgrandi/flehmke/afterpulses/scripts/afterpulse_analysis.py -i 067680 -v ONLINE "

echo "starting execution"
singularity exec --bind /project --bind /scratch/midway2/$USER --bind /project/lgrandi/xenonnt/dali:/dali $CONTAINER $COMMAND

echo "Done!"
