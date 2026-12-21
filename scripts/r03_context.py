"""Exploratory replay using short public facts verified elsewhere in the same book."""
import sys

from scripts.r03 import run

CONTEXT=[
    'The Oak Special Committee Materials cover is dated October 12, 2026. Page 3, Summary of Ithaca Proposal, gives Ithaca transaction price $6.05 and October 9 share price $2.54.',
    'The CIBC book cover identifies Project Angus, November 8, 2026. This exhibit is printed page 46.',
    'The CIBC book cover identifies Project Angus, November 8, 2026. This exhibit is printed page 47.',
    'The book cover identifies Centerview Partners, Project Boson, January 16, 2026. This is printed page 4.',
    'Centerview Partners, Project Boson, January 16, 2026. Page 4 shows preliminary 2025 figures of 548 sites and $1,052m revenue. Page 5 uses August 2025 projections. Page 16 shows revenue growth at 6.4% for 2026E and 8.7% for 2027E.',
]
if __name__=='__main__':
    if len(sys.argv)!=4 or sys.argv[1]!='--authorized-public-review':
        raise SystemExit('Requires public review authorization')
    i=int(sys.argv[3])
    run(sys.argv[2],i,context='Additional verified source facts from the same public book: '+CONTEXT[min(i,5)-1])
