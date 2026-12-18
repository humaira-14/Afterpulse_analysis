#!/bin/bash
#SBATCH --job-name=051475_apanalysis_ONLINE
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=5
#SBATCH --mem-per-cpu=4000
#SBATCH --mail-type=ALL
#SBATCH --time=24:00:00
#SBATCH --partition=xenon1t
#SBATCH --account=pi-lgrandi
#SBATCH --output=/project2/lgrandi/flehmke/afterpulses/dynamic_window_tests/log/out_apanalysis_ONLINE_051475.log
#SBATCH --error=/project2/lgrandi/flehmke/afterpulses/dynamic_window_tests/log/err_apanalysis_ONLINE_051475.log
#SBATCH --mail-user=torben.flehmke@fysik.su.se

echo "loading singularity module"
module load singularity

CONTAINER="/project2/lgrandi/xenonnt/singularity-images/xenonnt-2024.01.1.simg"

COMMAND="python /project2/lgrandi/flehmke/afterpulses/scripts/afterpulse_analysis.py -i 051475 -v ONLINE "

echo "starting execution"
singularity exec --bind /project2 --bind /project/ --bind /scratch/midway2/$USER --bind /project2/lgrandi/xenonnt/dali:/dali $CONTAINER $COMMAND

echo "Done!"
