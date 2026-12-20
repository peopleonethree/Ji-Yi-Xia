"""Offline regression tests. Never start adb or perform a remote memory dump."""
import ast,re,unittest
from pathlib import Path
root=Path(__file__).resolve().parent
source=(root/'perf.py').read_text('utf8')
tree=ast.parse(source)
def regex_for(prefix):
 return next(n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith(prefix))
class Regression(unittest.TestCase):
 def test_launch_parser(self):
  self.assertEqual(re.search(regex_for('TotalTime:'),'Status: ok\nTotalTime: 1862\nWaitTime: 1902')[1],'1862')
 def test_local_only(self):
  for file in ('perf.py','diagnose.py'):
   calls=[n for n in ast.walk(ast.parse((root/file).read_text('utf8'))) if isinstance(n,ast.Call) and len(n.args)>2 and getattr(n.args[2],'value',None)=='meminfo']
   self.assertTrue(calls)
   for call in calls:self.assertEqual(call.args[3].value,'--local')
 def sample(self,answer,pids):
  ns={'identity':lambda:next(pids),'guard':lambda:None,'call':lambda *a,**kw:answer,'re':re,'time':__import__('time')}
  fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='memory')
  exec(compile(ast.Module(body=[fn],type_ignores=[]),'perf.py','exec'),ns)
  return ns['memory']()
 def test_pss(self):
  m=self.sample('TOTAL PSS:  71628    TOTAL RSS: 174560',iter([('10','11')]*2))
  self.assertEqual((m['appKiB'],m['webviewKiB']),(71628,{'11':71628}))
 def test_missing_pss(self):
  with self.assertRaisesRegex(RuntimeError,'no local PSS'):self.sample('TOTAL RSS: 11',iter([('10','11')]))
 def test_renderer_change(self):
  with self.assertRaisesRegex(RuntimeError,'process changed'):self.sample('TOTAL PSS:  120',iter([('10','11'),('10','12')]))
if __name__=='__main__':unittest.main()
