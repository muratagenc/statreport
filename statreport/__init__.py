"""statreport: a statistical report from a CSV file, standard library only."""
from .data import Dataset, load
from .report import build
from .stats import describe, ols, pearson

__version__ = "0.1.0"
__all__ = ["Dataset", "load", "build", "describe", "ols", "pearson", "__version__"]
