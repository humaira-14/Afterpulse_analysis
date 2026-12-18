#!/usr/bin/env python3
##!/cvmfs/xenon.opensciencegrid.org/releases/nT/development/anaconda/envs/XENONnT_development/bin/python
##!/dali/lgrandi/strax/miniconda3/envs/strax/bin/python
#singularity exec --bind /project --bind /scratch/midway2/$USER --bind /project/lgrandi/xenonnt/dali:/dali --bind /home/hnazneen:/home/hnazneen $CONTAINER $COMMAND



import os, sys
from argparse import ArgumentParser

def query_yes_no(question, default=None):
    """Ask a yes/no question via input() and return their answer.

    "question" is a string that is presented to the user.
    "default" is the presumed answer if the user just hits <Enter>.
            It must be "yes" (the default), "no" or None (meaning
            an answer is required of the user).

    The "answer" return value is True for "yes" or False for "no".
    """
    valid = {"yes": True, "y": True, "ye": True, "no": False, "n": False}
    if default is None:
        prompt = " [y/n] "
    elif default == "yes":
        prompt = " [Y/n] "
    elif default == "no":
        prompt = " [y/N] "
    else:
        raise ValueError("invalid default answer: '%s'" % default)

    while True:
        sys.stdout.write(question + prompt)
        choice = input().lower()
        if default is not None and choice == "":
            return valid[default]
        elif choice in valid:
            return valid[choice]
        else:
            sys.stdout.write("Please respond with 'yes' or 'no' " "(or 'y' or 'n').\n")


def main():

    parser = ArgumentParser()
    parser.add_argument('--run_id',
                        '-i',
                        nargs = '+',
                        required = True,
                        help = 'run ids to process. single id or several separated by space.',
                       )
#    parser.add_argument('--version_tag',
#                        '-vt',
#                        required=True,
#                       )
    parser.add_argument('--container',
                        '-c',
                        default = 'xenonnt-development.simg',
                        help = 'container in /project2/lgrandi/xenonnt/singularity-images/'
                       )
    parser.add_argument('--global_cmt_version',
                        '-v',
                        required = True,
                        type = str,
                        help = "global cmt version, i.e. 'v5' for global_v5 or 'ONLINE' for global_ONLINE. Must be consistent with container, otherwise straxen will throw errors.",
                        )
    parser.add_argument('--wfsim',
                        action = 'store_true',
                        help = "needed when analysing wfsim data",
                       )
    parser.add_argument('--overwrite',
                        action = 'store_true',
                        help = "for debug",
                       )


    args = parser.parse_args()
    run_id = args.run_id
#    version_tag = args.version_tag
    container = args.container
    cmt_version = args.global_cmt_version
    use_wfsim = args.wfsim
    overwrite = args.overwrite

    if overwrite:
        if not query_yes_no('Data will be overwritten! Continue?', default='no'):
            print('Aborting to avoid overwriting!')
            sys.exit(1)


    txt = '''#!/bin/bash
#SBATCH --job-name={run_id}_apanalysis_{cmt_version}
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=5
#SBATCH --mem-per-cpu=8000
# #SBATCH --mail-type=ALL
#SBATCH --time=4:00:00
#SBATCH --partition=caslake
#SBATCH --account=pi-lgrandi
#SBATCH --output=/home/hnazneen/copy/minimal/jobsubmission/log/out_apanalysis_{cmt_version}_{run_id}.log
#SBATCH --error=/home/hnazneen/copy/minimal/jobsubmission/log/err_apanalysis_{cmt_version}_{run_id}.log
# #SBATCH --mail-user=torben.flehmke@fysik.su.se

echo "loading singularity module"
module load singularity

CONTAINER="/project2/lgrandi/xenonnt/singularity-images/{container}"

COMMAND="python /home/hnazneen/copy/minimal/scripts/afterpulse_analysis{wf}{v7}.py -i {run_id_list} -v {cmt_version} {overwrite}"  


echo "starting execution"
singularity exec \
  --env PYTHONPATH=/project2/lgrandi/xenonnt/software/cutax/v2.3.1 \
  --bind /project2/lgrandi/xenonnt/software/cutax/v2.3.1 \
  --bind /project \
  --bind /scratch/midway2/$USER \
  --bind /project/lgrandi/xenonnt/dali:/dali \
  $CONTAINER $COMMAND




echo "Done!"
'''

#singularity exec --bind /project --bind /scratch/midway2/$USER --bind /project/lgrandi/xenonnt/dali:/dali $CONTAINER $COMMAND

#COMMAND="/opt/XENONnT/anaconda/envs/XENONnT_el7.2025.07.2/bin/python /home/hnazneen/copy/minimal/scripts/afterpulse_analysis{wf}{v7}.py -i {run_id_list} -v {cmt_version} {overwrite}"

 
    content = txt.format(run_id=run_id[0], run_id_list=' '.join(run_id), container=container, cmt_version=cmt_version, wf='_wfsim' if use_wfsim else '', overwrite='--overwrite' if overwrite else '', v7='_v7' if cmt_version=='v7' else '')
    
    batchfile = '/home/hnazneen/copy/minimal/jobsubmission/temporarysbatchfiles/apanalysis_{run_id}.sbatch'.format(run_id=run_id[0])
    with open(batchfile, mode='w') as f:
        f.write(content)
    
    os.system('chmod +x {}'.format(batchfile))
    
    cmd = 'sbatch {}'.format(batchfile)
    os.system(cmd)

if __name__=='__main__':
    main()
