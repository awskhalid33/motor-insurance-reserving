"""Run from the project root with python3 tests/test_rebuild.py."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit.check import compare_influence


class AuditRebuild(unittest.TestCase):
    def test_precision_and_integrity(self):
        with TemporaryDirectory() as td:
            a,b = Path(td)/'saved',Path(td)/'rebuilt'
            head = 'Target,Cohort,Basis,N,CLWins,BFWins,CL_USDm,BF_USDm\n'
            row = 'ToAge,All,Original,63,39,24,138.26298306976358,179.1243068779746\n'
            b.write_text(head+row)
            a.write_text(head+row.replace('6358','6359'))
            compare_influence(a,b)
            for altered in [row.replace('138.26','138.27'),row.replace('All','all'),
                            row.replace('63,39','62,39'),row+row,row.strip()+',4\n',
                            row.replace('138.26298306976358','nan'), '']:
                a.write_text(head+altered)
                with self.assertRaises(ValueError):
                    compare_influence(a,b)
            a.write_text(head.replace('Target','Outcome')+row)
            with self.assertRaises(ValueError):
                compare_influence(a,b)


if __name__=='__main__':
    unittest.main()
