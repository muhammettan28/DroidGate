"""Equal-weight late fusion (Eqs. 1 and 2 of the paper)."""


def fuse(p_static, p_visual, w_static=0.5, w_visual=0.5, threshold=0.5):
    """Return the ensemble probability p_e and the binary decision.

    With equal weights, a disagreement between the branches is resolved in
    favour of the branch whose probability lies farther from 0.5.
    """
    p_ensemble = round(w_static * p_static + w_visual * p_visual, 4)
    return p_ensemble, p_ensemble >= threshold
