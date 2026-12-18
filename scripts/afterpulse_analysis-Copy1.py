#!/usr/bin/env python

from apfunctions import *

import numpy as np
import multihist as mh
import os
import sys
import shutil
import pickle
import json
import yaml

#sys.path.insert(0, '/project/lgrandi/flehmke/dynamic_led_window/straxen/')

from iminuit import Minuit

import strax
import straxen
import cutax

straxen.print_versions()

import argparse


def fit_ion(ion, ch, hv, PE, xdata_, ydata_, xedges_, hist2d_hc,
            filename,#076956
            #fname_hist1d_hc,
            iondict,
            threshold,
            runpath,
            ):

            ## define filename for result for this ion 
            #fname_ion = fname_hist1d_hc+'{:03d}_{}.h5'.format(ch,ion)
            groupname = 'hist1d_hc_{}'.format(ion)
            

            # calculate theoretical ion delay
            pos_theo = ap_pos(ion, iondict, hv) * 100 # in samples
            
            # get fit range around theoretical ion delay
            rr_ = iondict[ion]['range']
            rr = (rr_[0]*100, rr_[1]*100)
            r = (int(np.floor(pos_theo - rr[0])), int(np.ceil(pos_theo + rr[1])))
            
            tbool = (xdata_ >= r[0]) & (xdata_ <= r[1])
            tbool_e = (xedges_ >= r[0]) & (xedges_ <= r[1])
            xdata = xdata_[tbool]
            ydata = ydata_[tbool]
            xedges = xedges_[tbool_e]

            if ion=='H2+':
                # for fitting H2+ we need an additional area cut due to the impact of the spe component
                threshold_h2 = 3.5
                hist1d_h2 = make_1dspectrum(hist2d_hc, threshold = threshold_h2)
                
                ydata = hist1d_h2[0][tbool]
                xedges = hist1d_h2[1][tbool_e]
                xdata = hist1d_h2[2][tbool]

            # save data in range for the fit
            save_1dspectrum([ydata, xedges, xdata],
                            outpath=runpath,
                            filename=filename,
                            groupname=groupname,
                            dtype_xbin='f4')

            ### fitting
            
            ## only fit if there are actually counts in the histogram
            if not ydata.any():
                usefit = False

            else:

                try:
                    # fit a gaussian with exponential tails
                    pars_ege, chi_ege = fit_ege(xdata, ydata, pos_theo, print_level=0)
                    chired_ege = chi_ege[0]/chi_ege[1]

                    # fit a constant as well
                    pars_const, chi_const = fit_const(xdata, ydata, print_level=0)
                    chired_const = chi_const[0]/chi_const[1]

                    ### save both fit results

                    x = np.linspace(xdata[0], xdata[-1], 100)
                    y_ege = expgausexp(x, *pars_ege)
                    y_const = const(x, *pars_const)

                    save_fitresult(xfit = x,
                                   yfit = y_ege,
                                   chi = chi_ege,
                                   pars = np.array([*pars_ege]),
                                   funcname = 'ege',
                                   filepath = runpath+filename,
                                   groupname = groupname)
                    save_fitresult(xfit = x,
                                   yfit = y_const,
                                   chi = chi_const,
                                   pars = np.array([*pars_const]),
                                   funcname = 'const',
                                   filepath = runpath+filename,
                                   groupname = groupname)

                    ### decide which fit to take: ege (corresponding to usefit=True) means there is a peak, constant (usefit=False) means there wasn't
                    usefit = False
                    if chired_ege < chired_const:
                        if (chired_ege <= 2):
                            if (chired_const >= 2):
                                usefit = True
                            else:
                                usefit = False
                        else:
                            usefit = True
                    else:
                        usefit = False
                except ZeroDivisionError:
                    print('.... PMT {} {}: fitting went wrong (ZeroDivisionError). setting usefit=False (i.e. APrate = 0)'.format(ch, ion))
                    usefit = False
                    
                
                
            ### calculate AP rates from fit result
            
            if usefit:
                norm = 1 / (x[1] - x[0])
                Nap = np.sum( y_ege - pars_ege['offset'] ) / norm
                Nap_err = np.sqrt(Nap)
                pos_fit = pars_ege['mu']
              
#### moved to separate function
#                #####
#                ##### Area analysis
#                ##### (since a peak was found)
#                
#                # define cut in time for area projection. this is a bit tighter than the time fit range to avoid spe bkg leakage as much as possible
#                tmin = int(pos_fit) - 5
#                tmax = int(pos_fit) + 10 # the tail to the right is larger
#                arange = fit_lim[ion]
#
#                hist1darea_hc = make_1dspectrum_area(hist2d_hc, trange=(tmin,tmax), arange=arange)                
#                save_1dspectrum(hist1darea_hc, outpath=runpath, filename=fname_ionarea, dtype_xbin='f4')
#
#                xfit_area = hist1darea_hc[2]
#                binedges_area = hist1darea_hc[1]
#                yfit_area = hist1darea_hc[0]
#
#                
#                # fit the area
#                pars_area, chi_area = fit_area_gaus(xfit_area, yfit_area, par_guess=par_guess[ion])
#                chired_area = chi_area[0]/chi_area[1]
#               
#                # save fit result
#            
#                xa = np.arange(xfit_area[0], xfit_area[-1], .1)
#                ya = gaus(xa, *pars_area) 
#                save_fitresult(xfit = xa,
#                               yfit = ya,
#                               chi = chi_area,
#                               pars = np.array([*pars_area]),
#                               funcname = 'gaus',
#                               filepath = runpath+fname_ionarea)
#
#                area_mu, area_sig = pars_area['mu'], pars_area['sig']
#                area_mean = np.average(xfit_area, weights=yfit_area)
#                area_std = np.sqrt(np.average((xfit_area-area_mean)**2, weights=yfit_area))
#                area_median = mh.Hist1d.from_histogram(yfit_area, binedges_area).percentile(50)
                
            else:
                # no peak was found, set aps to zero. (note: off PMTs have None)
                Nap = Nap_err = pos_fit = 0
                #area_mean = area_std = area_median = area_mu = area_sig = 0
                
            # calculate afterpulse rate: number of aps / total number of PE in all LED hits
            ap = Nap/PE * 100 # in percent
            if not Nap == 0:
                ap_err = np.sqrt( (Nap_err/Nap)**2 + (np.sqrt(PE)/PE)**2 ) * ap
            else:
                ap_err = 0.

            return ap, ap_err, pos_fit, pos_theo #, area_mean, area_std, area_median, area_mu, area_sig


def fit_ion_combined(ch, hv, PE, xdata_, ydata_, xedges_,
                     filename,
                     #fname_hist1d_hc,
                     iondict,
                     runpath,
                     ):
    """
    fitting N2++, Ar++, N2+, Ar+ in one
    """

    #fname_combined = fname_hist1d_hc+'{:03d}_combined.h5'.format(ch)
    groupname = 'hist1d_hc_combined'

    # get fit range
    pos_theo_low = ap_pos('N2++', iondict, hv) * 100 # in samples
    pos_theo_high = ap_pos('Ar+', iondict, hv) * 100 # in samples

    rr_low = iondict['N2++']['range'][0]
    rr_high = iondict['Ar+']['range'][1]
    rr = (rr_low*100, rr_high*100)
    r = (int(np.floor(pos_theo_low - rr[0])), int(np.ceil(pos_theo_high + rr[1])))

    tbool = (xdata_ >= r[0]) & (xdata_ <= r[1])
    tbool_e = (xedges_ >= r[0]) & (xedges_ <= r[1])
    xdata = xdata_[tbool]
    ydata = ydata_[tbool]
    xedges = xedges_[tbool_e]

    # save data in range for the fit
    save_1dspectrum([ydata, xedges, xdata], outpath=runpath, filename=filename, groupname=groupname, dtype_xbin='f4')
    
    ions_combined = ['N2++', 'Ar++', 'N2+', 'Ar+']
    ionposdict = dict()
    for ion in ions_combined:
        ionposdict[ion] = ap_pos(ion, iondict, hv) * 100

    pars_egecombined, chi_egecombined = fit_ege_combined(xdata, ydata, ionposdict, iondict)
    chired_egecombined = chi_egecombined[0]/chi_egecombined[1]

    kls = pars_egecombined[:4]
    krs = pars_egecombined[4:8]
    mus = pars_egecombined[8:12]
    sigs = pars_egecombined[12:16]
    Ns = pars_egecombined[16:20]
    offset = pars_egecombined[20]

    # save fit result
    x = np.linspace(xdata[0], xdata[-1], 500)
    y_egecombined = expgausexp_combined(x, kls, krs, mus, sigs, Ns, offset) #ssh -fN -L 16895:10.50.252.48:16895 hnazneen@midway3-login4.rcc.uchicago.edu && open "http://localhost:16895/?token=REMOVED"   #this part was commented because of the error shown in the log files
    save_fitresult(xfit = x,
                   yfit = y_egecombined,
                   chi = chi_egecombined,
                   pars = np.array([*pars_egecombined]),
                   funcname = 'egecombined',
                   filepath = runpath+filename,
                   groupname = groupname,
                  )

    ## calculate the ap rates

    resdict = dict()
    norm = 1./(x[1]-x[0])
    for i, ion in enumerate(ions_combined):
        y_ion = expgausexp(x, kls[i], krs[i], mus[i], sigs[i], Ns[i], 0)
        Nap = np.sum(y_ion) / norm
        Nap_err = np.sqrt(Nap)
        pos_fit = mus[i]

        ap = Nap/PE * 100
        ap_err = np.sqrt( (Nap_err/Nap)**2 + (np.sqrt(PE)/PE)**2 ) * ap

        resdict[ion] = (ap, ap_err, pos_fit, ionposdict[ion])

    return resdict


def fit_ion_area(ion, ch, pos_fit,
                 hist2d_hc,
                 #fname_hist1darea_hc,
                 filename,
                 fit_lim,
                 par_guess,
                 runpath,
                 ):

    #fname_ionarea = fname_hist1darea_hc+'{:03d}_{}.h5'.format(ch,ion)
    groupname = 'hist1darea_hc_{}'.format(ion)

        # define cut in time for area projection. this is a bit tighter than the time fit range to avoid spe bkg leakage as much as possible
    tmin = int(pos_fit) - 5
    tmax = int(pos_fit) + 10 # the tail to the right is larger
    arange = fit_lim[ion]

    hist1darea_hc = make_1dspectrum_area(hist2d_hc, trange=(tmin,tmax), arange=arange)                
    save_1dspectrum(hist1darea_hc, outpath=runpath, filename=filename, groupname=groupname, dtype_xbin='f4')

    xfit_area = hist1darea_hc[2]
    binedges_area = hist1darea_hc[1]
    yfit_area = hist1darea_hc[0]

    
    # fit the area
    pars_area, chi_area = fit_area_gaus(xfit_area, yfit_area+1e-12, par_guess=par_guess[ion])
    chired_area = chi_area[0]/chi_area[1]
   
    # save fit result

    xa = np.arange(xfit_area[0], xfit_area[-1], .1)
    ya = gaus(xa, *pars_area) 
    save_fitresult(xfit = xa,
                   yfit = ya,
                   chi = chi_area,
                   pars = np.array([*pars_area]),
                   funcname = 'gaus',
                   filepath = runpath+filename,
                   groupname = groupname,
                   )

    area_mu, area_sig = pars_area['mu'], pars_area['sig']
    area_mean = np.average(xfit_area, weights=yfit_area+1e-12)
    area_std = np.sqrt(np.average((xfit_area-area_mean)**2, weights=yfit_area+1e-12))
    area_median = mh.Hist1d.from_histogram(yfit_area+1e-12, binedges_area).percentile(50)

    return area_mean, area_std, area_median, area_mu, area_sig

###############################
###### main function ##########
###############################

def main():

    parser = argparse.ArgumentParser()
    parser.add_argument('--run_id', '-i',
                       nargs = '+',
                       #type = int,
                       required = True,
                       help ='space separated list of run_ids for combined analysis',
                       )
    parser.add_argument('--global_cmt_version',
                        '-v',
                        type = str,
                        required = True,
                        help = "global cmt version, e.g. 'v5' or 'ONLINE'",
                        )
    parser.add_argument('--overwrite',
                        action = 'store_true',
                        )

    args = parser.parse_args()
    run_ids = args.run_id
    global_cmt_version = args.global_cmt_version
    overwrite = args.overwrite

    with open('info.yaml', 'r') as file:
        info = yaml.safe_load(file)
        data_outpath = info['out_paths']['data'].format(global_cmt_version)
        result_outpath = info['out_paths']['results'].format(global_cmt_version)
 
    ## define straxen context 
    #st = cutax.contexts.xenonnt_v5()
    #st = straxen.contexts.xenonnt(cmt_version='global_{}'.format(global_cmt_version))
    st = cutax.contexts.xenonnt_online(include_rucio_remote=True, _rucio_path=None)
    #st = cutax.contexts.xenonnt_offline() not correct
    st.storage.append(strax.DataDirectory('/project/lgrandi/xenonnt/processed/',readonly=True)) 

    st.set_context_config(context_config={'forbid_creation_of': ('raw_records', 
    'afterpulses',      # this stops the script in case the ap data is not yet processed
    'raw_records_he',
    'raw_records_aqmon',
    'raw_records_nv',
    'raw_records_aqmon_nv',
    'raw_records_mv',
    'records'),
    })

    ## initiate SCADA interface for PMT HVs
    sc = straxen.SCADAInterface(st, use_progress_bar=False)    

    # data output paths
    # data_outpath = '/dali/lgrandi/hoetzsch/xenonnt/AP/data_{}/'.format(global_cmt_version) ## currently not working...
    # result_outpath = '/dali/lgrandi/hoetzsch/xenonnt/AP/results_{}/'.format(global_cmt_version)
    
    # data_outpath = '/project/lgrandi/flehmke/afterpulses/data_{}/'.format(global_cmt_version)
    # result_outpath = '/project/lgrandi/flehmke/afterpulses/results_{}/'.format(global_cmt_version)

    # make data and result dirs
    meta = st.run_metadata(run_ids[0])
    tt = meta['start'].strftime('%Y%m%d')

    runpath = data_outpath + tt + '_run' + run_ids[0] + '/'
    resultpath = result_outpath + tt + '_run' + run_ids[0] + '/' 
    print('Data outpath for run {}: {}'.format(run_ids[0], runpath))
    print('Results outpath for run {}: {}'.format(run_ids[0], resultpath))

    def make_outdir(path, overwrite=False):
        if not os.path.isdir(path):
            os.makedirs(path)
        else:
            if not overwrite:
                print('Outpath {} already exists! Stopping to avoid overwriting'.format(path))
                sys.exit(1)
            else:
                print('Overwrite mode! Existing directory {} is being overwritten'.format(path))
                shutil.rmtree(path)
                os.makedirs(path)
 
    make_outdir(runpath, overwrite=overwrite)
    make_outdir(resultpath, overwrite=overwrite)
    
 
    #### Now we can load the data ####

    print('Loading data')
    data_array = st.get_array(run_ids,
                              targets = 'afterpulses',
                              max_workers = 20,
                              #config = config,
                              keep_columns = ['time', 'channel', 'tdelay', 'area_pe', 'height_pe'],
                              progress_bar = False,
                              #selection_str = 'area_pe > 0.3'
                             )
    print('finished loading data')

    ### Some configs for the actual AP analysis ###
 
    # define filenames for histograms  -- not needed anymore, only one file per PMT now
    # fname_hist2d = 'hist2d_PMT'
    # fname_hist2d_hc = 'hist2d_hc_PMT'
    # fname_hist1d = 'hist1d_PMT'
    # fname_hist1d_hc = 'hist1d_hc_PMT'
    # fname_hist1darea_hc = 'hist1darea_hc_PMT'

    
    n_pmts = st.config['n_tpc_pmts']

    # ion's mass-to-charge ratio mq, and time fit ranges in mus left and right of calculated ion position
    iondict = {
                #'H+': {'mq': 1, 'range': (0.15,0.15)},
                #'H2+': {'mq': 2, 'range': (0.2,0.07)},
                'He+': {'mq': 4, 'range': (0.12,0.25)},
                #  'CH4++': 8,
                #'CH4+': {'mq': 16, 'range': (0.2,0.2)}, # O2 = 16 as well! N++ = 14
                #  'Ne+': 20,
                'N2++': {'mq': 14, 'range': (0.2,0.2)},
                'N2+': {'mq': 28, 'range': (0.12,0.12)}, # CO = 28
                'Ar+': {'mq': 40, 'range': (0.3,0.3)}, # CO2 = 44 was (0.2,0.3)
                'Ar++': {'mq': 20, 'range': (0.2,0.2)},# Ne = 20
                'Xe++': {'mq': 65, 'range': (0.2,0.2)},
                'Xe+': {'mq': 131, 'range': (0.5,0.5)},
              }

    # fit ranges for area fit
    fit_lim = {#'H2+': [4,35],
               'He+': [4,35], # area_low, area_high
               #'CH4+': [0,25],
               'N2++': [0, 35],
               'N2+': [0,35],
               'Ar+': [0,20],
               'Ar++': [0,20],
               'Xe++': [0,25],
               'Xe+': [0,20],
              }

    # initial values for area fit
    par_guess = {#'H2+': [15,5], # mu, sig 
                 'He+': [10,5],
                 #'CH4+': [10,5],
                 'N2++': [10,5],
                 'N2+': [10,5],
                 'Ar+': [5,3],
                 'Ar++': [5,3],
                 'Xe++': [5,3],
                 'Xe+': [3,2],
                }

    ## these are the PMTs that contain nitrogen, for these the Ar+, Ar++, N2+, N2++ peaks are fitted together (overlap)
    combined_fit_pmts = [67, 89, 108, 337, 410, 416, 442, 486]

    threshold = 2 # area threshold in PE for SPE component
    height_threshold = 0.6 # PE equivalent
    xstep = 1 # width of x-bins in samples
    ystep = .1 # width if y bins in PE
    
    
    ## make empty arrays for results
    PE_LED = np.zeros(n_pmts) # summed total number of PE in all LED hits
    n_LEDhits = np.zeros(n_pmts)
    ionpos_theo = np.empty(n_pmts, dtype=dict) # ion AP positions calculated from HV for each channel
    ionpos_fit = np.empty(n_pmts, dtype=dict)
    ap_ion_rate = np.empty(n_pmts, dtype=dict) # ion AP rates in percent
    ap_spe_rate = np.zeros(n_pmts) # AP rate in SPE region, from total #counts  below threshold
    ap_tot_rate = np.zeros(n_pmts) # AP rate above SPE region, from total #counts above threshold
    ap_area = np.empty(n_pmts, dtype=dict)
    hvs = np.zeros(n_pmts)


    #### loop over channels for analysis (can do multithreading here maybe?)

    for ch in range(n_pmts):

        print('*** start analysing channel', ch, '***')

        filename = 'pmt{:03d}.h5'.format(ch)
        
        ap_ion_rate[ch] = dict()
        ionpos_theo[ch] = dict()
        ionpos_fit[ch] = dict()
        ap_area[ch] = dict() #{ion: {mean: xx, std: xx, median: xx, mu: xx, sig: xx}}
        
        ## get data for this channel
        ar = data_array[data_array['channel']==ch]
#        print('...  Loading data  ...')
#        ar = st.get_array(run_ids,
#                                  targets = 'afterpulses',
#                                  max_workers = 20,
#                                  #config = config,
#                                  keep_columns = ['time', 'channel', 'tdelay', 'area_pe', 'height_pe'],
#                                  progress_bar = False,
#                                  selection_str = 'channel=={:d}'.format(ch),
#                                 )
#        print('finished loading data')


#        ar = st.get_array(run_ids,
#                          targets = 'afterpulses',
#                          max_workers = 20,
#                          #config = config,
#                          keep_columns = ['time', 'channel', 'tdelay', 'area_pe', 'height_pe'],
#                          progress_bar = False,
#                          selection_str = 'channel == {}'.format(ch),
#                         )


        ## get HV value from SCADA interface
        print('... getting HV ...')
        try:
            df_hv = sc.get_scada_values(sc.find_pmt_names(ch), run_id=run_ids[0], fill_gaps='interpolation', down_sampling=True, every_nth_value=2000)  ### todo: there must be a better way to do this...
            hv = int(np.round(df_hv[df_hv.keys()[0]][0]))
        except:
            print('PMT', ch, ': something went wrong getting HVs from Scada, retrying...')
            try:
                df_hv = sc.get_scada_values(sc.find_pmt_names(ch), run_id=run_ids[0], fill_gaps='interpolation', down_sampling=True, every_nth_value=1000)
                hv = int(np.round(df_hv[df_hv.keys()[0]][0]))
                print('second try worked!')
            except:
                print('HV fetch with Scada interface failed. Fall back on individual hv files.')
                try:
                    # hardcode for these runs as everything fails otherwise...
                    if run_ids[0] in ['010145', '010620', '010745', '011048','011195', '011560', '011920', '076640']:
                        #hv = np.load('/home/hoetzsch/to_pe_files/hvs_009483.npy')[ch]
                        hv = np.load('/home/hnazneen/copy/minimal/hvs_076640.npy')[ch]
                        print('here')
                    else:
                        hv = np.load('/home/hoetzsch/to_pe_files/hvs_{:06d}.npy'.format(int(run_ids[0])))[ch]
                except:
                    print('HV from file failed as well. Setting HV to zero.')
                    #hv = np.load('/home/hnazneen/copy/minimal/hvs_073677.npy')[ch]
                    #hv = np.load('/home/hnazneen/copy/minimal/hvs_076640.npy')[ch]
                    hv=0
        print(' finished HV loading ')
        
        ## off PMTs get None values
        if hv < 100: # off PMTs still show some voltage on the boards sometimes, up to ~5V ...
            ap_ion_rate[ch] = dict([*zip(iondict.keys(),
                                     np.repeat(None, len(iondict.keys()))
                                    ),
                                *zip([[ion for ion in iondict.keys()][i] + np.repeat('err', len(iondict.keys()))[i] for i in range(len(iondict.keys()))] ,
                                     np.repeat(None, len(iondict.keys()))
                                    ),
                                ],
                              )
            ionpos_theo[ch] = dict([*zip(iondict.keys(),
                                         np.repeat(None, len(iondict.keys()))
                                        ),
                                   ],
                                  )
            ionpos_fit[ch] = dict([*zip(iondict.keys(),
                                         np.repeat(None, len(iondict.keys()))
                                        ),
                                   ],
                                  )
            ap_area[ch] = dict([*zip(iondict.keys(),
                                     np.repeat(None, len(iondict.keys()))
                                    ),
                               ],
                              )
            
            ap_spe_rate[ch] = None
            ap_tot_rate[ch] = None
            PE_LED[ch] = None
            n_LEDhits[ch] = None
            
            continue
        
        # set HV for this channel
        hvs[ch] = hv

        ## make and save 2d hist (full, i.e. no height cut)
        hist2d = make_2dspectrum(ar=ar)
        save_2dspectrum(hist2d, outpath=runpath, filename=filename, groupname='hist2d')
        
        # get total number of PE in LED
        #PE = np.sum(LEDcol * (hist2d[2][:-1] + ystep/2 ))
        PE = np.sum(ar['area_pe'][ar['tdelay']==0])
        PE_err = np.sqrt(PE)

        ## get total n PEs in LED hits ( without the height cut obv)
        LEDcol = hist2d[0].T[0]
        nhits = LEDcol.sum()

        # write to output already
        PE_LED[ch] = PE
        n_LEDhits[ch] = nhits
        
        ## make 2dhist with cut in height_pe. this is used for the ion fits.
        ar = ar[ar['height_pe'] > height_threshold]
        hist2d_hc = make_2dspectrum(ar=ar)
        save_2dspectrum(hist2d_hc, outpath=runpath, filename=filename, groupname='hist2d_hc')
        
        ## make and save 1d spectrum from full 2d spec
        hist1d = make_1dspectrum(hist2d, threshold=threshold)
        save_1dspectrum(hist1d, outpath=runpath, filename=filename, groupname='hist1d_full')

        ## make and save 1d spectrum from 2d hist with height cut
        hist1d_hc = make_1dspectrum(hist2d_hc, threshold = 0)
        save_1dspectrum(hist1d_hc, outpath=runpath, filename=filename, groupname='hist1d_hc_full')
        
        ### use the one with height cut from here on
        hist1d = hist1d_hc

        ydata_ = hist1d[0] #bin entries
        xedges_ = hist1d[1] #xbin edges
        xdata_ = hist1d[2] #xbin centers
        
        ## fit ions and save results

        # single ionization
        ions_single = [item for item in iondict.keys() if '++' not in item]
        for ion in ions_single:
            # extract afterpulse rate with fit
            ap, ap_err, pos_fit, pos_theo = fit_ion(ion, ch, hv, PE, xdata_, ydata_, xedges_, hist2d_hc,
                                                    filename=filename,
                                                    #fname_hist1d_hc=fname_hist1d_hc,
                                                    iondict=iondict,
                                                    threshold=threshold,
                                                    runpath=runpath,
                                                   )
            # save in result dict
            ap_ion_rate[ch][ion] = ap
            ap_ion_rate[ch][ion+'err'] = ap_err
            ionpos_theo[ch][ion] = pos_theo / 100 # in microsecs
            ionpos_fit[ch][ion] = pos_fit

            # if afterpulses found, determine area
            if ap>0:
                area_mean, area_std, area_median, area_mu, area_sig = fit_ion_area(ion, ch, pos_fit, hist2d_hc,
                                                                                   filename,
                                                                                   fit_lim,
                                                                                   par_guess,
                                                                                   runpath,
                                                                                   )
            else:
                area_mean = area_std = area_median = area_mu = area_sig = 0


            ap_area[ch][ion] = dict(mean = area_mean,
                                    std = area_std,
                                    median = area_median,
                                    mu = area_mu,
                                    sig = area_sig,
                                    )

            # also fit double ionised, but not for helium (is not there! ionisation energy too high?)
            
            if ion=='He+':
                continue

            ion += '+'
            if ap>0: # fit if single ionised is not zero 
                # extract rate and area with fit
                ap, ap_err, pos_fit, pos_theo = fit_ion(ion, ch, hv, PE, xdata_, ydata_, xedges_, hist2d_hc,
                                                        filename=filename,
                                                        iondict=iondict,
                                                        threshold=threshold,
                                                        runpath=runpath,
                                                        )

                # save in result dict
                ap_ion_rate[ch][ion] = ap
                ap_ion_rate[ch][ion+'err'] = ap_err
                ionpos_fit[ch][ion] = pos_fit
                ionpos_theo[ch][ion] = pos_theo

                ## if afterpulses found, fit area
                if ap>0:
                    area_mean, area_std, area_median, area_mu, area_sig = fit_ion_area(ion, ch, pos_fit, hist2d_hc,
                                                                                       filename,
                                                                                       fit_lim,
                                                                                       par_guess,
                                                                                       runpath,
                                                                                       )
                else:
                    area_mean = area_std = area_median = area_mu = area_sig = 0

                ap_area[ch][ion] = dict(mean = area_mean,
                                        std = area_std,
                                        median = area_median,
                                        mu = area_mu,
                                        sig = area_sig,
                                       )
            else: # set to zero otherwise
                ap = ap_err = pos_fit = area_mean = area_std = area_median = area_mu = area_sig = 0
                pos_theo = ap_pos(ion, iondict, hv) # in microsecs
                # save in result dict
                ap_ion_rate[ch][ion] = ap
                ap_ion_rate[ch][ion+'err'] = ap_err
                ionpos_fit[ch][ion] = pos_fit
                ionpos_theo[ch][ion] = pos_theo
                ap_area[ch][ion] = dict(mean = area_mean,
                                        std = area_std,
                                        median = area_median,
                                        mu = area_mu,
                                        sig = area_sig,
                                       )

        ### for the nitrogen PMTs, do a combined fit for N2++, Ar++, N2+, Ar+. This overwrites the rates already caluclated (not the areas though)
        if ch in combined_fit_pmts:
            combined_res = fit_ion_combined(ch, hv, PE, xdata_, ydata_, xedges_,
                                            filename,
                                            iondict,
                                            runpath,
                                           )
            for ion in ['N2++', 'Ar++', 'N2+', 'Ar+']:
                ap_ion_rate[ch][ion], ap_ion_rate[ch][ion+'err'], ionpos_fit[ch][ion], ionpos_theo[ch][ion] = combined_res[ion]


        ### calculate spe (below threshold) and tot (above threshold) rates as well
        ap_spe_rate[ch] = np.sum(hist2d[0][:int(threshold/ystep)+1,1:])/PE * 100
        ap_tot_rate[ch] = np.sum(hist2d[0][int(threshold/ystep):,1:])/PE * 100
            

    ### save all results to pickle file
    fname_results = 'results_{}.pkl'.format(run_ids[0])
    # make dict with all results
    results = dict(ap_ion_rate = ap_ion_rate,
                   PE_LED = PE_LED,
                   n_LEDhits = n_LEDhits,
                   ionpos_theo = ionpos_theo,
                   ionpos_fit = ionpos_fit,
                   ap_area = ap_area,
                   ap_spe_rate = ap_spe_rate,
                   ap_tot_rate = ap_tot_rate,
                   hvs = hvs,
                   threshold = threshold,
                  )
    
    with open(resultpath+fname_results, 'wb') as f:
        pickle.dump(results, f)
        
    # make and post plots

    return 0
            

if __name__ == '__main__':
    main()
    print('\nReached end of script!')


