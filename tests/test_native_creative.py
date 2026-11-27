import tempfile
import subprocess
import unittest
from pathlib import Path
from framecraft import native_creative as creative


class CreativeResources(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        repo = self.home/'creative/fixture'
        repo.mkdir(parents=True)
        for name in ['SKILL.md','references/final-review.md']:
            path = repo/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('Local test resource')
        for args in [['init','-q'],['add','.'],['-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture']]:
            subprocess.run(['git','-C',str(repo),*args],check=True)
        self.item = {'id':'fixture','commit':creative.revision(repo),'styles':['science-3d'], 'files':['SKILL.md','references/final-review.md'],
                     'license':'fixture','repository':'fixture'}
        self.root = creative.checkout_path(self.home,self.item)
        repo.rename(self.root)

    def test_stage_selection_and_missing_paths(self):
        result = creative.resolve(self.home,[self.item],'science-3d','proposal')
        self.assertEqual(len(result['groups'][0]['resources']),1)
        self.assertEqual(result['groups'][0]['entries'][0]['execution'],'knowledge-only')
        self.assertFalse(result['issues'])
        (self.root/'references/final-review.md').unlink()
        result = creative.resolve(self.home,[self.item],'science-3d','compose')
        self.assertEqual(result['issues'][0]['resource'],'references/final-review.md')

    def test_application_requires_artifact(self):
        available = creative.resolve(self.home,[self.item],'science-3d','edit')['groups']
        project = self.home/'project'
        project.mkdir()
        record = {'id':'fixture','resource':'SKILL.md','action':'applied','notes':'Aplicación de prueba documentada','scenes':['s1']}
        with self.assertRaises(ValueError):
            creative.record_usage(project,'edit',available,[record])
        (project/'scene.html').write_text('<html>fixture</html>')
        result = creative.record_usage(project,'edit',available,[record|{'evidence':'scene.html'}])
        self.assertEqual(result[0]['classification'],'agent-reported')
        self.assertTrue(result[0]['evidence_sha256'])
        creative.record_tool(project,'edit','registry',{'component':'fixture'},{'status':'ok'})
        self.assertTrue((project/'artifacts/native-tool-receipts.json').is_file())
