echo "Submitting latest ap run"

export X509_CERT_DIR=""

. /cvmfs/xenon.opensciencegrid.org/releases/nT/development/setup.sh

export X509_CERT_DIR=""

python jobsubmission/submit_latest.py
