import json, tempfile, unittest
from pathlib import Path
from code_intelligence_mcp import orchestration

class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def put(self, rel, data):
        p=self.root/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(data,encoding='utf-8'); return p
    def test_all_tools_registered(self):
        self.assertEqual(len(orchestration.list_tools()),12)
        self.assertEqual(set(orchestration.FUNCTIONS),set(orchestration.SCHEMAS))
    def test_environment_contract_never_returns_values(self):
        self.put('.env.example','TOKEN=do-not-return-this\n')
        self.put('app.py','import os\nos.getenv("TOKEN")\nos.getenv("MISSING")\n')
        result=orchestration.inspect_environment_contract(str(self.root))
        self.assertEqual(result['referenced_but_undeclared'],['MISSING'])
        self.assertNotIn('do-not-return-this',json.dumps(result))
    def test_ci_security_flags_mutable_action(self):
        self.put('.github/workflows/ci.yml','permissions: write-all\nsteps:\n - uses: actions/checkout@v4\n')
        result=orchestration.inspect_ci_security(str(self.root))
        self.assertGreaterEqual(result['count'],2)
    def test_lockfile_alignment(self):
        self.put('package.json','{}')
        result=orchestration.inspect_lockfile_alignment(str(self.root))
        self.assertTrue(result['ecosystems'][0]['lockfile_missing'])
    def test_release_readiness_flags_missing_evidence(self):
        self.put('pyproject.toml','[project]\nversion="1.2.3"\n')
        result=orchestration.inspect_release_readiness(str(self.root))
        self.assertFalse(result['ready'])
        self.assertTrue(result['checks']['version_metadata_present'])
    def test_project_health_composite(self):
        self.put('pyproject.toml','[project]\nversion="1.0.0"\n')
        self.put('tests/test_x.py','def test_x():\n assert 1 == 1\n')
        result=orchestration.inspect_project_health(str(self.root))
        self.assertIn('ci_security',result); self.assertIn('release',result)
    def test_unknown_tool_rejected(self):
        with self.assertRaises(ValueError): orchestration.call_tool('run_arbitrary_shell',{})

if __name__=='__main__': unittest.main()
