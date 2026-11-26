# rroot_hbp.py — single place that decides where model results are read from.
#  Outputs of the main analysis chain (results_std3/_s577/_s2/_sc/_sp/_aux/_full, HM_*, panel_HBP_*, config_HBP_*, sets_HBP_*, graph_593.graph)
#  are read from ST_RESULTS_ROOT (default: this analysis folder).
#  Everything else (results_gate, results_std3_extra, results_std3_extra2, 02_민감도, other outcome folders) is read from this analysis folder.
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.abspath(os.path.join(_HERE, "..", ".."))
RESULTS_ROOT = os.path.abspath(os.environ.get("ST_RESULTS_ROOT") or LOCAL)
CHAIN_DIRS = ("results_std3", "results_s577", "results_s2", "results_sc", "results_sp", "results_aux", "results_full")
CHAIN_PREFIX = ("HM_", "panel_HBP_", "config_HBP_", "sets_HBP_", "graph_593")


def root_of(name):
    top = name.replace("\\", "/").split("/")[0]
    return RESULTS_ROOT if (top in CHAIN_DIRS or top.startswith(CHAIN_PREFIX)) else LOCAL


def ap(*parts):
    """Absolute path of a result file given relative to the HBP analysis folder."""
    rel = os.path.join(*parts)
    return os.path.join(root_of(rel), rel)
