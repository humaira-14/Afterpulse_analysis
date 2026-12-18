#!/usr/bin/env python

import numpy as np
from iminuit import Minuit
from scipy.stats import chisquare
import h5py

def make_2dspectrum(ar, tcol='tdelay', acol='area_pe', x_range=(0,800), x_step=1, y_range=(0,150), y_step=.1):
    '''
    Create AP spectrum as 2d histogram
    Takes arguments:
    - data in ap_hit type format (can be numpy structured array or pandas DataFrame) for one (!) channel
    Returns:
    - numpy 2d hist
    kwargs:
    - tcol = 'tdelay' (default) or 'sample_10pc_area'. Hit time variable to use for x-axis of spectrum
    - acol = 'area_pe' (default) or 'area'. Hit area variable
    
    
    '''
    x = ar[tcol]
    y = ar[acol]
    
    x_range = (x_range[0], x_range[1]+x_step)
    y_range = (y_range[0], y_range[1]+y_step)
    xbin = np.arange(*x_range, x_step)
    ybin = np.arange(*y_range, y_step)
    
    h, xbin, ybin = np.histogram2d(x, y, bins=(xbin, ybin))
    h = h.T
    
    h = h.astype(int)
    
    hist2d = np.array([h, xbin, ybin], dtype=object)
    
    return hist2d

def save_2dspectrum(hist2d, outpath, filename, groupname='hist2d'):
    '''
    Input: array of (2dhistogram, x_edges, y_edges)
    saved in storage-space saving way
    '''
    hist = hist2d[0]
    # get indices of non-zero bins
    indeces = np.nonzero(hist)
    # get values of non-zero bins
    values = hist[indeces]
    #h_reduced = np.array([indeces, values], dtype=object)

    with h5py.File(outpath+filename, 'a') as f:
        g = f.create_group(groupname)
        dset = g.create_dataset('indeces', data=indeces)
        dset = g.create_dataset('values', data=values)
        dset = g.create_dataset('xbin', data=hist2d[1], dtype='u2')
        dset = g.create_dataset('ybin', data=hist2d[2], dtype='f4')
    
    return


def load_2dspectrum(filepath, groupname='hist2d'):
    
    with h5py.File(filepath, 'r') as f:
        #h_reduced = f[groupname+'/h_reduced'][:]
        indeces = f[groupname+'/indeces'][:]
        values = f[groupname+'/values'][:]
        xbin = f[groupname+'/xbin'][:]
        ybin = f[groupname+'/ybin'][:]

    h = np.zeros((len(ybin)-1, len(xbin)-1))
    h[indeces[0], indeces[1]] = values
    hist2d = np.array([h, xbin, ybin], dtype=object)
        
    return hist2d
'''
import numpy as np

h_total = np.nan_to_num(h1) + np.nan_to_num(h2)  # handle NaN
hist2d_total = (h_total, xbin, ybin)

# Then plot the combined histogram
plot_2dspectrum(ax, hist2d_total, cmap='viridis')
'''

def plot_2dspectrum(ax, hist2d , **kwargs):
    h, xbin, ybin = hist2d
    X, Y = np.meshgrid(xbin, ybin)
    p = ax.pcolormesh(X, Y, h, **kwargs)
    return p


def plot_2dspectrum_2(ax, hist2d1, hist2d2 , **kwargs):#add two runs
    h1, xbin, ybin = hist2d1
    h2, xbin, ybin = hist2d2
    X, Y = np.meshgrid(xbin, ybin)
    p = ax.pcolormesh(X, Y, h1+h2, **kwargs)
    return p


def make_1dspectrum(hist2d, threshold=0, y_step=0.1, x_step=1):
    h = hist2d[0]
    xbin = hist2d[1]
    ybin = hist2d[2]
    
    h1d = np.sum(h[int(threshold/y_step):,:], axis=0)
    bin_centers = np.array(xbin[:-1]+x_step/2)
    return np.array([h1d, xbin, bin_centers], dtype=object)


def save_1dspectrum(hist1d, outpath, filename, groupname, dtype_xbin='u2'):
    with h5py.File(outpath+filename, 'a') as f:
        g = f.create_group(groupname)
        dset = g.create_dataset('h', data=hist1d[0], dtype='u4')
        dset = g.create_dataset('xbin', data=hist1d[1], dtype=dtype_xbin)
        dset = g.create_dataset('bin_centers', data=hist1d[2], dtype='f4')
    return


def load_1dspectrum(filepath, groupname):
    with h5py.File(filepath, 'r') as f:
        h = f[groupname+'/h'][:]
        xbin = f[groupname+'/xbin'][:]
        bin_centers = f[groupname+'/bin_centers'][:]
        
    hist1d = np.array([h, xbin, bin_centers], dtype=object)
    
    return hist1d


def plot_1dspectrum(ax, hist1d, **kwargs):
    h1 = hist1d[0]
    xbin = hist1d[1]
    bin_centers = hist1d[2] 
    ax.hist(bin_centers, bins=xbin, weights=h1, histtype='step', color='k', **kwargs)
    return

def plot_1dspectrum_2(ax, hist1d_1,hist1d_2, **kwargs):
    h1 = hist1d_1[0]
    h2 = hist1d_2[0]
    xbin = hist1d_1[1]
    bin_centers = hist1d_1[2] 
    ax.hist(bin_centers, bins=xbin, weights=h1+h2, histtype='step', color='k', **kwargs)
    return


def save_fitresult(xfit, yfit, chi, pars, funcname, filepath, groupname):
    with h5py.File(filepath, 'a') as f:
        g = f[groupname]
        subg = g.create_group(funcname)
        dset = subg.create_dataset('xfit', data=xfit, dtype='f4')
        dset = subg.create_dataset('yfit', data=yfit, dtype='f4')
        dset = subg.create_dataset('chi', data=chi, dtype='f4')
        dset = subg.create_dataset('pars', data=pars)
    return

def load_fitresult(filepath, funcname, groupname):
    with h5py.File(filepath,  'r') as f:
        xfit = f[groupname+'/'+funcname+'/xfit'][:]
        yfit = f[groupname+'/'+funcname+'/yfit'][:]
        chi = f[groupname+'/'+funcname+'/chi'][:]
        pars = f[groupname+'/'+funcname+'/pars'][:]
        
    return [xfit, yfit, chi, pars]


def fit_ege(xdata, ydata, ionpos, print_level=0):
    '''
    takes xdata, ydata, theoretical ion position in samples!!!
    returns minuit results dict, and chi2
    '''
    
    rr = (ionpos - min(xdata), max(xdata)-ionpos)
    #print('rr:', rr)
    
    # first we need to make a least-squares function
    def ls(kl, kr, mu, sig, N, offset):
        return np.sum( ( ydata -  expgausexp(xdata, kl, kr, mu, sig, N, offset) )**2 /  expgausexp(xdata, kl, kr, mu, sig, N, offset) )
    ls.errordef = Minuit.LEAST_SQUARES

    m = Minuit(ls, kl = 2, kr = 1, mu = ionpos, sig = max(rr)/3, N = max(ydata), offset = 1)
    m.errors['offset'] = .1
    m.errors['kl'] = .1 
    m.errors['kr'] = .1
    m.errors['mu'] = 0.01
    m.errors['sig'] = 0.01 
    m.errors['N'] = .1
    m.limits['offset'] = (0,None)
    m.limits['kl'] = (0.5,None)  # 25.3.2020: kr,kl must be at leat 1 sigma, was 0.1 before
    m.limits['kr'] = (0.5,None) 
    m.limits['mu'] = (ionpos-max(rr)/2, ionpos+max(rr)/2) 
    m.limits['sig'] = (0.02,None)  # 25.3.2020: change limit_sig from 0.01 to 0.02, corresponds to 2 bins
    m.limits['N'] = (0,max(ydata))
    #print_level = print_level

    # run the minimizer
    m.migrad()
    res = m.values
    
    if print_level:
        print(m.get_param_states())
    
    #chi = chisq(xdata, ydata, expgausexp, pars=[*res])
    chi = chisq_m(m, len(xdata))
           
    return res, chi


def fit_ege_combined(xdata, ydata, ionposdict, iondict, print_level=0):

    def ls(kl0, kl1, kl2, kl3,kl4,
           kr0, kr1, kr2, kr3,kr4,
           mu0, mu1, mu2, mu3, mu4,
           sig0, sig1, sig2, sig3, sig4,
           N0, N1, N2, N3,N4,
           offset,
          ):
        kl = [kl0, kl1, kl2, kl3, kl4]
        kr = [kr0, kr1, kr2, kr3, kr4]
        mu = [mu0, mu1, mu2, mu3, mu4]
        sig = [sig0, sig1, sig2, sig3, sig4]
        N = [N0, N1, N2, N3, N4]

        return np.sum( (ydata - expgausexp_combined(xdata, kl, kr, mu, sig, N, offset))**2 / expgausexp_combined(xdata, kl, kr, mu, sig, N, offset) )
    ls.errordef = Minuit.LEAST_SQUARES

    def get_ini(ion):
        r = iondict[ion]['range']
        r = (r[0]*100, r[1]*100)
        mu = ionposdict[ion] # in samples
        sig = max(r)/4
        N = max(ydata[(xdata>mu-r[0]) & (xdata<mu+r[1])])
        return mu, sig, N
    
    kl_ini = 2
    kr_ini = 1
    mu0, sig0, N0 = get_ini('N2++')
    mu1, sig1, N1 = get_ini('CH4+')
    mu2, sig2, N2 = get_ini('Ar++')
    mu3, sig3, N3 = get_ini('N2+')
    mu4, sig4, N4 = get_ini('Ar+')
    
    N0 *= 0.3   # N2++ starts smaller
    N1 *= 1.5   

    # If Ar++ might be bigger than Ar+, start it smaller
    if N2 > N4:
        N2 = N4 * 0.3

    
    m = Minuit(ls,
               # initial pars
               kl0=kl_ini, kl1=kl_ini, kl2=kl_ini, kl3=kl_ini, kl4=kl_ini,
               kr0=kr_ini, kr1=kr_ini, kr2=kr_ini, kr3=kr_ini, kr4=kr_ini,
               mu0=mu0, mu1=mu1, mu2=mu2, mu3=mu3, mu4=mu4,
               sig0=sig0, sig1=sig1, sig2=sig2, sig3=sig3,sig4=sig4,
               N0=N0, N1=N1, N2=N2, N3=N3, N4=N4,
               offset = 0,
              )
    #par steps and limits
    for i, ion in enumerate(['N2++','CH4+', 'Ar++', 'N2+', 'Ar+']):
        m.errors['kl'+str(i)] = .1
        m.errors['kr'+str(i)] = .1
        m.errors['mu'+str(i)] = 0.01
        m.errors['sig'+str(i)] = 0.01 
        m.errors['N'+str(i)] = .1
        m.limits['kl'+str(i)] = (0.5,5)
        m.limits['kr'+str(i)] = (0.5,5) 
        m.limits['mu'+str(i)] = (ionposdict[ion]-10, ionposdict[ion]+10) 
        m.limits['sig'+str(i)] = (0.02,10)  # 25.3.2020: change limit_sig from 0.01 to 0.02, corresponds to 2 bins
        m.limits['N'+str(i)] = (0,max(ydata))


    m.errors['offset'] = 10
    m.limits['offset'] = (0,None)
    
    m.migrad()
    res = m.values
    print(m.params)

    #chi = chisq(xdata, ydata, expgausexp, pars=[*res])
    chi = chisq_m(m, len(xdata))
           
    return res, chi


def fit_const(xdata, ydata, print_level=0):
    
    def ls(c):
        return np.sum( (ydata - const(xdata,c))**2 / const(xdata,c) )
    ls.errordef = Minuit.LEAST_SQUARES

    m = Minuit(ls, c=np.mean(ydata))
    m.errors['c'] = 1

    m.migrad()
    res = m.values

    #chi = chisq(xdata, ydata, const, pars=[*res])
    chi = chisq_m(m, len(xdata))    

    return res, chi
    
    
def expgausexp(x, kl, kr, mu, sig, N, offset):
    if not isinstance(x, (list,tuple,np.ndarray)):
        x = np.array([x]).astype(float)
    
    #print(x)
    
    res = np.zeros(len(x))
    for i in range(len(x)):
        foo = (x[i] - mu)/sig
        if foo <= -kl:
            res[i] = N * np.exp( kl**2/2 + kl*foo ) + offset
        elif (-kl < foo) & (foo <= kr):
            res[i] = N * np.exp(-1/2 * foo**2) + offset
        elif kr < foo:
            res[i] = N * np.exp( kr**2/2 - kr*foo ) + offset
    return res


def expgausexp_combined(x, kl, kr, mu, sig, N, offset):
    assert len(kl)==len(kr)==len(mu)==len(sig)==len(N)
    res = offset
    for i in range(len(kl)):
        res += expgausexp(x, kl[i], kr[i], mu[i], sig[i], N[i], offset=0)
    return res


def const(x,c):
    return np.repeat(c,len(x))


def make_1dspectrum_area(hist2d, trange, arange, y_step=0.1):
    h = hist2d[0]
    xbin = hist2d[1]
    ybin = hist2d[2]
    
    tmin, tmax = trange
    amin, amax = arange
    
    h1d = np.sum( h[int(amin/y_step):int(amax/y_step),tmin:tmax], axis=1 )
    
    ybin = ybin[int(amin/y_step):int(amax/y_step) + 1]
    
    bin_centers = np.array(ybin[:-1]+y_step/2)
    
    return np.array([h1d, ybin, bin_centers], dtype=object)


def rebin_areaspectrum(hist, rebin=10):
    
    h1d, xbin, bin_centers = hist
    
    h1d_, xbin_ = [], []
    
    h1d_sum = 0
    for i, h in enumerate(h1d):
        j = i+1
        h1d_sum += h
        if (not j%rebin) or i==len(h1d):
            h1d_.append(h1d_sum) # not normalized!
            xbin_.append(xbin[i-rebin+1])
            h1d_sum = 0
    xbin_.append(xbin[-1])
    xbin_ = np.array(xbin_)
    
    bin_centers_ = xbin_[:-1] + (xbin_[1] - xbin_[0])/2. 
    h1d_ = np.array(h1d_)
    
    return np.array([h1d_, xbin_, bin_centers_], dtype=object)


def fit_area_gaus(xdata, ydata, par_guess=[0,0]):
    
    def ls(mu, sig, N):
        return np.sum( (ydata - gaus(xdata, mu, sig, N)) **2 / (gaus(xdata, mu, sig, N)+ 1e-12))
    ls.errordef = Minuit.LEAST_SQUARES
    
    m = Minuit(ls, mu=par_guess[0], sig=par_guess[1], N=max(ydata))
    m.errors['mu'] = 1
    m.errors['sig'] = .1
    #m.limits['offset'] = (0, None)
    m.limits['N'] = (0, None)
    m.limits['mu'] = (0, 30)
    m.limits['sig'] = (0, None)
    
    
    m.migrad()
    res = m.values
    #print(res)
    #print('fval at min:', m.fval)
    #print('n data points:', len(xdata))
    chi = chisq_m(m, len(xdata))
    
    return res, chi


def gaus(x, mu, sig, N):
    res = N * np.exp( -1/2 * ((x-mu)/sig)**2 )
    return res



### helper functions

def ap_pos(ion, iondict, hv):
    V0 = hv * 4/18.5 # potential between cathode and first dynode
    L = 4.1          # cm, distance between cathode and focussing grid
    t = 1.134 * np.sqrt(L**2 * iondict[ion]['mq'] / V0) # in microsecs
    return t

def chisq(xdata, ydata, func, pars=[]):
    chi2 = np.sum( (ydata - func(xdata, *pars))**2 / func(xdata, *pars) )
    #print('in  chisq: len(x) =', len(xdata), ', len(pars) =', len(pars))
    ndf = len(xdata) - len(pars) - 1
    return chi2, ndf

def chisq_m(m, ndata):
    chi2 = m.fval
    ndf = ndata - len(m.parameters) - 1
    return chi2, ndf