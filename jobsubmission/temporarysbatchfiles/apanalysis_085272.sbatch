#!/bin/bash
#SBATCH --job-name=085272_apanalysis_v18
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=5
#SBATCH --mem-per-cpu=8000
# #SBATCH --mail-type=ALL
#SBATCH --time=4:00:00
#SBATCH --partition=caslake
#SBATCH --account=pi-lgrandi
#SBATCH --output=/home/hnazneen/copy/minimal/jobsubmission/log/out_apanalysis_v18_085272.log
#SBATCH --error=/home/hnazneen/copy/minimal/jobsubmission/log/err_apanalysis_v18_085272.log
# #SBATCH --mail-user=torben.flehmke@fysik.su.se

echo "loading singularity module"
module load singularity

CONTAINER="/project2/lgrandi/xenonnt/singularity-images/xenonnt-el7.2025.07.2.simg"

COMMAND="python /home/hnazneen/copy/minimal/scripts/afterpulse_analysis.py -i 085272 -v v18 "  


echo "starting execution"
singularity exec   --env PYTHONPATH=/project2/lgrandi/xenonnt/software/cutax/v2.3.1   --bind /project2/lgrandi/xenonnt/software/cutax/v2.3.1   --bind /project   --bind /scratch/midway2/$USER   --bind /project/lgrandi/xenonnt/dali:/dali   $CONTAINER $COMMAND




echo "Done!"
