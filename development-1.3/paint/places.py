"""Places on the flat sheets that more than one paint has to put right."""
import numpy as np
def grown(mask, free, n=6):
    """The mask and the unused pixels round it: faces thinner than a pixel take their colour from there, and nothing bleeds in."""
    m = mask.copy()
    for _ in range(n):
        g = m.copy()
        for q in ((0, 1), (0, -1), (1, 0), (-1, 0)): g |= np.roll(m, q, (0, 1))
        m |= g & free
    return m
def cubby(d):
    """The roof panel the tender's cubby is cut into; the 1.2 livery gave it the cubby's own pale colour. d: the flat tender sheet of paint/bake.sh"""
    names = [str(n) for n in d['names']]; X, Y, Z = (d['pos'][..., i] for i in range(3)); N = d['nrm'].astype(np.float32); ladder = (X > -.70) & (X < -.35) & (((Z > -6.325) & (Z < -6.283)) | ((Z > -5.865) & (Z < -5.823))) & (Y > 3.76)
    return grown((d['part'] == names.index('tender_body')) & (N[..., 1] > .97) & (abs(Y - 3.74) < .012) & (Z > -6.55) & (Z < -5.75) & (abs(X) < 1.0) & ~ladder, d['part'] < 0, 2)
