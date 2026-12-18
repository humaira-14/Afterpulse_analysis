cmt_version=v18 # can also be v7, v8, v9 etc, corresponding to the global cmt versions
container=xenonnt-el7.2025.07.2.simg
#container=xenonnt-2024.01.1.simg
#container=xenonnt-2024.04.1.simg
runlist="runlist.txt" # list of run numbers to analyse

export XENON_CONFIG=/project/lgrandi/xenonnt/xenon.config
#export PYTHONPATH=/project2/lgrandi/xenonnt/software/cutax/v2.3.1:$PYTHONPATHS
### loop over the runs and submit a job for each run. Available options:
# --container=... : name of the singularity image file to use
# --global_cmt_version=... : the cmt version as defined at the top. needs to match the container!
# --overwrite : if this is set and the run has been analysed before, the data and results will be overwritten! It will ask for confirmation for each run, but still use with caution

count=0
while read -r line
do
    echo "submitting $line"
    ./jobsubmission/submissionscript_apanalysis.py --run_id=$line --container=$container --global_cmt_version=$cmt_version
done < "$runlist"

echo "done !"





'''
while IFS="" read -r p || [ -n "$p" ]
do
  printf '%s\n' "$p"
done < "$runlist"

echo "done !"
'''