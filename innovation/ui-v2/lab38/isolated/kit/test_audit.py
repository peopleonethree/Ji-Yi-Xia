import unittest,json,tempfile
from pathlib import Path
from audit import audit
class Trace(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory()
  self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name)
  self.rows=[dict(point=i,elapsedSec=i*300,at=i*300,cycles=i,method='--local',appPid='1',appKiB=20,webviewKiB={'2':100},verified=dict(valid=True,todos=5000,notes=500,words=2500,done=1250)) for i in range(50)]
  self.cycles=[dict(round=i+1,steps=dict.fromkeys('scroll archive search selection edit addRemove'.split(),1)) for i in range(48)]
 def runAudit(self):
  for key,rows in [('memory',self.rows[:-1]),('idle',self.rows[-1:]),('cycles',self.cycles)]:
   (self.root/(key+'.jsonl')).write_text(''.join(json.dumps(row)+'\n' for row in rows))
  return audit(self.root)
 def test_valid_with_idle_risk(self):
  self.assertTrue(self.runAudit()['webviewKiB']['risk'])
 def test_gap(self):
  del self.rows[17]
  self.assertRaises(ValueError,self.runAudit)
 def test_changed_renderer(self):
  self.rows[39]['webviewKiB']={'5':100}
  self.assertRaises(ValueError,self.runAudit)
 def test_missing_cycle(self):
  self.cycles.pop()
  self.assertRaises(ValueError,self.runAudit)
 def test_bad_idle_data(self):
  self.rows[-1]['verified']['notes']=499
  self.assertRaises(ValueError,self.runAudit)
if __name__=='__main__':unittest.main()
