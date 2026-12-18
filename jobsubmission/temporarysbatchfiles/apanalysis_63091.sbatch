#!/bin/bash
#SBATCH --job-name=63091_apanalysis_ONLINE
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=5
#SBATCH --mem-per-cpu=4000
#SBATCH --mail-type=ALL
#SBATCH --time=4:00:00
#SBATCH --partition=xenon1t
#SBATCH --account=pi-lgrandi
#SBATCH --output=/project2/lgrandi/flehmke/afterpulses/jobsubmission/log/out_apanalysis_ONLINE_63091.log
#SBATCH --error=/project2/lgrandi/flehmke/afterpulses/jobsubmission/log/err_apanalysis_ONLINE_63091.log
#SBATCH --mail-user=torben.flehmke@fysik.su.se

echo "loading singularity module"
module load singularity

CONTAINER="/project2/lgrandi/xenonnt/singularity-images/xenonnt-development.simg"

COMMAND="python /project2/lgrandi/flehmke/afterpulses/scripts/afterpulse_analysis.py -i 63091 -v ONLINE "

echo "starting execution"
singularity exec --bind /project2 --bind /project/ --bind /scratch/midway2/$USER --bind /project2/lgrandi/xenonnt/dali:/dali $CONTAINER $COMMAND

echo "Done!"
