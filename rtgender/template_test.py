"""Run from rtgender with the same Fitocracy CSV as calculate.py."""
from calculate import load,compare
rows=load('fitocracy',subtract=True)
compare('fit-subtract',rows)
