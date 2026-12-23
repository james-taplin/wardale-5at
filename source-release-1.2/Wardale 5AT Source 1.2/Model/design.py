"""Fit combination-lever ratio to lead 7 mm, then die position for 75% cut-off."""
from kin import *
import kin

def ev_for(beta, d):
    g = centred_gear(beta, d)
    return events(g, 360), g

def lead_of(a, beta, d=150.0):
    kin.G['a_cl'] = a
    e, _ = ev_for(beta, d)
    return 0.5 * (e['front']['lead'] + e['back']['lead']), e

for beta in (pi/2 - G['alpha'], -pi/2 - G['alpha']):
    lo, hi = 150.0, 350.0
    for _ in range(30):
        mid = 0.5*(lo+hi)
        L, _ = lead_of(mid, beta)
        if L < 7.0: lo = mid
        else: hi = mid
    a = 0.5*(lo+hi); L, e = lead_of(a, beta)
    print('beta %+.1f  a_cl=%.1f lead=%.2f  (front %.1f back %.1f)  cut f/b %s %s' % (degrees(beta), a, L, e['front']['lead'], e['back']['lead'], e['front']['cutoff'], e['back']['cutoff']))
    for d in (300, 330, 350, 370):
        try:
            e, g = ev_for(beta, float(d))
            print('    d=%3d  cut front %.3f back %.3f  travel %.0f  phi %.1f  gamma %.1f' % (d, e['front']['cutoff'] or -1, e['back']['cutoff'] or -1, e['travel'], e['phi_amp_deg'], degrees(g.gamma)))
        except Exception as ex:
            print('    d=%3d failed %s' % (d, str(ex)[:60]))
